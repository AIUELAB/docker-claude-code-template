"""
Audit Logger
============

Comprehensive audit logging system for all fast mode operations.
Provides tamper-resistant logging with multiple output channels.

Features:
1. Structured logging with JSON format
2. Multiple output channels (file, syslog, database)
3. Log rotation and compression
4. Tamper detection with checksums
5. Real-time alerting for critical events
"""

import gzip
import hashlib
import json
import logging
import logging.handlers
import os
import queue
import sqlite3
import threading
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path


class LogLevel(Enum):
    """Log severity levels"""

    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50
    SECURITY = 60  # Special level for security events


@dataclass
class AuditEvent:
    """Structured audit event"""

    timestamp: str
    level: str
    operation: str
    user: str
    environment: str
    risk_level: int
    outcome: str  # success, blocked, failed, warned
    details: dict
    context: dict
    checksum: str | None = None

    def calculate_checksum(self) -> str:
        """Calculate tamper-proof checksum for event."""
        data = f"{self.timestamp}{self.level}{self.operation}{self.user}{self.outcome}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]


class AuditLogger:
    """
    Enterprise-grade audit logging system with multiple backends.
    """

    def __init__(
        self,
        log_dir: str = "logs/audit",
        db_path: str = "logs/audit.db",
        enable_syslog: bool = False,
        enable_alerts: bool = True,
        max_size_mb: int = 100,
        backup_count: int = 10,
    ) -> None:
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.db_path = db_path
        self.enable_syslog = enable_syslog
        self.enable_alerts = enable_alerts
        self.max_size_mb = max_size_mb
        self.backup_count = backup_count

        # Initialize components
        self._init_file_logger()
        self._init_database()
        if enable_syslog:
            self._init_syslog()

        # Alert queue for real-time notifications
        self.alert_queue = queue.Queue()
        self.alert_handlers = []

        # Statistics
        self.stats = {"total_events": 0, "blocked_operations": 0, "security_events": 0, "errors": 0}

        # Recent events cache for quick access
        self.recent_events = deque(maxlen=100)

        # Start background workers
        self._start_workers()

    def _init_file_logger(self) -> None:
        """Initialize rotating file logger."""
        self.file_logger = logging.getLogger("audit_file")
        self.file_logger.setLevel(logging.DEBUG)

        # Create rotating file handler
        log_file = self.log_dir / f"audit_{datetime.now():%Y%m%d}.log"
        handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=self.max_size_mb * 1024 * 1024, backupCount=self.backup_count
        )

        # JSON formatter
        formatter = logging.Formatter("%(message)s")
        handler.setFormatter(formatter)

        self.file_logger.addHandler(handler)

    def _init_database(self) -> None:
        """Initialize SQLite database for structured queries."""
        self.db_conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.db_lock = threading.Lock()

        # Create audit table
        with self.db_lock:
            cursor = self.db_conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    user TEXT NOT NULL,
                    environment TEXT,
                    risk_level INTEGER,
                    outcome TEXT NOT NULL,
                    details TEXT,
                    context TEXT,
                    checksum TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create indexes separately (SQLite syntax)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_log(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user ON audit_log(user)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_outcome ON audit_log(outcome)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_risk ON audit_log(risk_level)")

            # Create alerts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details TEXT,
                    acknowledged BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            self.db_conn.commit()

    def _init_syslog(self) -> None:
        """Initialize syslog handler for system integration."""
        self.syslog_logger = logging.getLogger("audit_syslog")
        self.syslog_logger.setLevel(logging.INFO)

        # Try to connect to syslog
        try:
            if Path("/dev/log").exists():
                handler = logging.handlers.SysLogHandler(address="/dev/log")
            else:
                handler = logging.handlers.SysLogHandler()

            formatter = logging.Formatter("claude-fast-mode: %(message)s")
            handler.setFormatter(formatter)
            self.syslog_logger.addHandler(handler)

        except Exception as e:
            print(f"⚠️ Failed to initialize syslog: {e}")
            self.enable_syslog = False

    def _start_workers(self) -> None:
        """Start background worker threads."""
        # Alert processor thread
        if self.enable_alerts:
            alert_thread = threading.Thread(target=self._process_alerts, daemon=True)
            alert_thread.start()

        # Log compression thread
        compression_thread = threading.Thread(target=self._compress_old_logs, daemon=True)
        compression_thread.start()

    def log_event(
        self,
        operation: str,
        outcome: str,
        level: LogLevel = LogLevel.INFO,
        risk_level: int = 0,
        details: dict | None = None,
        context: dict | None = None,
    ) -> str:
        """
        Log an audit event.

        Args:
            operation: The operation being performed
            outcome: Result (success, blocked, failed, warned)
            level: Log severity level
            risk_level: Risk score (0-10)
            details: Additional event details
            context: Environmental context

        Returns:
            Event ID/checksum
        """
        # Create audit event
        event = AuditEvent(
            timestamp=datetime.now().isoformat(),
            level=level.name,
            operation=operation[:500],  # Truncate long operations
            user=os.getenv("USER", "unknown"),
            environment=context.get("environment", "unknown") if context else "unknown",
            risk_level=risk_level,
            outcome=outcome,
            details=details or {},
            context=context or {},
        )

        # Calculate checksum
        event.checksum = event.calculate_checksum()

        # Update statistics
        self.stats["total_events"] += 1
        if outcome == "blocked":
            self.stats["blocked_operations"] += 1
        if level == LogLevel.SECURITY:
            self.stats["security_events"] += 1
        if level in [LogLevel.ERROR, LogLevel.CRITICAL]:
            self.stats["errors"] += 1

        # Add to recent events
        self.recent_events.append(event)

        # Log to all channels
        self._log_to_file(event)
        self._log_to_database(event)

        if self.enable_syslog and level.value >= LogLevel.WARNING.value:
            self._log_to_syslog(event)

        # Check for alerts
        if self._should_alert(event):
            self._queue_alert(event)

        return event.checksum

    def _log_to_file(self, event: AuditEvent) -> None:
        """Log event to file."""
        try:
            log_data = asdict(event)
            self.file_logger.info(json.dumps(log_data))
        except Exception as e:
            print(f"⚠️ Failed to log to file: {e}")

    def _log_to_database(self, event: AuditEvent) -> None:
        """Log event to database."""
        try:
            with self.db_lock:
                cursor = self.db_conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO audit_log
                    (timestamp, level, operation, user, environment, risk_level,
                     outcome, details, context, checksum)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        event.timestamp,
                        event.level,
                        event.operation,
                        event.user,
                        event.environment,
                        event.risk_level,
                        event.outcome,
                        json.dumps(event.details),
                        json.dumps(event.context),
                        event.checksum,
                    ),
                )
                self.db_conn.commit()
        except Exception as e:
            print(f"⚠️ Failed to log to database: {e}")

    def _log_to_syslog(self, event: AuditEvent) -> None:
        """Log event to syslog."""
        try:
            message = (
                f"{event.level}: {event.operation} - {event.outcome} (risk:{event.risk_level})"
            )

            if event.level == "CRITICAL":
                self.syslog_logger.critical(message)
            elif event.level == "ERROR":
                self.syslog_logger.error(message)
            elif event.level == "WARNING":
                self.syslog_logger.warning(message)
            else:
                self.syslog_logger.info(message)
        except Exception as e:
            print(f"⚠️ Failed to log to syslog: {e}")

    def _should_alert(self, event: AuditEvent) -> bool:
        """Determine if event should trigger an alert."""
        if not self.enable_alerts:
            return False

        # Alert on critical events
        if event.level in ["CRITICAL", "SECURITY"]:
            return True

        # Alert on high-risk blocked operations
        if event.outcome == "blocked" and event.risk_level >= 8:
            return True

        # Alert on repeated failures
        recent_failures = sum(
            1
            for e in self.recent_events
            if e.outcome == "failed" and e.operation == event.operation
        )
        if recent_failures >= 3:
            return True

        return False

    def _queue_alert(self, event: AuditEvent) -> None:
        """Queue an alert for processing."""
        alert = {
            "timestamp": event.timestamp,
            "severity": event.level,
            "message": f"{event.operation} - {event.outcome}",
            "details": {
                "user": event.user,
                "environment": event.environment,
                "risk_level": event.risk_level,
                "checksum": event.checksum,
            },
        }

        self.alert_queue.put(alert)

        # Store in database
        try:
            with self.db_lock:
                cursor = self.db_conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO alerts (timestamp, severity, message, details)
                    VALUES (?, ?, ?, ?)
                """,
                    (
                        alert["timestamp"],
                        alert["severity"],
                        alert["message"],
                        json.dumps(alert["details"]),
                    ),
                )
                self.db_conn.commit()
        except Exception as e:
            print(f"⚠️ Failed to store alert: {e}")

    def _process_alerts(self) -> None:
        """Background thread to process alerts."""
        while True:
            try:
                alert = self.alert_queue.get(timeout=1)

                # Process alert through handlers
                for handler in self.alert_handlers:
                    try:
                        handler(alert)
                    except Exception as e:
                        print(f"⚠️ Alert handler failed: {e}")

                # Default: print to console
                if not self.alert_handlers:
                    print(f"🚨 ALERT: {alert['message']} (severity: {alert['severity']})")

            except queue.Empty:
                continue
            except Exception as e:
                print(f"⚠️ Alert processing error: {e}")

    def _compress_old_logs(self) -> None:
        """Background thread to compress old log files."""
        import time

        while True:
            try:
                # Sleep for 1 hour
                time.sleep(3600)

                # Find log files older than 1 day
                cutoff = datetime.now() - timedelta(days=1)

                for log_file in self.log_dir.glob("audit_*.log"):
                    # Skip if already compressed
                    if log_file.suffix == ".gz":
                        continue

                    # Check file age
                    mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
                    if mtime < cutoff:
                        # Compress file
                        with log_file.open("rb") as f_in:
                            compressed_path = Path(f"{log_file}.gz")
                            with gzip.open(compressed_path, "wb") as f_out:
                                f_out.writelines(f_in)

                        # Remove original
                        log_file.unlink()
                        print(f"📦 Compressed old log: {log_file.name}")

            except Exception as e:
                print(f"⚠️ Log compression error: {e}")

    def query_events(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        user: str | None = None,
        outcome: str | None = None,
        min_risk: int | None = None,
        limit: int = 100,
    ) -> list[dict]:
        """
        Query audit events from database.
        """
        query = "SELECT * FROM audit_log WHERE 1=1"
        params = []

        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time.isoformat())

        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time.isoformat())

        if user:
            query += " AND user = ?"
            params.append(user)

        if outcome:
            query += " AND outcome = ?"
            params.append(outcome)

        if min_risk is not None:
            query += " AND risk_level >= ?"
            params.append(min_risk)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        with self.db_lock:
            cursor = self.db_conn.cursor()
            cursor.execute(query, params)

            columns = [desc[0] for desc in cursor.description]
            results = []

            for row in cursor.fetchall():
                event = dict(zip(columns, row, strict=False))

                # Parse JSON fields
                if event.get("details"):
                    event["details"] = json.loads(event["details"])
                if event.get("context"):
                    event["context"] = json.loads(event["context"])

                results.append(event)

        return results

    def get_statistics(self) -> dict:
        """Get audit statistics."""
        # Query database for additional stats
        with self.db_lock:
            cursor = self.db_conn.cursor()

            # Get counts by outcome
            cursor.execute("""
                SELECT outcome, COUNT(*) as count
                FROM audit_log
                WHERE timestamp >= datetime('now', '-24 hours')
                GROUP BY outcome
            """)

            outcomes_24h = dict(cursor.fetchall())

            # Get high-risk events
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM audit_log
                WHERE risk_level >= 8
                AND timestamp >= datetime('now', '-24 hours')
            """)

            high_risk_24h = cursor.fetchone()[0]

        return {
            "total_events": self.stats["total_events"],
            "blocked_operations": self.stats["blocked_operations"],
            "security_events": self.stats["security_events"],
            "errors": self.stats["errors"],
            "last_24h": {"outcomes": outcomes_24h, "high_risk_events": high_risk_24h},
            "recent_events": len(self.recent_events),
        }

    def verify_integrity(self, start_time: datetime, end_time: datetime) -> tuple[bool, list[str]]:
        """
        Verify log integrity for a time range.

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []

        events = self.query_events(start_time=start_time, end_time=end_time, limit=10000)

        for event in events:
            # Recalculate checksum
            data = f"{event['timestamp']}{event['level']}{event['operation']}{event['user']}{event['outcome']}"
            expected_checksum = hashlib.sha256(data.encode()).hexdigest()[:16]

            if event.get("checksum") != expected_checksum:
                issues.append(f"Checksum mismatch for event at {event['timestamp']}")

        # Check for gaps in timestamps
        if len(events) > 1:
            for i in range(1, len(events)):
                prev_time = datetime.fromisoformat(events[i - 1]["timestamp"])
                curr_time = datetime.fromisoformat(events[i]["timestamp"])

                # Check for suspicious gaps (> 1 hour)
                if (prev_time - curr_time).total_seconds() > 3600:
                    issues.append(f"Suspicious gap between {curr_time} and {prev_time}")

        return len(issues) == 0, issues

    def export_logs(self, output_file: str, format: str = "json", **query_params) -> None:
        """Export logs to file."""
        events = self.query_events(**query_params)

        output_path = Path(output_file)

        if format == "json":
            with output_path.open("w") as f:
                json.dump(events, f, indent=2, default=str)

        elif format == "csv":
            import csv

            if events:
                with output_path.open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=events[0].keys())
                    writer.writeheader()
                    writer.writerows(events)

        else:
            raise ValueError(f"Unsupported format: {format}")

        print(f"✅ Exported {len(events)} events to {output_file}")

    def add_alert_handler(self, handler) -> None:
        """Add custom alert handler function."""
        self.alert_handlers.append(handler)

    def close(self) -> None:
        """Clean up resources."""
        if hasattr(self, "db_conn"):
            self.db_conn.close()


if __name__ == "__main__":
    # Test the audit logger
    logger = AuditLogger()

    # Test various log events
    test_events = [
        ("rm -rf /", "blocked", LogLevel.CRITICAL, 10),
        ("git push origin main", "success", LogLevel.INFO, 2),
        ("DROP DATABASE prod", "blocked", LogLevel.SECURITY, 10),
        ("ls -la", "success", LogLevel.DEBUG, 0),
        ("chmod 777 /etc", "warned", LogLevel.WARNING, 8),
        ("python script.py", "failed", LogLevel.ERROR, 3),
    ]

    print("🔍 Audit Logger Test")
    print("=" * 50)

    for operation, outcome, level, risk in test_events:
        event_id = logger.log_event(
            operation=operation,
            outcome=outcome,
            level=level,
            risk_level=risk,
            details={"test": True},
            context={"environment": "development"},
        )

        print(f"Logged: {operation[:30]}... -> {outcome} (ID: {event_id})")

    # Query recent events
    print("\n📊 Recent Events:")
    recent = logger.query_events(limit=5)
    for event in recent:
        print(f"  {event['timestamp']}: {event['operation'][:30]}... -> {event['outcome']}")

    # Show statistics
    print("\n📈 Statistics:")
    stats = logger.get_statistics()
    print(json.dumps(stats, indent=2))

    # Verify integrity
    print("\n🔐 Integrity Check:")
    is_valid, issues = logger.verify_integrity(datetime.now() - timedelta(hours=1), datetime.now())
    print(f"  Valid: {is_valid}")
    if issues:
        for issue in issues:
            print(f"  Issue: {issue}")

    logger.close()
