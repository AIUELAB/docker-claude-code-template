"""
Snapshot Manager
================

File system snapshot and rollback management for fast mode operations.
Provides automatic backups before risky operations and instant rollback capability.

Features:
1. Incremental snapshots for efficiency
2. Automatic snapshot before high-risk operations
3. One-click rollback to any snapshot
4. Snapshot compression and deduplication
5. Automatic cleanup of old snapshots
"""

import hashlib
import json
import os
import shutil
import sqlite3
import tarfile
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class FileSnapshot:
    """Individual file snapshot metadata"""

    path: str
    size: int
    modified: float
    checksum: str
    permissions: int
    is_directory: bool = False
    is_symlink: bool = False
    link_target: str | None = None


@dataclass
class Snapshot:
    """System snapshot metadata"""

    snapshot_id: str
    timestamp: str
    operation: str
    risk_level: int
    files_count: int
    total_size: int
    base_snapshot: str | None = None  # For incremental snapshots
    compressed: bool = False
    compression_ratio: float = 1.0
    metadata: dict = None

    def __post_init__(self):
        if not self.snapshot_id:
            self.snapshot_id = self._generate_id()
        if self.metadata is None:
            self.metadata = {}

    def _generate_id(self) -> str:
        """Generate unique snapshot ID"""
        data = f"{self.timestamp}{self.operation}{os.urandom(8).hex()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]


class SnapshotManager:
    """
    Comprehensive snapshot management system for safe rollback capability.
    """

    def __init__(
        self,
        snapshot_dir: str = "snapshots",
        max_snapshots: int = 50,
        auto_compress: bool = True,
        incremental: bool = True,
    ) -> None:
        self.snapshot_dir = Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

        self.max_snapshots = max_snapshots
        self.auto_compress = auto_compress
        self.incremental = incremental

        # Snapshot database
        self.db_path = self.snapshot_dir / "snapshots.db"
        self._init_database()

        # Current tracking
        self.current_snapshot = None
        self.file_registry = {}  # path -> FileSnapshot
        self.checksum_cache = {}  # path -> checksum

        # Statistics
        self.stats = {
            "total_snapshots": 0,
            "total_rollbacks": 0,
            "space_saved": 0,
            "files_protected": 0,
        }

        # Lock for thread safety
        self.lock = threading.Lock()

        # Load existing snapshots
        self._load_snapshots()

    def _init_database(self) -> None:
        """Initialize snapshot database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create snapshots table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS snapshots (
                snapshot_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                operation TEXT,
                risk_level INTEGER,
                files_count INTEGER,
                total_size INTEGER,
                base_snapshot TEXT,
                compressed INTEGER,
                compression_ratio REAL,
                metadata TEXT
            )
        """)

        # Create files table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS snapshot_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_id TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                modified REAL,
                checksum TEXT,
                permissions INTEGER,
                is_directory INTEGER,
                is_symlink INTEGER,
                link_target TEXT,
                FOREIGN KEY (snapshot_id) REFERENCES snapshots (snapshot_id)
            )
        """)

        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_snapshot_timestamp ON snapshots(timestamp)")
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_files_snapshot ON snapshot_files(snapshot_id)"
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_path ON snapshot_files(file_path)")

        conn.commit()
        conn.close()

    def _load_snapshots(self) -> None:
        """Load existing snapshots from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) as count,
                   SUM(total_size) as total_size
            FROM snapshots
        """)

        result = cursor.fetchone()
        if result:
            self.stats["total_snapshots"] = result[0] or 0

        conn.close()

    def create_snapshot(
        self, paths: list[str], operation: str, risk_level: int, metadata: dict | None = None
    ) -> Snapshot:
        """
        Create a snapshot of specified paths.

        Args:
            paths: List of file/directory paths to snapshot
            operation: The operation being performed
            risk_level: Risk level of the operation
            metadata: Additional metadata

        Returns:
            Snapshot object
        """
        with self.lock:
            # Create snapshot metadata
            snapshot = Snapshot(
                snapshot_id="",
                timestamp=datetime.now().isoformat(),
                operation=operation[:200],
                risk_level=risk_level,
                files_count=0,
                total_size=0,
                base_snapshot=self.current_snapshot if self.incremental else None,
                metadata=metadata or {},
            )

            # Collect files to snapshot
            files_to_snapshot = []
            for path_str in paths:
                path = Path(path_str)
                if path.exists():
                    files_to_snapshot.extend(self._collect_files(path))

            # Remove duplicates
            files_to_snapshot = list(set(files_to_snapshot))

            # Create snapshot directory
            snapshot_path = self.snapshot_dir / snapshot.snapshot_id
            snapshot_path.mkdir(exist_ok=True)

            # Process files
            total_size = 0
            file_snapshots = []

            for file_path in files_to_snapshot:
                try:
                    file_snap = self._snapshot_file(file_path, snapshot_path)
                    if file_snap:
                        file_snapshots.append(file_snap)
                        total_size += file_snap.size
                except Exception as e:
                    print(f"⚠️ Failed to snapshot {file_path}: {e}")

            # Update snapshot metadata
            snapshot.files_count = len(file_snapshots)
            snapshot.total_size = total_size

            # Compress if enabled
            if self.auto_compress and total_size > 1024 * 1024:  # > 1MB
                self._compress_snapshot(snapshot_path, snapshot)

            # Save to database
            self._save_snapshot(snapshot, file_snapshots)

            # Update current snapshot
            self.current_snapshot = snapshot.snapshot_id

            # Cleanup old snapshots
            self._cleanup_old_snapshots()

            # Update statistics
            self.stats["total_snapshots"] += 1
            self.stats["files_protected"] += snapshot.files_count

            print(f"📸 Snapshot created: {snapshot.snapshot_id[:8]} ({snapshot.files_count} files)")

            return snapshot

    def _collect_files(self, path: Path) -> list[Path]:
        """Recursively collect all files in path"""
        files = []

        if path.is_file():
            files.append(path)
        elif path.is_dir():
            try:
                for item in path.rglob("*"):
                    if item.is_file():
                        files.append(item)
            except PermissionError:
                print(f"⚠️ Permission denied: {path}")

        return files

    def _snapshot_file(self, file_path: Path, snapshot_dir: Path) -> FileSnapshot | None:
        """Create snapshot of individual file"""
        try:
            # Get file metadata
            stat = file_path.stat()

            # Calculate checksum for regular files
            checksum = ""
            if file_path.is_file() and stat.st_size < 100 * 1024 * 1024:  # < 100MB
                checksum = self._calculate_checksum(file_path)

            # Create file snapshot metadata
            file_snap = FileSnapshot(
                path=str(file_path),
                size=stat.st_size,
                modified=stat.st_mtime,
                checksum=checksum,
                permissions=stat.st_mode,
                is_directory=file_path.is_dir(),
                is_symlink=file_path.is_symlink(),
                link_target=str(file_path.readlink()) if file_path.is_symlink() else None,
            )

            # Copy file content if changed
            if file_path.is_file() and not file_path.is_symlink():
                # Check if file changed (for incremental)
                if self.incremental and checksum in self.checksum_cache:
                    # File unchanged, skip copying
                    pass
                else:
                    # Copy file to snapshot
                    rel_path = file_path.relative_to("/")
                    dest_path = snapshot_dir / "files" / rel_path
                    dest_path.parent.mkdir(parents=True, exist_ok=True)

                    shutil.copy2(file_path, dest_path)

                    # Update checksum cache
                    self.checksum_cache[str(file_path)] = checksum

            return file_snap

        except Exception as e:
            print(f"⚠️ Error snapshotting {file_path}: {e}")
            return None

    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate file checksum"""
        # Check cache first
        cache_key = str(file_path)

        if cache_key in self.checksum_cache:
            # Verify file hasn't changed
            stat = file_path.stat()
            if cache_key in self.file_registry:
                cached = self.file_registry[cache_key]
                if cached.modified == stat.st_mtime and cached.size == stat.st_size:
                    return self.checksum_cache[cache_key]

        # Calculate new checksum
        sha256 = hashlib.sha256()

        try:
            with file_path.open("rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    sha256.update(chunk)

            checksum = sha256.hexdigest()
            self.checksum_cache[cache_key] = checksum

            return checksum

        except (OSError, PermissionError) as e:
            print(f"⚠️ Failed to calculate checksum for {file_path}: {type(e).__name__}: {e!s}")
            return ""

    def _compress_snapshot(self, snapshot_path: Path, snapshot: Snapshot) -> None:
        """Compress snapshot directory"""
        try:
            archive_path = snapshot_path.with_suffix(".tar.gz")

            with tarfile.open(archive_path, "w:gz") as tar:
                tar.add(snapshot_path, arcname=snapshot_path.name)

            # Calculate compression ratio
            original_size = sum(f.stat().st_size for f in snapshot_path.rglob("*") if f.is_file())
            compressed_size = archive_path.stat().st_size

            if original_size > 0:
                snapshot.compressed = True
                snapshot.compression_ratio = compressed_size / original_size
                self.stats["space_saved"] += original_size - compressed_size

            # Remove uncompressed directory
            shutil.rmtree(snapshot_path)

            print(f"📦 Compressed snapshot: {snapshot.compression_ratio:.1%} of original size")

        except Exception as e:
            print(f"⚠️ Compression failed: {e}")

    def _save_snapshot(self, snapshot: Snapshot, files: list[FileSnapshot]) -> None:
        """Save snapshot to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Save snapshot metadata
        cursor.execute(
            """
            INSERT INTO snapshots
            (snapshot_id, timestamp, operation, risk_level, files_count,
             total_size, base_snapshot, compressed, compression_ratio, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                snapshot.snapshot_id,
                snapshot.timestamp,
                snapshot.operation,
                snapshot.risk_level,
                snapshot.files_count,
                snapshot.total_size,
                snapshot.base_snapshot,
                int(snapshot.compressed),
                snapshot.compression_ratio,
                json.dumps(snapshot.metadata),
            ),
        )

        # Save file metadata
        for file_snap in files:
            cursor.execute(
                """
                INSERT INTO snapshot_files
                (snapshot_id, file_path, file_size, modified, checksum,
                 permissions, is_directory, is_symlink, link_target)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    snapshot.snapshot_id,
                    file_snap.path,
                    file_snap.size,
                    file_snap.modified,
                    file_snap.checksum,
                    file_snap.permissions,
                    int(file_snap.is_directory),
                    int(file_snap.is_symlink),
                    file_snap.link_target,
                ),
            )

            # Update file registry
            self.file_registry[file_snap.path] = file_snap

        conn.commit()
        conn.close()

    def rollback(self, snapshot_id: str, dry_run: bool = False) -> tuple[bool, str]:
        """
        Rollback to a specific snapshot.

        Args:
            snapshot_id: ID of snapshot to rollback to
            dry_run: If True, only show what would be changed

        Returns:
            Tuple of (success, message)
        """
        with self.lock:
            # Load snapshot metadata
            snapshot = self._load_snapshot(snapshot_id)

            if not snapshot:
                return False, f"Snapshot {snapshot_id[:8]} not found"

            print(f"🔄 Rolling back to snapshot {snapshot_id[:8]}...")
            print(f"  Created: {snapshot.timestamp}")
            print(f"  Operation: {snapshot.operation}")
            print(f"  Files: {snapshot.files_count}")

            # Get snapshot path
            snapshot_path = self.snapshot_dir / snapshot_id

            # Decompress if needed
            if snapshot.compressed:
                archive_path = snapshot_path.with_suffix(".tar.gz")
                if not archive_path.exists():
                    return False, "Snapshot archive not found"

                if not dry_run:
                    # Extract archive with path traversal protection
                    with tarfile.open(archive_path, "r:gz") as tar:
                        # Validate members to prevent path traversal attacks
                        safe_members = []
                        for member in tar.getmembers():
                            # Block absolute paths and parent directory references
                            if member.name.startswith("/") or ".." in member.name:
                                print(f"⚠️ Suspicious archive member skipped: {member.name}")
                                continue
                            safe_members.append(member)

                        tar.extractall(self.snapshot_dir, members=safe_members)

            # Load file list
            files = self._load_snapshot_files(snapshot_id)

            if dry_run:
                print("\n📋 Dry run - would restore:")
                for file_snap in files[:10]:  # Show first 10
                    print(f"  • {file_snap.path}")
                if len(files) > 10:
                    print(f"  ... and {len(files) - 10} more files")
                return True, "Dry run completed"

            # Perform rollback
            restored = 0
            failed = 0

            for file_snap in files:
                try:
                    self._restore_file(file_snap, snapshot_path)
                    restored += 1
                except Exception as e:
                    print(f"⚠️ Failed to restore {file_snap.path}: {e}")
                    failed += 1

            # Cleanup if was compressed
            if snapshot.compressed and snapshot_path.exists():
                shutil.rmtree(snapshot_path)

            # Update statistics
            self.stats["total_rollbacks"] += 1

            message = f"Rollback completed: {restored} files restored"
            if failed > 0:
                message += f", {failed} failed"

            print(f"✅ {message}")

            return True, message

    def _restore_file(self, file_snap: FileSnapshot, snapshot_path: Path) -> None:
        """Restore individual file from snapshot"""
        source_path = Path(file_snap.path)

        # Handle directories
        if file_snap.is_directory:
            source_path.mkdir(parents=True, exist_ok=True)
            os.chmod(source_path, file_snap.permissions)
            return

        # Handle symlinks
        if file_snap.is_symlink:
            if source_path.exists():
                source_path.unlink()
            source_path.symlink_to(file_snap.link_target)
            return

        # Handle regular files
        rel_path = source_path.relative_to("/")
        snapshot_file = snapshot_path / "files" / rel_path

        if snapshot_file.exists():
            # Create parent directory
            source_path.parent.mkdir(parents=True, exist_ok=True)

            # Copy file back
            shutil.copy2(snapshot_file, source_path)

            # Restore permissions
            os.chmod(source_path, file_snap.permissions)

    def _load_snapshot(self, snapshot_id: str) -> Snapshot | None:
        """Load snapshot metadata from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM snapshots WHERE snapshot_id = ?
        """,
            (snapshot_id,),
        )

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        return Snapshot(
            snapshot_id=row[0],
            timestamp=row[1],
            operation=row[2],
            risk_level=row[3],
            files_count=row[4],
            total_size=row[5],
            base_snapshot=row[6],
            compressed=bool(row[7]),
            compression_ratio=row[8],
            metadata=json.loads(row[9]) if row[9] else {},
        )

    def _load_snapshot_files(self, snapshot_id: str) -> list[FileSnapshot]:
        """Load file list for snapshot"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM snapshot_files WHERE snapshot_id = ?
        """,
            (snapshot_id,),
        )

        files = []
        for row in cursor.fetchall():
            files.append(
                FileSnapshot(
                    path=row[2],
                    size=row[3],
                    modified=row[4],
                    checksum=row[5],
                    permissions=row[6],
                    is_directory=bool(row[7]),
                    is_symlink=bool(row[8]),
                    link_target=row[9],
                )
            )

        conn.close()
        return files

    def _cleanup_old_snapshots(self) -> None:
        """Remove old snapshots beyond limit"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get snapshot count
        cursor.execute("SELECT COUNT(*) FROM snapshots")
        count = cursor.fetchone()[0]

        if count > self.max_snapshots:
            # Get oldest snapshots to delete
            cursor.execute(
                """
                SELECT snapshot_id FROM snapshots
                ORDER BY timestamp ASC
                LIMIT ?
            """,
                (count - self.max_snapshots,),
            )

            for row in cursor.fetchall():
                snapshot_id = row[0]
                self._delete_snapshot(snapshot_id)

        conn.close()

    def _delete_snapshot(self, snapshot_id: str) -> None:
        """Delete a snapshot"""
        # Remove files
        snapshot_path = self.snapshot_dir / snapshot_id
        if snapshot_path.exists():
            shutil.rmtree(snapshot_path)

        # Remove archive
        archive_path = snapshot_path.with_suffix(".tar.gz")
        if archive_path.exists():
            archive_path.unlink()

        # Remove from database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM snapshot_files WHERE snapshot_id = ?", (snapshot_id,))
        cursor.execute("DELETE FROM snapshots WHERE snapshot_id = ?", (snapshot_id,))

        conn.commit()
        conn.close()

    def list_snapshots(self, limit: int = 10) -> list[Snapshot]:
        """List recent snapshots"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM snapshots
            ORDER BY timestamp DESC
            LIMIT ?
        """,
            (limit,),
        )

        snapshots = []
        for row in cursor.fetchall():
            snapshots.append(
                Snapshot(
                    snapshot_id=row[0],
                    timestamp=row[1],
                    operation=row[2],
                    risk_level=row[3],
                    files_count=row[4],
                    total_size=row[5],
                    base_snapshot=row[6],
                    compressed=bool(row[7]),
                    compression_ratio=row[8],
                    metadata=json.loads(row[9]) if row[9] else {},
                )
            )

        conn.close()
        return snapshots

    def get_statistics(self) -> dict:
        """Get snapshot statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get totals
        cursor.execute("""
            SELECT
                COUNT(*) as count,
                SUM(total_size) as total_size,
                SUM(files_count) as total_files,
                AVG(compression_ratio) as avg_compression
            FROM snapshots
        """)

        row = cursor.fetchone()
        conn.close()

        return {
            "total_snapshots": row[0] or 0,
            "total_size": row[1] or 0,
            "total_files": row[2] or 0,
            "avg_compression": f"{(row[3] or 1.0):.1%}",
            "total_rollbacks": self.stats["total_rollbacks"],
            "space_saved": self.stats["space_saved"],
            "files_protected": self.stats["files_protected"],
        }


if __name__ == "__main__":
    # Test the snapshot manager
    manager = SnapshotManager()

    print("📸 Snapshot Manager Test")
    print("=" * 50)

    # Create test files
    test_dir = Path("test_snapshot")
    test_dir.mkdir(exist_ok=True)

    (test_dir / "file1.txt").write_text("Test content 1")
    (test_dir / "file2.txt").write_text("Test content 2")

    # Create snapshot
    print("\n📸 Creating snapshot...")
    snapshot = manager.create_snapshot(
        paths=[str(test_dir)], operation="test_operation", risk_level=5, metadata={"test": True}
    )

    print(f"Snapshot created: {snapshot.snapshot_id[:8]}")

    # Modify files
    (test_dir / "file1.txt").write_text("Modified content")
    (test_dir / "file3.txt").write_text("New file")

    # List snapshots
    print("\n📋 Available snapshots:")
    for snap in manager.list_snapshots():
        print(f"  • {snap.snapshot_id[:8]} - {snap.operation} ({snap.files_count} files)")

    # Test rollback (dry run)
    print("\n🔄 Testing rollback (dry run)...")
    success, message = manager.rollback(snapshot.snapshot_id, dry_run=True)
    print(f"  Result: {message}")

    # Show statistics
    print("\n📊 Statistics:")
    stats = manager.get_statistics()
    print(json.dumps(stats, indent=2))

    # Cleanup
    shutil.rmtree(test_dir, ignore_errors=True)
