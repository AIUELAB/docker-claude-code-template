#!/usr/bin/env python3
"""
KAIROS Complexity Analyzer
タスクの複雑度を自動判定するシステム
"""

import logging
from enum import IntEnum
from typing import Any

logger = logging.getLogger(__name__)


class ComplexityLevel(IntEnum):
    """複雑度レベル（低→高）"""

    TRIVIAL = 10  # 即座に実行可能
    SIMPLE = 20  # 単純なタスク
    MODERATE = 40  # 中程度の複雑さ
    COMPLEX = 70  # 複雑なタスク（サブエージェント推奨）
    CRITICAL = 100  # 非常に複雑（サブエージェント必須）


class ComplexityAnalyzer:
    """タスク複雑度の自動判定システム"""

    # キーワードベースの複雑度スコアリング
    KEYWORD_WEIGHTS = {
        # 高複雑度キーワード（各5点）
        "refactor": 5,
        "リファクタリング": 5,
        "architecture": 5,
        "アーキテクチャ": 5,
        "migration": 5,
        "マイグレーション": 5,
        "integration": 5,
        "統合": 5,
        "complex": 5,
        "複雑": 5,
        # 中複雑度キーワード（各3点）
        "implement": 3,
        "実装": 3,
        "create": 3,
        "作成": 3,
        "build": 3,
        "構築": 3,
        "design": 3,
        "設計": 3,
        "optimize": 3,
        "最適化": 3,
        # 低複雑度キーワード（各1点）
        "fix": 1,
        "修正": 1,
        "update": 1,
        "更新": 1,
        "add": 1,
        "追加": 1,
        "remove": 1,
        "削除": 1,
    }

    # 複雑度を上げる依存関係キーワード
    DEPENDENCY_KEYWORDS = [
        "dependency",
        "依存",
        "integration",
        "統合",
        "api",
        "database",
        "データベース",
        "authentication",
        "認証",
        "security",
        "セキュリティ",
    ]

    def __init__(self) -> None:
        """初期化"""
        self.analysis_history: list[dict[str, Any]] = []

    def analyze(self, task_description: str, context: dict[str, Any]) -> ComplexityLevel:
        """
        タスクの複雑度を分析

        Args:
            task_description: タスクの説明
            context: コンテキスト情報

        Returns:
            ComplexityLevel
        """
        # スコアリング（最大100点）
        score = 0

        # 1. ファイル数スコア（最大20点）
        file_count = context.get("file_count", 0)
        if file_count == 0:
            score += 0
        elif file_count == 1:
            score += 5
        elif file_count <= 3:
            score += 10
        elif file_count <= 10:
            score += 15
        else:
            score += 20

        # 2. ディレクトリ数スコア（最大15点）
        directory_count = context.get("directory_count", 0)
        if directory_count > 5:
            score += 15
        elif directory_count > 2:
            score += 10
        elif directory_count > 0:
            score += 5

        # 3. 依存関係スコア（最大20点）
        dependency_score = self._analyze_dependencies(task_description, context)
        score += dependency_score

        # 4. キーワードスコア（最大25点）
        keyword_score = self._analyze_keywords(task_description)
        score += min(keyword_score, 25)

        # 5. 失敗履歴スコア（最大20点）
        failure_history_score = self._analyze_failure_history(task_description)
        score += failure_history_score

        # 複雑度レベルを判定
        level = self._score_to_level(score)

        # 分析履歴に記録
        self.analysis_history.append(
            {
                "task": task_description[:100],
                "score": score,
                "level": level.name,
                "breakdown": {
                    "files": min(file_count, 20),
                    "directories": min(directory_count * 5, 15),
                    "dependencies": dependency_score,
                    "keywords": min(keyword_score, 25),
                    "failure_history": failure_history_score,
                },
            }
        )

        logger.info(
            f"🎯 Complexity Analysis: {level.name} (score: {score}/100) - {task_description[:50]}..."
        )

        return level

    def _analyze_dependencies(self, task_description: str, context: dict[str, Any]) -> int:
        """
        依存関係の複雑度を分析

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            依存関係スコア（0-20）
        """
        score = 0

        # コンテキストから依存関係情報を取得
        dependencies = context.get("dependencies", [])
        score += min(len(dependencies) * 2, 10)

        # 説明文から依存関係キーワードを検出
        text_lower = task_description.lower()
        for keyword in self.DEPENDENCY_KEYWORDS:
            if keyword in text_lower:
                score += 2
                if score >= 20:
                    break

        return min(score, 20)

    def _analyze_keywords(self, task_description: str) -> int:
        """
        キーワードベースの複雑度分析

        Args:
            task_description: タスク説明

        Returns:
            キーワードスコア
        """
        score = 0
        text_lower = task_description.lower()

        for keyword, weight in self.KEYWORD_WEIGHTS.items():
            if keyword in text_lower:
                score += weight

        return score

    def _analyze_failure_history(self, task_description: str) -> int:
        """
        過去の失敗履歴から複雑度を推定

        Args:
            task_description: タスク説明

        Returns:
            失敗履歴スコア（0-20）
        """
        # TODO: RCA-Kaizen統合時に実装
        # 現在は類似タスクの失敗回数を検出する簡易実装

        # 「再試行」「リトライ」「再度」などのキーワード検出
        retry_keywords = ["retry", "再試行", "リトライ", "再度", "もう一度", "again"]
        text_lower = task_description.lower()

        for keyword in retry_keywords:
            if keyword in text_lower:
                logger.warning(f"⚠️ Retry detected in task description: {keyword}")
                return 20  # 再試行が必要 = 過去に失敗した可能性が高い

        return 0

    def _score_to_level(self, score: int) -> ComplexityLevel:
        """
        スコアを複雑度レベルに変換

        Args:
            score: 複雑度スコア（0-100）

        Returns:
            ComplexityLevel
        """
        if score >= 80:
            return ComplexityLevel.CRITICAL
        elif score >= 60:
            return ComplexityLevel.COMPLEX
        elif score >= 35:
            return ComplexityLevel.MODERATE
        elif score >= 15:
            return ComplexityLevel.SIMPLE
        else:
            return ComplexityLevel.TRIVIAL

    def get_stats(self) -> dict[str, Any]:
        """
        分析統計を取得

        Returns:
            統計情報
        """
        if not self.analysis_history:
            return {"total_analyses": 0}

        level_counts = {}
        for analysis in self.analysis_history:
            level = analysis["level"]
            level_counts[level] = level_counts.get(level, 0) + 1

        return {
            "total_analyses": len(self.analysis_history),
            "level_distribution": level_counts,
            "average_score": sum(a["score"] for a in self.analysis_history)
            / len(self.analysis_history),
        }
