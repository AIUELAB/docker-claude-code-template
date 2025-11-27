#!/usr/bin/env python3
"""
技術評価システム - スコアリングエンジン
"""

from typing import Any


class TechScorer:
    """技術評価スコア算出"""

    def __init__(self):
        # スコア重み
        self.weights = {
            "popularity": 0.3,
            "quality": 0.3,
            "security": 0.2,
            "compatibility": 0.2,
        }

    def calculate_total_score(self, tech: dict[str, Any]) -> float:
        """総合スコアを算出"""
        scores = tech.get("scores", {})

        total = (
            scores.get("popularity", 0) * self.weights["popularity"]
            + scores.get("quality", 0) * self.weights["quality"]
            + scores.get("security", 0) * self.weights["security"]
            + scores.get("compatibility", 0) * self.weights["compatibility"]
        )

        return round(total, 2)

    def evaluate_popularity(self, github_stars: int, downloads: int = 0) -> float:
        """人気度スコアを評価"""
        # GitHubスター数ベース
        if github_stars >= 10000:
            return 90.0
        elif github_stars >= 5000:
            return 80.0
        elif github_stars >= 1000:
            return 70.0
        elif github_stars >= 500:
            return 60.0
        else:
            return 50.0

    def evaluate_quality(self, has_tests: bool, has_docs: bool, has_ci: bool) -> float:
        """品質スコアを評価"""
        score = 50.0

        if has_tests:
            score += 20.0
        if has_docs:
            score += 20.0
        if has_ci:
            score += 10.0

        return min(score, 100.0)

    def evaluate_security(self, vulnerability_count: int) -> float:
        """セキュリティスコアを評価"""
        if vulnerability_count == 0:
            return 95.0
        elif vulnerability_count <= 2:
            return 80.0
        elif vulnerability_count <= 5:
            return 65.0
        else:
            return 40.0

    def evaluate_compatibility(self, python_version: str) -> float:
        """互換性スコアを評価"""
        # Python 3.11+対応なら高スコア
        if "3.11" in python_version or "3.12" in python_version:
            return 95.0
        elif "3.9" in python_version or "3.10" in python_version:
            return 85.0
        else:
            return 70.0
