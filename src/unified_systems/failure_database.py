#!/usr/bin/env python3
"""
Unified Failure Database - 統一失敗記録システム

すべてのシステム（KAIROS、RCA-Kaizen、PDCA Guardian）が共有する
統一された失敗記録データベース。

主要機能:
- 統一フォーマットでの失敗記録
- クロスシステム検索とクエリ
- 解決状態の追跡
- 関連失敗のリンク
- 後方互換性のためのアダプターシステム

設計原則:
- Single Source of Truth - データの一元管理
- Adapter Pattern - 既存システムとの互換性
- Event-Driven - 非同期通知サポート
- Extensible - 新規システムの追加容易性
"""

import json
import logging
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)


class FailureSeverity(Enum):
    """失敗の重要度"""

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ResolutionStatus(Enum):
    """解決状態"""

    PENDING = "pending"  # 未対応
    INVESTIGATING = "investigating"  # 調査中
    RESOLVED = "resolved"  # 解決済み
    IGNORED = "ignored"  # 無視（誤検知等）
    RECURRING = "recurring"  # 再発


class SourceSystem(Enum):
    """ソースシステム"""

    KAIROS = "kairos"
    RCA_KAIZEN = "rca_kaizen"
    PDCA_GUARDIAN = "pdca_guardian"
    UNIFIED_MCP = "unified_mcp"
    UNKNOWN = "unknown"


class UnifiedFailureEntry:
    """統一失敗エントリー"""

    def __init__(
        self,
        failure_id: str,
        source: SourceSystem,
        failure_type: str,
        description: str,
        severity: FailureSeverity = FailureSeverity.MEDIUM,
        context: dict[str, Any] | None = None,
        timestamp: str | None = None,
        resolution_status: ResolutionStatus = ResolutionStatus.PENDING,
        linked_records: list[str] | None = None,
        tags: list[str] | None = None,
    ) -> None:
        """
        初期化

        Args:
            failure_id: 失敗ID（UUID）
            source: ソースシステム
            failure_type: 失敗タイプ（port_conflict, service_failure等）
            description: 説明
            severity: 重要度
            context: コンテキスト情報
            timestamp: タイムスタンプ（ISO 8601形式）
            resolution_status: 解決状態
            linked_records: 関連レコードのID一覧
            tags: タグ一覧
        """
        self.id = failure_id
        self.source = source
        self.failure_type = failure_type
        self.description = description
        self.severity = severity
        self.context = context or {}
        self.timestamp = timestamp or datetime.now().isoformat()
        self.resolution_status = resolution_status
        self.linked_records = linked_records or []
        self.tags = tags or []

        # メタデータ
        self.created_at = self.timestamp
        self.updated_at = self.timestamp
        self.resolved_at: str | None = None
        self.resolution_details: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "source": self.source.value,
            "failure_type": self.failure_type,
            "description": self.description,
            "severity": self.severity.value,
            "context": self.context,
            "timestamp": self.timestamp,
            "resolution_status": self.resolution_status.value,
            "linked_records": self.linked_records,
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "resolved_at": self.resolved_at,
            "resolution_details": self.resolution_details,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UnifiedFailureEntry":
        """辞書から復元"""
        entry = cls(
            failure_id=data["id"],
            source=SourceSystem(data["source"]),
            failure_type=data["failure_type"],
            description=data["description"],
            severity=FailureSeverity(data.get("severity", "medium")),
            context=data.get("context", {}),
            timestamp=data.get("timestamp"),
            resolution_status=ResolutionStatus(data.get("resolution_status", "pending")),
            linked_records=data.get("linked_records", []),
            tags=data.get("tags", []),
        )

        entry.created_at = data.get("created_at", entry.timestamp)
        entry.updated_at = data.get("updated_at", entry.timestamp)
        entry.resolved_at = data.get("resolved_at")
        entry.resolution_details = data.get("resolution_details")

        return entry


class UnifiedFailureDatabase:
    """
    統一失敗記録データベース

    すべてのシステムが共有する失敗記録の単一ソース。
    アダプターパターンを使用して既存システムとの後方互換性を維持。
    """

    def __init__(self, storage_path: str = ".unified_db") -> None:
        """
        初期化

        Args:
            storage_path: ストレージディレクトリパス
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

        # データベースファイル
        self.db_file = self.storage_path / "failures.json"
        self.index_file = self.storage_path / "index.json"

        # メモリキャッシュ
        self._cache: dict[str, UnifiedFailureEntry] = {}
        self._index: dict[str, list[str]] = {}  # type → [failure_ids]

        # ロード
        self._load_database()

        logger.info(f"UnifiedFailureDatabase initialized: {len(self._cache)} entries")

    def _load_database(self) -> None:
        """データベースをロード"""
        # 失敗エントリをロード
        if self.db_file.exists():
            try:
                with open(self.db_file, encoding="utf-8") as f:
                    data = json.load(f)
                    for entry_data in data:
                        entry = UnifiedFailureEntry.from_dict(entry_data)
                        self._cache[entry.id] = entry
            except Exception as e:
                logger.error(f"Failed to load database: {e}")

        # インデックスをロード
        if self.index_file.exists():
            try:
                with open(self.index_file, encoding="utf-8") as f:
                    self._index = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load index: {e}")
        else:
            self._rebuild_index()

    def _save_database(self) -> None:
        """データベースを保存"""
        try:
            # 失敗エントリを保存
            with open(self.db_file, "w", encoding="utf-8") as f:
                data = [entry.to_dict() for entry in self._cache.values()]
                json.dump(data, f, ensure_ascii=False, indent=2)

            # インデックスを保存
            with open(self.index_file, "w", encoding="utf-8") as f:
                json.dump(self._index, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save database: {e}")

    def _rebuild_index(self) -> None:
        """インデックスを再構築"""
        self._index = {}

        for entry in self._cache.values():
            # failure_typeインデックス
            if entry.failure_type not in self._index:
                self._index[entry.failure_type] = []
            self._index[entry.failure_type].append(entry.id)

        logger.info(f"Index rebuilt: {len(self._index)} types")

    def record_failure(
        self,
        source_system: SourceSystem,
        failure_type: str,
        description: str,
        severity: FailureSeverity = FailureSeverity.MEDIUM,
        context: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> str:
        """
        失敗を記録

        Args:
            source_system: ソースシステム
            failure_type: 失敗タイプ
            description: 説明
            severity: 重要度
            context: コンテキスト情報
            tags: タグ一覧

        Returns:
            失敗ID
        """
        failure_id = str(uuid4())

        entry = UnifiedFailureEntry(
            failure_id=failure_id,
            source=source_system,
            failure_type=failure_type,
            description=description,
            severity=severity,
            context=context,
            tags=tags,
        )

        # キャッシュに追加
        self._cache[failure_id] = entry

        # インデックス更新
        if failure_type not in self._index:
            self._index[failure_type] = []
        self._index[failure_type].append(failure_id)

        # 保存
        self._save_database()

        logger.info(
            f"Recorded failure: {failure_id} "
            f"[{source_system.value}] {failure_type} "
            f"({severity.value})"
        )

        return failure_id

    def get_failure(self, failure_id: str) -> UnifiedFailureEntry | None:
        """
        失敗エントリを取得

        Args:
            failure_id: 失敗ID

        Returns:
            失敗エントリ（存在しない場合はNone）
        """
        return self._cache.get(failure_id)

    def query_failures(
        self,
        source: SourceSystem | None = None,
        failure_type: str | None = None,
        severity: FailureSeverity | None = None,
        resolution_status: ResolutionStatus | None = None,
        tags: list[str] | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int | None = None,
    ) -> list[UnifiedFailureEntry]:
        """
        失敗エントリを検索

        Args:
            source: ソースシステムでフィルタ
            failure_type: 失敗タイプでフィルタ
            severity: 重要度でフィルタ
            resolution_status: 解決状態でフィルタ
            tags: タグでフィルタ（全て含む必要がある）
            start_time: 開始時刻
            end_time: 終了時刻
            limit: 最大結果数

        Returns:
            失敗エントリのリスト（新しい順）
        """
        results = list(self._cache.values())

        # フィルタリング
        if source:
            results = [e for e in results if e.source == source]

        if failure_type:
            results = [e for e in results if e.failure_type == failure_type]

        if severity:
            results = [e for e in results if e.severity == severity]

        if resolution_status:
            results = [e for e in results if e.resolution_status == resolution_status]

        if tags:
            results = [e for e in results if all(tag in e.tags for tag in tags)]

        if start_time:
            start_iso = start_time.isoformat()
            results = [e for e in results if e.timestamp >= start_iso]

        if end_time:
            end_iso = end_time.isoformat()
            results = [e for e in results if e.timestamp <= end_iso]

        # ソート（新しい順）
        results.sort(key=lambda e: e.timestamp, reverse=True)

        # 制限
        if limit:
            results = results[:limit]

        return results

    def update_resolution_status(
        self,
        failure_id: str,
        status: ResolutionStatus,
        resolution_details: str | None = None,
    ) -> bool:
        """
        解決状態を更新

        Args:
            failure_id: 失敗ID
            status: 新しい解決状態
            resolution_details: 解決の詳細

        Returns:
            成功した場合True
        """
        entry = self._cache.get(failure_id)
        if not entry:
            logger.warning(f"Failure {failure_id} not found")
            return False

        entry.resolution_status = status
        entry.updated_at = datetime.now().isoformat()

        if status == ResolutionStatus.RESOLVED:
            entry.resolved_at = entry.updated_at

        if resolution_details:
            entry.resolution_details = resolution_details

        self._save_database()

        logger.info(f"Updated resolution status: {failure_id} -> {status.value}")
        return True

    def link_related_failures(self, failure_ids: list[str]) -> bool:
        """
        関連する失敗をリンク

        Args:
            failure_ids: リンクする失敗IDのリスト

        Returns:
            成功した場合True
        """
        # すべての失敗が存在することを確認
        for fid in failure_ids:
            if fid not in self._cache:
                logger.warning(f"Failure {fid} not found")
                return False

        # 相互にリンク
        for fid in failure_ids:
            entry = self._cache[fid]
            for other_fid in failure_ids:
                if other_fid != fid and other_fid not in entry.linked_records:
                    entry.linked_records.append(other_fid)
            entry.updated_at = datetime.now().isoformat()

        self._save_database()

        logger.info(f"Linked {len(failure_ids)} failures together")
        return True

    def get_statistics(self) -> dict[str, Any]:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        total = len(self._cache)

        # ソースシステム別
        by_source = {}
        for system in SourceSystem:
            count = len([e for e in self._cache.values() if e.source == system])
            if count > 0:
                by_source[system.value] = count

        # 重要度別
        by_severity = {}
        for sev in FailureSeverity:
            count = len([e for e in self._cache.values() if e.severity == sev])
            if count > 0:
                by_severity[sev.value] = count

        # 解決状態別
        by_status = {}
        for status in ResolutionStatus:
            count = len([e for e in self._cache.values() if e.resolution_status == status])
            if count > 0:
                by_status[status.value] = count

        # 失敗タイプ別（トップ10）
        type_counts = {}
        for entry in self._cache.values():
            type_counts[entry.failure_type] = type_counts.get(entry.failure_type, 0) + 1

        top_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:10]

        return {
            "total_failures": total,
            "by_source": by_source,
            "by_severity": by_severity,
            "by_status": by_status,
            "top_failure_types": dict(top_types),
            "storage_path": str(self.storage_path),
        }

    def cleanup_old_entries(self, days: int = 90) -> int:
        """
        古いエントリをクリーンアップ

        Args:
            days: 保持日数

        Returns:
            削除したエントリ数
        """
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_iso = cutoff.isoformat()

        to_delete = [
            entry.id
            for entry in self._cache.values()
            if entry.timestamp < cutoff_iso
            and entry.resolution_status in [ResolutionStatus.RESOLVED, ResolutionStatus.IGNORED]
        ]

        for failure_id in to_delete:
            del self._cache[failure_id]

        if to_delete:
            self._rebuild_index()
            self._save_database()
            logger.info(f"Cleaned up {len(to_delete)} old entries")

        return len(to_delete)


# グローバルインスタンス
_database: UnifiedFailureDatabase | None = None


def get_database(storage_path: str = ".unified_db") -> UnifiedFailureDatabase:
    """
    グローバルデータベースインスタンスを取得

    Args:
        storage_path: ストレージパス

    Returns:
        UnifiedFailureDatabase
    """
    global _database
    if _database is None:
        _database = UnifiedFailureDatabase(storage_path)
    return _database
