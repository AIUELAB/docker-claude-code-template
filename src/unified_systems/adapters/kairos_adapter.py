#!/usr/bin/env python3
"""
KAIROS Adapter - KAIROS統合アダプター

KAIROSシステムとUnifiedFailureDatabaseの橋渡し。
LearningEngineのfailure_history.jsonフォーマットとの互換性を維持。
"""

import logging
from typing import Any

from ..failure_database import (
    FailureSeverity,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)
from .base_adapter import BaseAdapter

logger = logging.getLogger(__name__)


class KAIROSAdapter(BaseAdapter):
    """
    KAIROSアダプター

    KAIROSのfailure_history.jsonフォーマット:
    {
        "task_id": str,
        "task_description": str,
        "failure_type": str,
        "error_details": str,
        "context": dict,
        "timestamp": str,
        "resolved": bool,
        "resolution": str (optional),
        "similar_failures": list (optional)
    }
    """

    def __init__(self, database: UnifiedFailureDatabase) -> None:
        """初期化"""
        super().__init__(database, SourceSystem.KAIROS)

    def convert_to_unified_format(
        self,
        legacy_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        KAIROSデータを統一フォーマットに変換

        Args:
            legacy_data: KAIROSのfailure_history.jsonデータ

        Returns:
            統一フォーマットのデータ
        """
        # 失敗タイプ
        failure_type = legacy_data.get("failure_type", "unknown")

        # 説明（タスク説明 + エラー詳細）
        task_desc = legacy_data.get("task_description", "")
        error_details = legacy_data.get("error_details", "")
        description = f"{task_desc}: {error_details}" if task_desc else error_details

        # 重要度（コンテキストから推測）
        severity = self._infer_severity_from_context(legacy_data.get("context", {}))

        # コンテキスト
        context = {
            "task_id": legacy_data.get("task_id"),
            "original_context": legacy_data.get("context", {}),
        }

        # タグ
        tags = []
        if legacy_data.get("resolved"):
            tags.append("resolved")
        if legacy_data.get("similar_failures"):
            tags.append("recurring")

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
        統一フォーマットをKAIROSデータに変換

        Args:
            unified_entry: 統一フォーマットのエントリ

        Returns:
            KAIROSのデータ形式
        """
        # コンテキストからtask_idを取得
        context = unified_entry.context
        task_id = context.get("task_id", unified_entry.id)

        # 説明を分割
        description_parts = unified_entry.description.split(": ", 1)
        task_description = description_parts[0] if len(description_parts) > 1 else ""
        error_details = (
            description_parts[1] if len(description_parts) > 1 else unified_entry.description
        )

        # 解決状態
        resolved = unified_entry.resolution_status.value in ["resolved", "ignored"]

        # レガシーフォーマット
        legacy_data = {
            "task_id": task_id,
            "task_description": task_description,
            "failure_type": unified_entry.failure_type,
            "error_details": error_details,
            "context": context.get("original_context", {}),
            "timestamp": unified_entry.timestamp,
            "resolved": resolved,
        }

        # オプション項目
        if unified_entry.resolution_details:
            legacy_data["resolution"] = unified_entry.resolution_details

        if "recurring" in unified_entry.tags:
            # リンクされた失敗をsimilar_failuresとして表現
            legacy_data["similar_failures"] = unified_entry.linked_records

        return legacy_data

    def _infer_severity_from_context(
        self,
        context: dict[str, Any],
    ) -> FailureSeverity:
        """
        コンテキストから重要度を推測

        Args:
            context: コンテキスト情報

        Returns:
            推測された重要度
        """
        # 複雑度ベースの推測
        complexity = context.get("complexity", "").lower()
        if complexity == "critical":
            return FailureSeverity.CRITICAL
        elif complexity == "complex":
            return FailureSeverity.HIGH
        elif complexity == "moderate":
            return FailureSeverity.MEDIUM
        elif complexity == "simple":
            return FailureSeverity.LOW

        # エラータイプベースの推測
        error_type = context.get("error_type", "").lower()
        if "crash" in error_type or "critical" in error_type:
            return FailureSeverity.CRITICAL
        elif "error" in error_type:
            return FailureSeverity.HIGH
        elif "warning" in error_type:
            return FailureSeverity.MEDIUM

        # デフォルト
        return FailureSeverity.MEDIUM


def create_kairos_adapter(
    database: UnifiedFailureDatabase,
) -> KAIROSAdapter:
    """
    KAIROSアダプターを作成

    Args:
        database: UnifiedFailureDatabase

    Returns:
        KAIROSAdapter
    """
    return KAIROSAdapter(database)
