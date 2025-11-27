#!/usr/bin/env python3
"""
KAIROS Agent Orchestrator
サブエージェントの自動起動とオーケストレーション
"""

import logging
from datetime import datetime
from typing import Any

from .complexity_analyzer import ComplexityLevel
from .core_engine import KairosEngine

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    サブエージェント自動起動オーケストレーター

    LangChainのContext Engineering原則に基づき、
    適切なタイミングで適切なエージェントを起動する
    """

    # エージェントタイプの定義
    AGENT_TYPES = {
        "general-purpose": {
            "description": "汎用エージェント - 複雑なマルチステップタスク",
            "min_complexity": ComplexityLevel.MODERATE,
        },
        "root-cause-analyst": {
            "description": "根本原因分析エージェント - クリティカルな問題解決",
            "min_complexity": ComplexityLevel.CRITICAL,
        },
        "refactoring-expert": {
            "description": "リファクタリング専門家 - コード品質向上",
            "keywords": ["refactor", "リファクタリング", "improve", "改善"],
        },
        "security-engineer": {
            "description": "セキュリティエンジニア - 脆弱性検出と修正",
            "keywords": ["security", "セキュリティ", "vulnerability", "脆弱性"],
        },
        "performance-engineer": {
            "description": "パフォーマンスエンジニア - 最適化とボトルネック解消",
            "keywords": ["performance", "パフォーマンス", "optimize", "最適化"],
        },
    }

    def __init__(self, kairos_engine: KairosEngine) -> None:
        """
        初期化

        Args:
            kairos_engine: KAIROSエンジンインスタンス
        """
        self.kairos = kairos_engine
        self.delegation_history: list[dict[str, Any]] = []

    def should_delegate(self, task_description: str, context: dict[str, Any]) -> bool:
        """
        タスクをサブエージェントに委譲すべきか判定

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            委譲すべきならTrue
        """
        # KAIROSコアエンジンで分析
        analysis = self.kairos.analyze_task(task_description, context)

        return self.kairos.should_auto_delegate(analysis)

    def select_agent(self, task_description: str, analysis: dict[str, Any]) -> str:
        """
        最適なエージェントタイプを選択

        Args:
            task_description: タスク説明
            analysis: 分析結果

        Returns:
            エージェントタイプ
        """
        # 推奨されたエージェントタイプ
        recommended = analysis.get("recommendations", {}).get("agent_type")

        if recommended:
            logger.info(f"🎯 Recommended agent: {recommended}")
            return recommended

        # フォールバック: キーワードベースで選択
        text_lower = task_description.lower()

        for agent_type, config in self.AGENT_TYPES.items():
            keywords = config.get("keywords", [])
            if any(kw in text_lower for kw in keywords):
                logger.info(f"🔍 Keyword-matched agent: {agent_type}")
                return agent_type

        # デフォルト: 汎用エージェント
        logger.info("📌 Using default general-purpose agent")
        return "general-purpose"

    def prepare_delegation_prompt(
        self, task_description: str, analysis: dict[str, Any], agent_type: str
    ) -> str:
        """
        サブエージェント用のプロンプトを準備

        Args:
            task_description: タスク説明
            analysis: 分析結果
            agent_type: エージェントタイプ

        Returns:
            最適化されたプロンプト
        """
        # KAIROSエンジンから基本プロンプトを取得
        base_prompt = self.kairos.get_agent_prompt(task_description, analysis)

        # エージェント固有の指示を追加
        agent_config = self.AGENT_TYPES.get(agent_type, {})
        agent_description = agent_config.get("description", "")

        enhanced_prompt = f"""[KAIROS Auto-Delegation]
Agent Type: {agent_type} ({agent_description})
Complexity Level: {analysis.get('complexity_level')}

{base_prompt}

Instructions:
- This task has been automatically delegated based on complexity analysis
- Follow the pre-checks if specified
- Report back with detailed results and any issues encountered
- Use parallel execution where recommended
"""

        return enhanced_prompt

    def delegate_task(
        self, task_description: str, context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        タスクをサブエージェントに委譲

        注意: この関数は実際のTask toolを呼び出しません。
        代わりに、Claude Codeがこの情報を使ってTask toolを呼び出すための
        情報を返します。

        Args:
            task_description: タスク説明
            context: コンテキスト（オプション）

        Returns:
            委譲情報（agent_type, prompt, analysis）
        """
        if context is None:
            context = {}

        # タスクを分析
        analysis = self.kairos.analyze_task(task_description, context)

        # 委譲不要な場合
        if not self.kairos.should_auto_delegate(analysis):
            logger.info(
                f"⚡ Task is simple enough - no delegation needed "
                f"({analysis['complexity_level']})"
            )
            return {
                "should_delegate": False,
                "reason": "Task complexity below delegation threshold",
                "analysis": analysis,
            }

        # エージェント選択
        agent_type = self.select_agent(task_description, analysis)

        # プロンプト準備
        delegation_prompt = self.prepare_delegation_prompt(task_description, analysis, agent_type)

        # 委譲情報を記録
        delegation_info = {
            "should_delegate": True,
            "agent_type": agent_type,
            "prompt": delegation_prompt,
            "analysis": analysis,
            "timestamp": datetime.now().isoformat(),
        }

        self.delegation_history.append(delegation_info)

        # メトリクス記録
        self.kairos.metrics_collector.record_delegation(task_description, agent_type, success=True)

        logger.info(
            f"🚀 Prepared delegation to {agent_type} "
            f"(Complexity: {analysis['complexity_level']})"
        )

        return delegation_info

    def get_delegation_stats(self) -> dict[str, Any]:
        """
        委譲統計を取得

        Returns:
            統計情報
        """
        if not self.delegation_history:
            return {"total_delegations": 0}

        agent_counts = {}
        for delegation in self.delegation_history:
            agent_type = delegation.get("agent_type", "unknown")
            agent_counts[agent_type] = agent_counts.get(agent_type, 0) + 1

        return {
            "total_delegations": len(self.delegation_history),
            "by_agent_type": agent_counts,
            "recent_delegations": self.delegation_history[-5:],
        }


def create_orchestrator(project_root: str = ".") -> AgentOrchestrator:
    """
    AgentOrchestratorインスタンスを作成

    Args:
        project_root: プロジェクトルート

    Returns:
        AgentOrchestrator
    """
    from .core_engine import get_kairos_engine

    kairos = get_kairos_engine(project_root)
    return AgentOrchestrator(kairos)
