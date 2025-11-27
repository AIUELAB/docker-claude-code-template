#!/usr/bin/env python3
"""
PDCA Guardian Adapter - PDCA Guardian統合アダプター

PDCA GuardianシステムとUnifiedFailureDatabaseの橋渡し。
project_memory.jsonのfailed_patternsフォーマットとの互換性を維持。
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


class PDCAAdapter(BaseAdapter):
    """
    PDCA Guardianアダプター

    PDCA Guardianのfailed_patternsフォーマット:
    {
        "pattern": str,
        "description": str,
        "rule_violated": str,
        "count": int,
        "last_occurrence": str,
        "severity": str,
        "context": dict (optional)
    }
    """

    def __init__(self, database: UnifiedFailureDatabase) -> None:
        """初期化"""
        super().__init__(database, SourceSystem.PDCA_GUARDIAN)

    def convert_to_unified_format(
        self,
        legacy_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        PDCA Guardianデータを統一フォーマットに変換

        Args:
            legacy_data: PDCA Guardianのfailed_patternsデータ

        Returns:
            統一フォーマットのデータ
        """
        # 失敗タイプ（ルール違反）
        rule_violated = legacy_data.get("rule_violated", "unknown")
        failure_type = f"rule_violation:{rule_violated}"

        # 説明
        pattern = legacy_data.get("pattern", "")
        description = legacy_data.get("description", "")
        full_description = f"[{pattern}] {description}" if pattern else description

        # 重要度
        severity_str = legacy_data.get("severity", "medium")
        severity = self._map_severity(severity_str)

        # コンテキスト
        context = {
            "pattern": pattern,
            "rule_violated": rule_violated,
            "count": legacy_data.get("count", 1),
            "last_occurrence": legacy_data.get("last_occurrence"),
            "original_context": legacy_data.get("context", {}),
        }

        # タグ
        tags = [f"rule:{rule_violated}"]
        count = legacy_data.get("count", 1)
        if count > 1:
            tags.append("recurring")
            tags.append(f"count:{count}")

        # 統一フォーマット
        return {
            "failure_type": failure_type,
            "description": full_description,
            "severity": severity,
            "context": context,
            "tags": tags,
        }

    def convert_from_unified_format(
        self,
        unified_entry: UnifiedFailureEntry,
    ) -> dict[str, Any]:
        """
        統一フォーマットをPDCA Guardianデータに変換

        Args:
            unified_entry: 統一フォーマットのエントリ

        Returns:
            PDCA Guardianのデータ形式
        """
        # コンテキストから情報を取得
        context = unified_entry.context
        pattern = context.get("pattern", "")
        rule_violated = context.get("rule_violated", "")

        # 説明から[pattern]を除去
        description = unified_entry.description
        if description.startswith("[") and "]" in description:
            description = description.split("]", 1)[1].strip()

        # カウント
        count = context.get("count", 1)

        # 最終発生時刻
        last_occurrence = context.get("last_occurrence", unified_entry.timestamp)

        # 重要度
        severity = unified_entry.severity.value

        # レガシーフォーマット
        legacy_data = {
            "pattern": pattern,
            "description": description,
            "rule_violated": rule_violated,
            "count": count,
            "last_occurrence": last_occurrence,
            "severity": severity,
        }

        # オプション項目
        original_context = context.get("original_context", {})
        if original_context:
            legacy_data["context"] = original_context

        return legacy_data

    def record_rule_violation(
        self,
        rule_violated: str,
        pattern: str,
        description: str,
        severity: str = "medium",
        context: dict[str, Any] | None = None,
    ) -> str:
        """
        ルール違反を記録（PDCA Guardian互換インターフェース）

        Args:
            rule_violated: 違反したルール
            pattern: 失敗パターン
            description: 説明
            severity: 重要度
            context: コンテキスト

        Returns:
            失敗ID
        """
        legacy_data = {
            "rule_violated": rule_violated,
            "pattern": pattern,
            "description": description,
            "severity": severity,
            "count": 1,
            "last_occurrence": None,  # 自動設定
            "context": context or {},
        }

        return self.record_failure(legacy_data)

    def increment_pattern_count(
        self,
        failure_id: str,
    ) -> bool:
        """
        パターンのカウントを増加

        Args:
            failure_id: 失敗ID

        Returns:
            成功した場合True
        """
        entry = self.database.get_failure(failure_id)
        if not entry:
            return False

        # カウントを増加
        current_count = entry.context.get("count", 1)
        entry.context["count"] = current_count + 1
        entry.context["last_occurrence"] = entry.timestamp

        # recurringタグを追加
        if "recurring" not in entry.tags:
            entry.tags.append("recurring")
        entry.tags.append(f"count:{entry.context['count']}")

        # 保存（内部的にはdatabaseのsaveを呼ぶ必要があるが、
        # 簡略化のためupdateを実装）
        # TODO: DatabaseにUpdate APIを追加

        logger.info(f"Incremented pattern count: {failure_id} -> {entry.context['count']}")
        return True


def create_pdca_adapter(
    database: UnifiedFailureDatabase,
) -> PDCAAdapter:
    """
    PDCA Guardianアダプターを作成

    Args:
        database: UnifiedFailureDatabase

    Returns:
        PDCAAdapter
    """
    return PDCAAdapter(database)
