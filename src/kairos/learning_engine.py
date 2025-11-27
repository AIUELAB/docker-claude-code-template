#!/usr/bin/env python3
"""
KAIROS Learning Engine
RCA-Kaizen統合による失敗パターン学習エンジン

UnifiedFailureDatabase統合版 - Phase 1 Week 2
"""

import json
import logging
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# UnifiedFailureDatabase統合
try:
    from ..unified_systems import (
        create_kairos_adapter,
        get_database,
    )

    UNIFIED_DB_AVAILABLE = True
except ImportError:
    logger.warning("UnifiedFailureDatabase not available - using local storage only")
    UNIFIED_DB_AVAILABLE = False


class LearningEngine:
    """
    学習エンジン（RCA-Kaizen統合）

    過去の失敗パターンから学習し、再発を防止
    """

    def __init__(self, kairos_dir: str, project_root: str = ".") -> None:
        """
        初期化

        Args:
            kairos_dir: KAIROSディレクトリパス
            project_root: プロジェクトルート
        """
        self.kairos_dir = Path(kairos_dir)
        self.project_root = Path(project_root)
        self.learning_file = self.kairos_dir / "learning_data.json"

        # 学習データ（後方互換性のため維持）
        self.learning_data: dict[str, Any] = self._load_learning_data()

        # UnifiedFailureDatabase統合
        self.unified_db = None
        self.unified_adapter = None
        if UNIFIED_DB_AVAILABLE:
            try:
                self.unified_db = get_database(str(self.project_root / ".unified_db"))
                self.unified_adapter = create_kairos_adapter(self.unified_db)
                logger.info("✅ UnifiedFailureDatabase integration enabled")
            except Exception as e:
                logger.warning(f"Failed to initialize UnifiedFailureDatabase: {e}")

        # RCA-Kaizen統合チェック
        self.rca_available = self._check_rca_availability()

        if self.rca_available:
            logger.info("✅ RCA-Kaizen integration enabled")
        else:
            logger.info("ℹ️ RCA-Kaizen not available - using local learning")

        # 統計情報
        self.stats = {
            "patterns_learned": 0,
            "warnings_issued": 0,
            "failures_prevented": 0,
        }

    def _check_rca_availability(self) -> bool:
        """
        RCA-Kaizenの利用可能性をチェック

        Returns:
            利用可能ならTrue
        """
        # RCA-Kaizen関連ファイルの存在確認
        rca_init = self.project_root / "src" / "rca_kaizen" / "__init__.py"
        return rca_init.exists()

    def learn_from_failure(
        self,
        task_description: str,
        error_type: str,
        error_details: str,
        context: dict[str, Any] | None = None,
    ) -> None:
        """
        失敗から学習（UnifiedFailureDatabase統合版）

        Dual-write strategy:
        1. Write to legacy learning_data (existing functionality)
        2. Write to UnifiedFailureDatabase (new functionality)

        Args:
            task_description: タスク説明
            error_type: エラータイプ
            error_details: エラー詳細
            context: コンテキスト
        """
        self.stats["patterns_learned"] += 1

        if context is None:
            context = {}

        # Phase 1: Existing functionality (maintained for backward compatibility)
        failure_pattern = {
            "task": task_description,
            "error_type": error_type,
            "error_details": error_details,
            "context": context,
            "timestamp": datetime.now().isoformat(),
            "occurrence_count": 1,
        }

        # パターンキーを生成（類似失敗の検出用）
        pattern_key = self._generate_pattern_key(task_description, error_type)

        # 既存パターンの更新または新規追加
        if "failure_patterns" not in self.learning_data:
            self.learning_data["failure_patterns"] = {}

        if pattern_key in self.learning_data["failure_patterns"]:
            # 既存パターン - 発生回数を増やす
            existing = self.learning_data["failure_patterns"][pattern_key]
            existing["occurrence_count"] += 1
            existing["last_occurrence"] = datetime.now().isoformat()
            existing["contexts"].append(context)

            logger.warning(
                f"⚠️ Recurring failure pattern detected! "
                f"Occurrence #{existing['occurrence_count']}: {error_type}"
            )
        else:
            # 新規パターン
            failure_pattern["contexts"] = [context]
            self.learning_data["failure_patterns"][pattern_key] = failure_pattern

            logger.info(f"📚 New failure pattern learned: {error_type}")

        self._save_learning_data()

        # Phase 2: NEW - Write to UnifiedFailureDatabase via adapter
        if self.unified_adapter:
            try:
                kairos_legacy_format = {
                    "task_id": pattern_key,
                    "task_description": task_description,
                    "failure_type": error_type,
                    "error_details": error_details,
                    "context": context,
                    "timestamp": datetime.now().isoformat(),
                    "resolved": False,
                }

                failure_id = self.unified_adapter.record_failure(kairos_legacy_format)
                logger.debug(f"📊 Recorded in UnifiedFailureDatabase: {failure_id}")

            except Exception as e:
                logger.warning(f"Failed to record in UnifiedFailureDatabase: {e}")
                # Continue execution - UnifiedDB failure should not break existing functionality

        # Phase 3: RCA-Kaizen reporting (existing functionality)
        if self.rca_available:
            self._report_to_rca(failure_pattern)

    def check_for_known_issues(
        self, task_description: str, context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        既知の問題をチェック（UnifiedFailureDatabase統合版）

        Checks both legacy learning_data and UnifiedFailureDatabase
        for comprehensive cross-system issue detection.

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            チェック結果（has_warnings, warnings, recommendations）
        """
        if context is None:
            context = {}

        warnings = []
        recommendations = []

        # Phase 1: Check legacy learning_data (existing functionality)
        if "failure_patterns" in self.learning_data:
            for _pattern_key, pattern in self.learning_data["failure_patterns"].items():
                # パターンマッチング
                if self._matches_pattern(task_description, context, pattern):
                    self.stats["warnings_issued"] += 1

                    severity = self._calculate_severity(pattern)

                    warning = {
                        "severity": severity,
                        "error_type": pattern["error_type"],
                        "occurrence_count": pattern["occurrence_count"],
                        "last_occurrence": pattern.get("last_occurrence"),
                        "message": f"⚠️ Known issue: {pattern['error_type']} "
                        f"(occurred {pattern['occurrence_count']} times)",
                        "source": "KAIROS_local",
                    }

                    warnings.append(warning)

                    # 推奨アクション
                    recommendation = self._generate_recommendation(pattern)
                    if recommendation:
                        recommendations.append(recommendation)

        # Phase 2: Check UnifiedFailureDatabase for cross-system issues
        if self.unified_db:
            try:
                # Extract keywords from task description
                task_words = set(task_description.lower().split())

                # Query recent failures from all systems
                from datetime import timedelta

                recent_failures = self.unified_db.query_failures(
                    start_time=datetime.now() - timedelta(days=30),
                    limit=50,
                )

                for failure in recent_failures:
                    # Simple keyword matching
                    failure_words = set(
                        f"{failure.failure_type} {failure.description}".lower().split()
                    )
                    common_words = task_words & failure_words

                    if len(common_words) >= 2:
                        self.stats["warnings_issued"] += 1

                        warning = {
                            "severity": failure.severity.value,
                            "error_type": failure.failure_type,
                            "occurrence_count": 1,  # UnifiedDB doesn't track this yet
                            "last_occurrence": failure.timestamp,
                            "message": f"⚠️ Cross-system issue: {failure.failure_type} "
                            f"from {failure.source.value}",
                            "source": failure.source.value,
                            "description": failure.description,
                        }

                        warnings.append(warning)

                        # Add cross-system recommendation
                        if failure.source.value != "kairos":
                            recommendations.append(
                                f"💡 Similar issue detected in {failure.source.value}. "
                                f"Review: {failure.description}"
                            )

            except Exception as e:
                logger.debug(f"UnifiedDB query failed (non-critical): {e}")

        if warnings:
            logger.warning(f"⚠️ {len(warnings)} known issues detected for this task")

        return {
            "has_warnings": len(warnings) > 0,
            "warnings": warnings,
            "recommendations": recommendations,
        }

    def _generate_pattern_key(self, task: str, error_type: str) -> str:
        """
        パターンキーを生成

        Args:
            task: タスク
            error_type: エラータイプ

        Returns:
            パターンキー
        """
        # タスクの最初の50文字 + エラータイプ
        task_prefix = task[:50].lower().replace(" ", "_")
        error_prefix = error_type.lower().replace(" ", "_")

        return f"{task_prefix}_{error_prefix}"

    def _matches_pattern(self, task: str, context: dict[str, Any], pattern: dict[str, Any]) -> bool:
        """
        タスクが失敗パターンに一致するかチェック

        Args:
            task: タスク
            context: コンテキスト
            pattern: 失敗パターン

        Returns:
            一致するならTrue
        """
        # タスク説明の類似度チェック（簡易版）
        task_lower = task.lower()
        pattern_task_lower = pattern["task"].lower()

        # 共通キーワードの存在確認
        task_words = set(task_lower.split())
        pattern_words = set(pattern_task_lower.split())

        common_words = task_words & pattern_words
        if len(common_words) < 2:
            return False

        # コンテキストの類似性チェック
        pattern_contexts = pattern.get("contexts", [])
        if not pattern_contexts:
            return True

        # 最新のコンテキストと比較
        latest_context = pattern_contexts[-1]

        # ファイル数が近い
        file_count = context.get("file_count", 0)
        pattern_file_count = latest_context.get("file_count", 0)

        if file_count > 0 and pattern_file_count > 0:
            if abs(file_count - pattern_file_count) <= 5:
                return True

        return True

    def _calculate_severity(self, pattern: dict[str, Any]) -> str:
        """
        パターンの重要度を計算

        Args:
            pattern: 失敗パターン

        Returns:
            重要度（low/medium/high/critical）
        """
        occurrence_count = pattern.get("occurrence_count", 1)

        if occurrence_count >= 5:
            return "critical"
        elif occurrence_count >= 3:
            return "high"
        elif occurrence_count >= 2:
            return "medium"
        else:
            return "low"

    def _generate_recommendation(self, pattern: dict[str, Any]) -> str | None:
        """
        失敗パターンに基づく推奨アクションを生成

        Args:
            pattern: 失敗パターン

        Returns:
            推奨アクション
        """
        error_type = pattern.get("error_type", "").lower()
        occurrence = pattern.get("occurrence_count", 1)

        # エラータイプに応じた推奨
        if "port" in error_type or "conflict" in error_type:
            return (
                "💡 Recommendation: Check for port conflicts and "
                "ensure no duplicate services are running"
            )

        elif "dependency" in error_type or "import" in error_type:
            return (
                "💡 Recommendation: Verify all dependencies are installed "
                "and versions are compatible"
            )

        elif "permission" in error_type or "access" in error_type:
            return "💡 Recommendation: Check file permissions and " "ensure proper access rights"

        elif occurrence >= 3:
            return (
                f"💡 Recommendation: This issue has occurred {occurrence} times. "
                f"Consider reviewing the root cause and implementing a permanent fix"
            )

        return None

    def _report_to_rca(self, failure_pattern: dict[str, Any]) -> None:
        """
        RCA-Kaizenに失敗パターンを報告

        Args:
            failure_pattern: 失敗パターン
        """
        # TODO: 実際のRCA-Kaizen API呼び出し
        logger.debug(f"📡 Reported to RCA-Kaizen: {failure_pattern['error_type']}")

    def get_failure_statistics(self) -> dict[str, Any]:
        """
        失敗統計を取得

        Returns:
            統計情報
        """
        if "failure_patterns" not in self.learning_data:
            return {"total_patterns": 0}

        patterns = self.learning_data["failure_patterns"]

        # エラータイプ別の集計
        error_type_counts = defaultdict(int)
        total_occurrences = 0

        for pattern in patterns.values():
            error_type = pattern.get("error_type", "unknown")
            occurrence = pattern.get("occurrence_count", 1)

            error_type_counts[error_type] += occurrence
            total_occurrences += occurrence

        # 重要度別の集計
        severity_counts = defaultdict(int)
        for pattern in patterns.values():
            severity = self._calculate_severity(pattern)
            severity_counts[severity] += 1

        return {
            "total_patterns": len(patterns),
            "total_occurrences": total_occurrences,
            "by_error_type": dict(error_type_counts),
            "by_severity": dict(severity_counts),
            "most_common": sorted(error_type_counts.items(), key=lambda x: x[1], reverse=True)[:5],
        }

    def get_stats(self) -> dict[str, Any]:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            "total_patterns": len(self.learning_data.get("failure_patterns", {})),
            "rca_enabled": self.rca_available,
        }

    def _load_learning_data(self) -> dict[str, Any]:
        """
        学習データをロード

        Returns:
            学習データ
        """
        if self.learning_file.exists():
            with self.learning_file.open() as f:
                return json.load(f)
        return {}

    def _save_learning_data(self) -> None:
        """学習データを保存"""
        with self.learning_file.open("w") as f:
            json.dump(self.learning_data, f, indent=2, ensure_ascii=False)
