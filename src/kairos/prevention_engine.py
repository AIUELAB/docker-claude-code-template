#!/usr/bin/env python3
"""
KAIROS Prevention Engine
プロアクティブな再発防止エンジン
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """リスクレベル"""

    SAFE = 0  # 安全（リスクなし）
    LOW = 25  # 低リスク
    MEDIUM = 50  # 中リスク
    HIGH = 75  # 高リスク
    CRITICAL = 100  # 危険（実行非推奨）


class PreventionEngine:
    """
    プロアクティブ再発防止エンジン

    タスク実行前にリスクを評価し、問題を未然に防止
    """

    # リスク評価の閾値
    SAFE_THRESHOLD = 0
    LOW_THRESHOLD = 25
    MEDIUM_THRESHOLD = 50
    HIGH_THRESHOLD = 75
    CRITICAL_THRESHOLD = 90

    def __init__(
        self,
        duplicate_detector=None,
        learning_engine=None,
        memory_manager=None,
    ) -> None:
        """
        初期化

        Args:
            duplicate_detector: DuplicateDetectorインスタンス
            learning_engine: LearningEngineインスタンス
            memory_manager: MemoryManagerインスタンス
        """
        self.duplicate_detector = duplicate_detector
        self.learning_engine = learning_engine
        self.memory_manager = memory_manager

        # 統計情報
        self.stats = {
            "assessments_performed": 0,
            "warnings_issued": 0,
            "executions_prevented": 0,
            "safe_executions": 0,
        }

    def assess_risk(
        self,
        task_description: str,
        context: dict[str, Any] | None = None,
        duplicate_check: dict[str, Any] | None = None,
        known_issues: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        タスク実行リスクを評価

        Args:
            task_description: タスク説明
            context: コンテキスト
            duplicate_check: 既に実施済みの重複チェック結果（オプション）
            known_issues: 既に実施済みの既知問題チェック結果（オプション）

        Returns:
            リスク評価結果
        """
        self.stats["assessments_performed"] += 1

        if context is None:
            context = {}

        # リスクスコア（最大100点）
        risk_score = 0
        risk_factors = []
        warnings = []
        recommendations = []

        # 1. 重複タスクチェック（最大30点）
        if self.duplicate_detector:
            duplicate_risk = self._assess_duplicate_risk(task_description, context, duplicate_check)
            risk_score += duplicate_risk["score"]
            if duplicate_risk["warnings"]:
                risk_factors.append("duplicate_task")
                warnings.extend(duplicate_risk["warnings"])
                recommendations.extend(duplicate_risk["recommendations"])

        # 2. 既知の問題チェック（最大40点）
        if self.learning_engine:
            failure_risk = self._assess_failure_risk(task_description, context, known_issues)
            risk_score += failure_risk["score"]
            if failure_risk["warnings"]:
                risk_factors.append("known_issues")
                warnings.extend(failure_risk["warnings"])
                recommendations.extend(failure_risk["recommendations"])

        # 3. 実行履歴チェック（最大20点）
        history_risk = self._assess_history_risk(task_description)
        risk_score += history_risk["score"]
        if history_risk["warnings"]:
            risk_factors.append("execution_history")
            warnings.extend(history_risk["warnings"])
            recommendations.extend(history_risk["recommendations"])

        # 4. コンテキストリスクチェック（最大10点）
        context_risk = self._assess_context_risk(context)
        risk_score += context_risk["score"]
        if context_risk["warnings"]:
            risk_factors.append("context_complexity")
            warnings.extend(context_risk["warnings"])
            recommendations.extend(context_risk["recommendations"])

        # リスクレベル判定
        risk_level = self._score_to_risk_level(risk_score)

        # 推奨アクション
        action = self._determine_action(risk_level, risk_factors)

        # 警告発行
        if warnings:
            self.stats["warnings_issued"] += len(warnings)

        # 実行防止判定
        should_prevent = risk_level == RiskLevel.CRITICAL

        if should_prevent:
            self.stats["executions_prevented"] += 1
            logger.error(
                f"🚨 CRITICAL RISK: Execution not recommended! " f"Risk score: {risk_score}/100"
            )
        elif risk_level == RiskLevel.SAFE:
            self.stats["safe_executions"] += 1
            logger.info(f"✅ Safe to execute (Risk score: {risk_score}/100)")
        else:
            logger.warning(f"⚠️ {risk_level.name} risk detected " f"(Risk score: {risk_score}/100)")

        return {
            "risk_score": risk_score,
            "risk_level": risk_level.name,
            "risk_factors": risk_factors,
            "warnings": warnings,
            "recommendations": recommendations,
            "action": action,
            "should_prevent": should_prevent,
            "timestamp": datetime.now().isoformat(),
        }

    def _assess_duplicate_risk(
        self,
        task_description: str,
        context: dict[str, Any],
        duplicate_check: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        重複タスクリスク評価

        Args:
            task_description: タスク説明
            context: コンテキスト
            duplicate_check: 既に実施済みの重複チェック結果（オプション）

        Returns:
            リスク評価（score, warnings, recommendations）
        """
        score = 0
        warnings = []
        recommendations = []

        # 既に重複チェック済みの場合はそれを使用、そうでなければ新規チェック
        if duplicate_check is None:
            duplicate_check = self.duplicate_detector.check_duplicate(task_description, context)

        if duplicate_check["is_duplicate"]:
            similarity = duplicate_check["similarity"]

            # 類似度に応じてスコアリング
            if similarity >= 0.95:
                score = 30  # 完全一致に近い
                warnings.append(f"⚠️ Almost identical task detected ({similarity:.1%} similarity)")
                recommendations.append(
                    "SKIP: This task appears to be already completed. "
                    "Review previous results before re-executing."
                )
            elif similarity >= 0.85:
                score = 20  # 高い類似度
                warnings.append(f"⚠️ Very similar task detected ({similarity:.1%} similarity)")
                recommendations.append(
                    "REVIEW: Check if this is a retry or a new variation. "
                    "If retry, ensure previous issues are resolved."
                )
        else:
            # 類似タスクがある場合でも軽微なリスク
            similar_tasks = duplicate_check.get("similar_tasks", [])
            if similar_tasks and similar_tasks[0]["similarity"] >= 0.7:
                score = 5
                warnings.append("ℹ️ Similar task found in history")

        return {
            "score": score,
            "warnings": warnings,
            "recommendations": recommendations,
        }

    def _assess_failure_risk(
        self,
        task_description: str,
        context: dict[str, Any],
        known_issues: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        失敗パターンリスク評価

        Args:
            task_description: タスク説明
            context: コンテキスト
            known_issues: 既に実施済みの既知問題チェック結果（オプション）

        Returns:
            リスク評価
        """
        score = 0
        warnings = []
        recommendations = []

        # 既に既知問題チェック済みの場合はそれを使用、そうでなければ新規チェック
        if known_issues is None:
            known_issues = self.learning_engine.check_for_known_issues(task_description, context)

        if known_issues["has_warnings"]:
            for warning in known_issues["warnings"]:
                severity = warning.get("severity", "low")
                occurrence_count = warning.get("occurrence_count", 1)

                # 重要度とリスクスコア
                if severity == "critical":
                    score += 40
                    warnings.append(
                        f"🚨 CRITICAL: {warning['error_type']} "
                        f"(occurred {occurrence_count} times)"
                    )
                elif severity == "high":
                    score += 25
                    warnings.append(
                        f"⚠️ HIGH RISK: {warning['error_type']} "
                        f"(occurred {occurrence_count} times)"
                    )
                elif severity == "medium":
                    score += 15
                    warnings.append(
                        f"⚠️ MEDIUM RISK: {warning['error_type']} "
                        f"(occurred {occurrence_count} times)"
                    )
                else:
                    score += 5
                    warnings.append(f"ℹ️ Known issue: {warning['error_type']}")

            # 推奨アクション
            recommendations.extend(known_issues.get("recommendations", []))

        return {
            "score": min(score, 40),  # 最大40点
            "warnings": warnings,
            "recommendations": recommendations,
        }

    def _assess_history_risk(self, task_description: str) -> dict[str, Any]:
        """
        実行履歴リスク評価

        Args:
            task_description: タスク説明

        Returns:
            リスク評価
        """
        score = 0
        warnings = []
        recommendations = []

        if self.memory_manager:
            # 過去の試行回数を確認
            search_results = self.memory_manager.search_memory(task_description, category="task")

            attempt_count = len(search_results)

            if attempt_count >= 5:
                score = 20
                warnings.append(f"⚠️ This task has been attempted {attempt_count} times")
                recommendations.append(
                    "INVESTIGATE: Multiple attempts detected. "
                    "Consider if a different approach is needed."
                )
            elif attempt_count >= 3:
                score = 10
                warnings.append(f"ℹ️ This task has been attempted {attempt_count} times")
                recommendations.append("REVIEW: Check previous attempt outcomes")
            elif attempt_count >= 2:
                score = 5

        return {
            "score": score,
            "warnings": warnings,
            "recommendations": recommendations,
        }

    def _assess_context_risk(self, context: dict[str, Any]) -> dict[str, Any]:
        """
        コンテキストリスク評価

        Args:
            context: コンテキスト

        Returns:
            リスク評価
        """
        score = 0
        warnings = []
        recommendations = []

        # ファイル数が多い
        file_count = context.get("file_count", 0)
        if file_count > 20:
            score += 10
            warnings.append(f"⚠️ Large scope: {file_count} files affected")
            recommendations.append("CAUTION: Consider breaking down into smaller tasks")
        elif file_count > 10:
            score += 5

        return {
            "score": score,
            "warnings": warnings,
            "recommendations": recommendations,
        }

    def _score_to_risk_level(self, score: int) -> RiskLevel:
        """
        スコアをリスクレベルに変換

        Args:
            score: リスクスコア（0-100）

        Returns:
            RiskLevel
        """
        if score >= self.CRITICAL_THRESHOLD:
            return RiskLevel.CRITICAL
        elif score >= self.HIGH_THRESHOLD:
            return RiskLevel.HIGH
        elif score >= self.MEDIUM_THRESHOLD:
            return RiskLevel.MEDIUM
        elif score >= self.LOW_THRESHOLD:
            return RiskLevel.LOW
        else:
            return RiskLevel.SAFE

    def _determine_action(self, risk_level: RiskLevel, risk_factors: list[str]) -> str:
        """
        推奨アクションを決定

        Args:
            risk_level: リスクレベル
            risk_factors: リスク要因

        Returns:
            推奨アクション
        """
        if risk_level == RiskLevel.CRITICAL:
            return "ABORT: Execution not recommended. Address all critical issues first."

        elif risk_level == RiskLevel.HIGH:
            return (
                "PROCEED_WITH_CAUTION: High risk detected. "
                "Review warnings carefully before executing."
            )

        elif risk_level == RiskLevel.MEDIUM:
            return "REVIEW_WARNINGS: Moderate risk. " "Check warnings and proceed if acceptable."

        elif risk_level == RiskLevel.LOW:
            return "PROCEED_NORMALLY: Minor risks detected. Safe to execute."

        else:
            return "PROCEED: Safe to execute. No significant risks detected."

    def generate_prevention_report(self, assessment: dict[str, Any]) -> str:
        """
        予防レポートを生成

        Args:
            assessment: リスク評価結果

        Returns:
            レポート（テキスト形式）
        """
        report_lines = []

        report_lines.append("=" * 70)
        report_lines.append("🛡️ KAIROS Prevention Report")
        report_lines.append("=" * 70)

        # リスクレベル
        risk_level = assessment["risk_level"]
        risk_score = assessment["risk_score"]

        risk_emoji = {
            "SAFE": "✅",
            "LOW": "ℹ️",
            "MEDIUM": "⚠️",
            "HIGH": "🚨",
            "CRITICAL": "🔴",
        }

        emoji = risk_emoji.get(risk_level, "❓")

        report_lines.append(f"\n{emoji} Risk Level: {risk_level}")
        report_lines.append(f"   Risk Score: {risk_score}/100")

        # リスク要因
        if assessment["risk_factors"]:
            report_lines.append("\n📋 Risk Factors:")
            for factor in assessment["risk_factors"]:
                report_lines.append(f"   - {factor}")

        # 警告
        if assessment["warnings"]:
            report_lines.append(f"\n⚠️ Warnings ({len(assessment['warnings'])}):")
            for warning in assessment["warnings"]:
                report_lines.append(f"   {warning}")

        # 推奨アクション
        if assessment["recommendations"]:
            report_lines.append("\n💡 Recommendations:")
            for rec in assessment["recommendations"]:
                report_lines.append(f"   • {rec}")

        # 推奨アクション
        report_lines.append(f"\n🎯 Action: {assessment['action']}")

        # 実行可否
        if assessment["should_prevent"]:
            report_lines.append("\n🚫 EXECUTION NOT RECOMMENDED - Address issues first")
        else:
            report_lines.append("\n✅ Safe to proceed with caution")

        report_lines.append("\n" + "=" * 70)

        return "\n".join(report_lines)

    def get_stats(self) -> dict[str, Any]:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        total_assessments = self.stats["assessments_performed"]

        return {
            **self.stats,
            "prevention_rate": (
                self.stats["executions_prevented"] / total_assessments
                if total_assessments > 0
                else 0
            ),
            "safe_rate": (
                self.stats["safe_executions"] / total_assessments if total_assessments > 0 else 0
            ),
        }
