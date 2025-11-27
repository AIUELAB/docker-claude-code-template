#!/usr/bin/env python3
"""
KAIROS Core Engine
KAIROSシステムの中核エンジン
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from .complexity_analyzer import ComplexityAnalyzer, ComplexityLevel
from .context_manager import ContextManager
from .metrics_collector import MetricsCollector

logger = logging.getLogger(__name__)


class KairosEngine:
    """KAIROSコアエンジン"""

    def __init__(
        self,
        project_root: str = ".",
        enable_phase3: bool = True,
        enable_phase4: bool = True,
        enable_integrations: bool = True,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            enable_phase3: Phase 3機能を有効化（デフォルト: True）
            enable_phase4: Phase 4機能を有効化（デフォルト: True）
            enable_integrations: 既存システム統合を有効化（デフォルト: True）
        """
        self.project_root = Path(project_root)
        self.kairos_dir = self.project_root / ".kairos"
        self.kairos_dir.mkdir(exist_ok=True)

        # 統合フラグ
        self.enable_integrations = enable_integrations

        # Phase 1-2コンポーネント
        self.complexity_analyzer = ComplexityAnalyzer()
        self.context_manager = ContextManager(str(self.kairos_dir))
        self.metrics_collector = MetricsCollector(str(self.kairos_dir))

        # Phase 3コンポーネント（オプション）
        self.enable_phase3 = enable_phase3
        if enable_phase3:
            from .duplicate_detector import DuplicateDetector
            from .learning_engine import LearningEngine
            from .memory_manager import MemoryManager

            self.duplicate_detector = DuplicateDetector(str(self.kairos_dir))
            self.memory_manager = MemoryManager(str(self.kairos_dir), str(self.project_root))
            self.learning_engine = LearningEngine(str(self.kairos_dir), str(self.project_root))

            logger.info("✅ Phase 3 features enabled (Memory & Learning)")

        # Phase 4コンポーネント（オプション）
        self.enable_phase4 = enable_phase4 and enable_phase3  # Phase 4はPhase 3に依存
        if self.enable_phase4:
            from .prevention_engine import PreventionEngine

            self.prevention_engine = PreventionEngine(
                duplicate_detector=self.duplicate_detector if enable_phase3 else None,
                learning_engine=self.learning_engine if enable_phase3 else None,
                memory_manager=self.memory_manager if enable_phase3 else None,
            )

            logger.info("✅ Phase 4 features enabled (Proactive Prevention)")

        # Phase 5: 既存システム統合（オプション）
        self.integration_manager = None
        if self.enable_integrations:
            try:
                from .system_integrations import create_integration_manager

                self.integration_manager = create_integration_manager(str(self.project_root))

                if self.integration_manager.is_any_integration_enabled():
                    logger.info("✅ Phase 5 features enabled (System Integrations)")
                else:
                    logger.warning("⚠️ No system integrations available")
                    self.enable_integrations = False
            except Exception as e:
                logger.warning(f"⚠️ System integrations unavailable: {e}")
                self.enable_integrations = False

        # セッション情報
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_start = datetime.now()

        # Background tasks tracking (RUF006 fix)
        self._integration_tasks: set = set()

        logger.info(f"🚀 KAIROS Engine initialized (Session: {self.session_id})")

    def analyze_task(
        self, task_description: str, context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        タスクを分析して最適な実行戦略を決定

        Args:
            task_description: タスクの説明
            context: コンテキスト情報

        Returns:
            分析結果と推奨アクション
        """
        logger.info(f"📊 Analyzing task: {task_description[:100]}...")

        # デフォルトコンテキストの設定
        if context is None:
            context = {}

        # Phase 3: 重複チェック
        duplicate_check = None
        if self.enable_phase3:
            duplicate_check = self.duplicate_detector.check_duplicate(task_description, context)

            if duplicate_check["is_duplicate"]:
                logger.warning(
                    f"⚠️ Duplicate task detected! "
                    f"Similarity: {duplicate_check['similarity']:.1%}"
                )

        # Phase 3: 既知の問題チェック
        known_issues = None
        if self.enable_phase3:
            known_issues = self.learning_engine.check_for_known_issues(task_description, context)

            if known_issues["has_warnings"]:
                logger.warning(f"⚠️ {len(known_issues['warnings'])} known issues detected")

        # 複雑度分析
        complexity = self.complexity_analyzer.analyze(task_description, context)

        # コンテキスト最適化
        optimized_context = self.context_manager.optimize(task_description, context)

        # 分析結果
        analysis = {
            "task_description": task_description,
            "complexity_level": complexity.name,
            "complexity_score": complexity.value,
            "optimized_context": optimized_context,
            "recommendations": self._generate_recommendations(complexity, optimized_context),
            "should_delegate": complexity.value >= ComplexityLevel.MODERATE.value,
            "timestamp": datetime.now().isoformat(),
        }

        # Phase 3: 追加情報
        if self.enable_phase3:
            analysis["duplicate_check"] = duplicate_check
            analysis["known_issues"] = known_issues

            # メモリに記録
            self.memory_manager.write_memory(
                f"task_{self.session_id}",
                {
                    "description": task_description,
                    "complexity": complexity.name,
                    "analysis": analysis,
                },
                category="task",
            )

        # Phase 4: リスク評価
        risk_assessment = None
        if self.enable_phase4:
            risk_assessment = self.prevention_engine.assess_risk(
                task_description, context, duplicate_check, known_issues
            )

            analysis["risk_assessment"] = risk_assessment

            # 重大なリスクの場合は警告
            if risk_assessment["should_prevent"]:
                logger.error(
                    f"🚨 CRITICAL RISK: Execution not recommended! "
                    f"Risk: {risk_assessment['risk_level']}"
                )
            elif risk_assessment["risk_level"] in ["HIGH", "MEDIUM"]:
                logger.warning(
                    f"⚠️ {risk_assessment['risk_level']} risk detected - "
                    f"review warnings before execution"
                )

        # メトリクス記録
        self.metrics_collector.record_task_analysis(analysis)

        # Phase 3: 重複メトリクス記録
        if self.enable_phase3 and duplicate_check and duplicate_check["is_duplicate"]:
            self.metrics_collector.record_duplicate_detection(
                task_description, duplicate_check["similarity"]
            )

        logger.info(
            f"✅ Analysis complete: {complexity.name} " f"(Delegate: {analysis['should_delegate']})"
        )

        return analysis

    def _generate_recommendations(
        self, complexity: ComplexityLevel, context: dict[str, Any]
    ) -> dict[str, Any]:
        """
        推奨アクションを生成

        Args:
            complexity: 複雑度レベル
            context: コンテキスト

        Returns:
            推奨アクション
        """
        recommendations = {
            "agent_type": None,
            "parallelization": False,
            "memory_optimization": False,
            "pre_checks": [],
        }

        # 複雑度に応じた推奨
        if complexity == ComplexityLevel.CRITICAL:
            recommendations["agent_type"] = "root-cause-analyst"
            recommendations["parallelization"] = True
            recommendations["memory_optimization"] = True
            recommendations["pre_checks"] = [
                "Review RCA-Kaizen history",
                "Check for recurring patterns",
                "Verify all dependencies",
            ]

        elif complexity == ComplexityLevel.COMPLEX:
            recommendations["agent_type"] = "general-purpose"
            recommendations["parallelization"] = True
            recommendations["memory_optimization"] = True
            recommendations["pre_checks"] = [
                "Check similar tasks in history",
                "Review related documentation",
            ]

        elif complexity == ComplexityLevel.MODERATE:
            # コンテキストに応じて判断
            if context.get("file_count", 0) > 3:
                recommendations["agent_type"] = "general-purpose"
                recommendations["parallelization"] = True

        # ファイル数が多い場合は並列化を推奨
        if context.get("file_count", 0) >= 3:
            recommendations["parallelization"] = True

        return recommendations

    def should_auto_delegate(self, analysis: dict[str, Any]) -> bool:
        """
        自動的にサブエージェントに委譲すべきか判定

        Args:
            analysis: タスク分析結果

        Returns:
            委譲すべきならTrue
        """
        return analysis.get("should_delegate", False)

    def get_agent_prompt(self, task_description: str, analysis: dict[str, Any]) -> str:
        """
        エージェント用のプロンプトを生成

        Args:
            task_description: タスク説明
            analysis: 分析結果

        Returns:
            エージェント用プロンプト
        """
        recommendations = analysis.get("recommendations", {})
        recommendations.get("agent_type", "general-purpose")

        # プロンプト構築
        prompt_parts = [f"Task: {task_description}"]

        # コンテキスト情報
        if analysis.get("optimized_context"):
            prompt_parts.append(f"\nContext: {json.dumps(analysis['optimized_context'], indent=2)}")

        # 推奨事項
        if recommendations.get("pre_checks"):
            prompt_parts.append("\nPre-checks:")
            for check in recommendations["pre_checks"]:
                prompt_parts.append(f"  - {check}")

        # パフォーマンスヒント
        if recommendations.get("parallelization"):
            prompt_parts.append("\nPerformance Hint: Consider parallel execution where possible")

        if recommendations.get("memory_optimization"):
            prompt_parts.append("\nMemory Hint: Use Serena MCP for context persistence")

        return "\n".join(prompt_parts)

    def record_failure(
        self,
        task_description: str,
        error_type: str,
        error_details: str,
        context: dict[str, Any] | None = None,
    ) -> None:
        """
        タスク失敗を記録（Phase 3機能 + Phase 5統合）

        Args:
            task_description: タスク説明
            error_type: エラータイプ
            error_details: エラー詳細
            context: コンテキスト
        """
        if not self.enable_phase3:
            logger.warning("⚠️ Phase 3 features disabled - failure not recorded")
            return

        if context is None:
            context = {}

        # 学習エンジンに記録
        self.learning_engine.learn_from_failure(
            task_description, error_type, error_details, context
        )

        # 重複検出器のタスク結果を更新
        self.duplicate_detector.mark_task_outcome(task_description, "failure", error_details)

        # Phase 5: 統合システムに記録（非同期）
        if self.enable_integrations and self.integration_manager:
            try:
                import asyncio

                # 失敗パターンを統合システムに記録
                task = asyncio.create_task(
                    self.integration_manager.record_failure_pattern(
                        task_description, error_type, error_details, context
                    )
                )
                self._integration_tasks.add(task)
                task.add_done_callback(self._integration_tasks.discard)
                logger.debug("📤 Failure pattern queued for integration systems")
            except Exception as e:
                logger.warning(f"Failed to queue failure for integrations: {e}")

        logger.info(f"📚 Failure recorded: {error_type}")

    def record_success(self, task_description: str, details: str | None = None) -> None:
        """
        タスク成功を記録（Phase 3機能）

        Args:
            task_description: タスク説明
            details: 詳細情報
        """
        if not self.enable_phase3:
            return

        self.duplicate_detector.mark_task_outcome(task_description, "success", details)

        logger.info(f"✅ Success recorded: {task_description[:50]}...")

    def get_session_summary(self) -> dict[str, Any]:
        """
        セッションサマリーを取得

        Returns:
            セッション統計情報
        """
        session_duration = (datetime.now() - self.session_start).total_seconds()

        summary = {
            "session_id": self.session_id,
            "duration_seconds": session_duration,
            "metrics": self.metrics_collector.get_summary(),
            "context_stats": self.context_manager.get_stats(),
        }

        # Phase 3統計を追加
        if self.enable_phase3:
            summary["duplicate_detector_stats"] = self.duplicate_detector.get_stats()
            summary["memory_manager_stats"] = self.memory_manager.get_stats()
            summary["learning_engine_stats"] = self.learning_engine.get_stats()
            summary["failure_statistics"] = self.learning_engine.get_failure_statistics()

        # Phase 4統計を追加
        if self.enable_phase4:
            summary["prevention_engine_stats"] = self.prevention_engine.get_stats()

        # Phase 5統計を追加
        if self.enable_integrations and self.integration_manager:
            summary["integration_stats"] = self.integration_manager.get_integration_stats()

        return summary

    def cleanup(self) -> None:
        """クリーンアップ処理"""
        logger.info(f"🧹 Cleaning up KAIROS Engine (Session: {self.session_id})")

        # セッションサマリーを保存
        summary = self.get_session_summary()
        summary_file = self.kairos_dir / f"session_{self.session_id}.json"
        with summary_file.open("w") as f:
            json.dump(summary, f, indent=2)

        logger.info(f"💾 Session summary saved: {summary_file}")


# グローバルインスタンス
_kairos_engine: KairosEngine | None = None


def get_kairos_engine(project_root: str = ".") -> KairosEngine:
    """
    グローバルKAIROSエンジンインスタンスを取得

    Args:
        project_root: プロジェクトルート

    Returns:
        KairosEngine
    """
    global _kairos_engine
    if _kairos_engine is None:
        _kairos_engine = KairosEngine(project_root)
    return _kairos_engine
