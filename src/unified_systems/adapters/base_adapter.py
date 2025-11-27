#!/usr/bin/env python3
"""
Base Adapter - アダプター基底クラス

既存システムとUnifiedFailureDatabaseの橋渡しを行う
アダプターパターンの基底クラス。
"""

import logging
from abc import ABC, abstractmethod
from typing import Any

from ..failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


class BaseAdapter(ABC):
    """
    アダプター基底クラス

    既存システムのデータフォーマットをUnifiedFailureDatabaseの
    統一フォーマットに変換する。
    """

    def __init__(
        self,
        database: UnifiedFailureDatabase,
        source_system: SourceSystem,
    ) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase
            source_system: ソースシステム
        """
        self.database = database
        self.source_system = source_system

        logger.info(f"{source_system.value} adapter initialized")

    @abstractmethod
    def convert_to_unified_format(
        self,
        legacy_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        レガシーデータを統一フォーマットに変換

        Args:
            legacy_data: 既存システムのデータ形式

        Returns:
            統一フォーマットのデータ
        """
        pass

    @abstractmethod
    def convert_from_unified_format(
        self,
        unified_entry: UnifiedFailureEntry,
    ) -> dict[str, Any]:
        """
        統一フォーマットをレガシーデータに変換

        Args:
            unified_entry: 統一フォーマットのエントリ

        Returns:
            既存システムのデータ形式
        """
        pass

    def record_failure(
        self,
        legacy_data: dict[str, Any],
    ) -> str:
        """
        レガシーデータを統一DBに記録

        Args:
            legacy_data: 既存システムのデータ形式

        Returns:
            失敗ID
        """
        # 統一フォーマットに変換
        unified_data = self.convert_to_unified_format(legacy_data)

        # 統一DBに記録
        failure_id = self.database.record_failure(
            source_system=self.source_system,
            failure_type=unified_data["failure_type"],
            description=unified_data["description"],
            severity=unified_data.get("severity", FailureSeverity.MEDIUM),
            context=unified_data.get("context", {}),
            tags=unified_data.get("tags", []),
        )

        logger.info(f"Recorded failure via {self.source_system.value} adapter: {failure_id}")

        return failure_id

    def query_failures(
        self,
        **kwargs,
    ) -> list[dict[str, Any]]:
        """
        失敗エントリを検索（レガシーフォーマットで返す）

        Args:
            **kwargs: クエリパラメータ

        Returns:
            既存システムのデータ形式のリスト
        """
        # 統一DBから検索
        unified_entries = self.database.query_failures(
            source=self.source_system,
            **kwargs,
        )

        # レガシーフォーマットに変換
        legacy_data = [self.convert_from_unified_format(entry) for entry in unified_entries]

        return legacy_data

    def notify(self, unified_entry: UnifiedFailureEntry) -> None:
        """
        統一DBから既存システムへの通知

        Args:
            unified_entry: 統一フォーマットのエントリ
        """
        # デフォルトは何もしない
        # 各アダプターで必要に応じてオーバーライド
        pass

    def _map_severity(self, legacy_severity: str) -> FailureSeverity:
        """
        レガシーの重要度を統一フォーマットにマッピング

        Args:
            legacy_severity: レガシーの重要度文字列

        Returns:
            統一フォーマットの重要度
        """
        severity_map = {
            "info": FailureSeverity.INFO,
            "low": FailureSeverity.LOW,
            "warning": FailureSeverity.MEDIUM,
            "medium": FailureSeverity.MEDIUM,
            "high": FailureSeverity.HIGH,
            "error": FailureSeverity.HIGH,
            "critical": FailureSeverity.CRITICAL,
        }

        return severity_map.get(
            legacy_severity.lower(),
            FailureSeverity.MEDIUM,
        )

    def _map_resolution_status(
        self,
        legacy_status: str | None,
    ) -> ResolutionStatus:
        """
        レガシーの解決状態を統一フォーマットにマッピング

        Args:
            legacy_status: レガシーの解決状態文字列

        Returns:
            統一フォーマットの解決状態
        """
        if not legacy_status:
            return ResolutionStatus.PENDING

        status_map = {
            "pending": ResolutionStatus.PENDING,
            "investigating": ResolutionStatus.INVESTIGATING,
            "resolved": ResolutionStatus.RESOLVED,
            "fixed": ResolutionStatus.RESOLVED,
            "completed": ResolutionStatus.RESOLVED,
            "ignored": ResolutionStatus.IGNORED,
            "recurring": ResolutionStatus.RECURRING,
        }

        return status_map.get(
            legacy_status.lower(),
            ResolutionStatus.PENDING,
        )
