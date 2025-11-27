#!/usr/bin/env python3
"""
RCA-Kaizen Adapter - RCA-Kaizen統合アダプター

RCA-KaizenシステムとUnifiedFailureDatabaseの橋渡し。
StartupIssueTrackerのstartup_issues.jsonフォーマットとの互換性を維持。
"""

import logging
from typing import Any

from ..failure_database import (
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)
from .base_adapter import BaseAdapter

logger = logging.getLogger(__name__)


class RCAAdapter(BaseAdapter):
    """
    RCA-Kaizenアダプター

    RCA-Kaizenのstartup_issues.jsonフォーマット:
    {
        "timestamp": str,
        "issue_type": str,
        "service_name": str,
        "description": str,
        "severity": str,
        "resolution": str (optional),
        "metadata": dict (optional)
    }
    """

    def __init__(self, database: UnifiedFailureDatabase) -> None:
        """初期化"""
        super().__init__(database, SourceSystem.RCA_KAIZEN)

    def convert_to_unified_format(
        self,
        legacy_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        RCA-Kaizenデータを統一フォーマットに変換

        Args:
            legacy_data: RCA-Kaizenのstartup_issues.jsonデータ

        Returns:
            統一フォーマットのデータ
        """
        # 失敗タイプ
        issue_type = legacy_data.get("issue_type", "unknown")
        service_name = legacy_data.get("service_name", "")
        failure_type = f"{issue_type}:{service_name}" if service_name else issue_type

        # 説明
        description = legacy_data.get("description", "")

        # 重要度
        severity_str = legacy_data.get("severity", "WARNING")
        severity = self._map_severity(severity_str)

        # コンテキスト
        context = {
            "service_name": service_name,
            "issue_type": issue_type,
            "metadata": legacy_data.get("metadata", {}),
        }

        # タグ
        tags = []
        if service_name:
            tags.append(f"service:{service_name}")
        if legacy_data.get("resolution"):
            tags.append("has_resolution")

        # 統一フォーマット
        return {
            "failure_type": failure_type,
            "description": description,
            "severity": severity,
            "context": context,
            "tags": tags,
        }

    def convert_from_unified_format(
        self,
        unified_entry: UnifiedFailureEntry,
    ) -> dict[str, Any]:
        """
        統一フォーマットをRCA-Kaizenデータに変換

        Args:
            unified_entry: 統一フォーマットのエントリ

        Returns:
            RCA-Kaizenのデータ形式
        """
        # コンテキストから情報を取得
        context = unified_entry.context
        service_name = context.get("service_name", "")
        issue_type = context.get("issue_type", unified_entry.failure_type)

        # タイムスタンプ
        timestamp = unified_entry.timestamp

        # 重要度
        severity = unified_entry.severity.value.upper()

        # レガシーフォーマット
        legacy_data = {
            "timestamp": timestamp,
            "issue_type": issue_type,
            "service_name": service_name,
            "description": unified_entry.description,
            "severity": severity,
        }

        # オプション項目
        if unified_entry.resolution_details:
            legacy_data["resolution"] = unified_entry.resolution_details

        metadata = context.get("metadata", {})
        if metadata:
            legacy_data["metadata"] = metadata

        return legacy_data

    def record_startup_issue(
        self,
        issue_type: str,
        service_name: str,
        description: str,
        severity: str = "WARNING",
        resolution: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """
        起動時問題を記録（RCA-Kaizen互換インターフェース）

        Args:
            issue_type: 問題タイプ
            service_name: サービス名
            description: 説明
            severity: 重要度
            resolution: 解決方法
            metadata: メタデータ

        Returns:
            失敗ID
        """
        legacy_data = {
            "issue_type": issue_type,
            "service_name": service_name,
            "description": description,
            "severity": severity,
            "resolution": resolution,
            "metadata": metadata or {},
        }

        return self.record_failure(legacy_data)


def create_rca_adapter(
    database: UnifiedFailureDatabase,
) -> RCAAdapter:
    """
    RCA-Kaizenアダプターを作成

    Args:
        database: UnifiedFailureDatabase

    Returns:
        RCAAdapter
    """
    return RCAAdapter(database)
