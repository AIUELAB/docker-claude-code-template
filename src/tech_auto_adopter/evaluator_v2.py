#!/usr/bin/env python3
"""
PersonalDevEvaluator - 個人開発者向け6軸スコアリングシステム

従来の4軸評価（人気度/品質/セキュリティ/適合性）を、
個人開発者のニーズに特化した6軸評価に拡張:
1. 実用性 (practicality)
2. 再現性 (reproducibility)
3. 鮮度 (freshness)
4. 学習コスト (learning_cost)
5. 信頼性 (trust)
6. コミュニティ活性度 (community)
"""

import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from anthropic import AsyncAnthropic

from .models import TechArticle

logger = logging.getLogger(__name__)


@dataclass
class ScoringWeights:
    """カテゴリ別のスコアウェイト設定"""

    practicality: float = 0.25
    reproducibility: float = 0.15
    freshness: float = 0.15
    learning_cost: float = 0.15
    trust: float = 0.15
    community: float = 0.15

    def __post_init__(self):
        """ウェイトの合計が1.0であることを検証"""
        total = sum([
            self.practicality,
            self.reproducibility,
            self.freshness,
            self.learning_cost,
            self.trust,
            self.community,
        ])
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total}")


# カテゴリ別ウェイト設定
CATEGORY_WEIGHTS = {
    "claude_ai": ScoringWeights(
        practicality=0.30,  # Claude活用の実用性
        reproducibility=0.20,  # 再現しやすさ
        freshness=0.20,  # 最新情報重視
        learning_cost=0.10,
        trust=0.15,
        community=0.05,
    ),
    "swift": ScoringWeights(
        practicality=0.25,
        reproducibility=0.20,
        freshness=0.15,
        learning_cost=0.15,  # Swift学習曲線
        trust=0.10,
        community=0.15,  # Swiftコミュニティ重視
    ),
    "python": ScoringWeights(
        practicality=0.20,
        reproducibility=0.25,  # Python再現性高い
        freshness=0.10,
        learning_cost=0.10,
        trust=0.15,
        community=0.20,  # Pythonエコシステム重視
    ),
    "dev_tool": ScoringWeights(
        practicality=0.30,  # ツールの実用性最優先
        reproducibility=0.20,
        freshness=0.15,
        learning_cost=0.15,
        trust=0.10,
        community=0.10,
    ),
}


class PersonalDevEvaluator:
    """個人開発者向けの技術評価システム"""

    def __init__(self, category: str = "dev_tool"):
        """
        初期化

        Args:
            category: 技術カテゴリ（claude_ai, swift, python, dev_tool）
        """
        self.category = category
        self.weights = CATEGORY_WEIGHTS.get(category, ScoringWeights())

        # Anthropic API クライアント
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        self.client = AsyncAnthropic(api_key=api_key)

    async def _get_ai_evaluation(self, article: TechArticle) -> dict[str, Any]:
        """
        Claude APIを使用してAI評価を取得

        Args:
            article: 評価対象の記事

        Returns:
            AI評価結果
        """
        # プロンプト構築
        prompt = f"""
以下の技術情報について、個人開発者の視点で6軸評価を行ってください。

【評価対象】
タイトル: {article.title}
URL: {article.url}
説明: {article.description}
カテゴリ: {self.category}
GitHubスター: {article.github_stars}
公開日: {article.published_at}

【評価軸】
1. 実用性 (practicality): 実際の開発に役立つか（0-100点）
2. 再現性 (reproducibility): 手順が明確で再現しやすいか（0-100点）
3. 鮮度 (freshness): 最新の技術・情報か（0-100点）
4. 学習コスト (learning_cost): 習得の容易さ（0-100点、高いほど容易）
5. 信頼性 (trust): 情報源の信頼性（0-100点）
6. コミュニティ活性度 (community): コミュニティの活発さ（0-100点）

【出力形式】
JSON形式で以下を返してください:
{{
  "practicality": 85,
  "reproducibility": 75,
  "freshness": 90,
  "learning_cost": 70,
  "trust": 80,
  "community": 65,
  "reasoning": "評価の根拠を200文字以内で説明",
  "recommendation": "個人開発者へのおすすめ度（高い/中程度/低い）"
}}
"""

        try:
            response = await self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            # レスポンスからJSON部分を抽出
            content = response.content[0].text

            # JSONブロックの抽出
            import json
            import re

            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                evaluation = json.loads(json_match.group())
                return evaluation
            else:
                logger.warning(f"Failed to parse AI evaluation for {article.title}")
                return {
                    "practicality": 50,
                    "reproducibility": 50,
                    "freshness": 50,
                    "learning_cost": 50,
                    "trust": 50,
                    "community": 50,
                    "reasoning": "AI評価の解析に失敗しました",
                    "recommendation": "中程度"
                }

        except Exception as e:
            logger.error(f"AI evaluation failed: {e}")
            return {
                "practicality": 50,
                "reproducibility": 50,
                "freshness": 50,
                "learning_cost": 50,
                "trust": 50,
                "community": 50,
                "reasoning": f"エラー: {str(e)}",
                "recommendation": "中程度"
            }

    def _calculate_freshness_score(self, article: TechArticle) -> float:
        """
        鮮度スコアを計算（公開日ベース）

        Args:
            article: 記事

        Returns:
            鮮度スコア（0-100）
        """
        if not article.published_at:
            return 50.0  # 日付不明の場合は中間値

        now = datetime.now(timezone.utc)
        age = now - article.published_at

        # 30日以内: 100点
        # 90日以内: 80点
        # 180日以内: 60点
        # 365日以内: 40点
        # それ以上: 20点
        if age <= timedelta(days=30):
            return 100.0
        elif age <= timedelta(days=90):
            return 80.0
        elif age <= timedelta(days=180):
            return 60.0
        elif age <= timedelta(days=365):
            return 40.0
        else:
            return 20.0

    def _calculate_community_score(self, article: TechArticle) -> float:
        """
        コミュニティ活性度スコアを計算（GitHubスターベース）

        Args:
            article: 記事

        Returns:
            コミュニティスコア（0-100）
        """
        stars = article.github_stars

        # スター数に応じたスコアリング
        # 1000+ stars: 100点
        # 500+ stars: 85点
        # 100+ stars: 70点
        # 50+ stars: 55点
        # 10+ stars: 40点
        # それ以下: 20点
        if stars >= 1000:
            return 100.0
        elif stars >= 500:
            return 85.0
        elif stars >= 100:
            return 70.0
        elif stars >= 50:
            return 55.0
        elif stars >= 10:
            return 40.0
        else:
            return 20.0

    async def evaluate(self, article: TechArticle) -> dict[str, Any]:
        """
        記事を6軸で評価

        Args:
            article: 評価対象の記事

        Returns:
            評価結果
        """
        logger.info(f"Evaluating (v2): {article.title}")

        # AI評価を取得
        ai_eval = await self._get_ai_evaluation(article)

        # 個別スコア
        scores = {
            "practicality": float(ai_eval.get("practicality", 50)),
            "reproducibility": float(ai_eval.get("reproducibility", 50)),
            "freshness": self._calculate_freshness_score(article),
            "learning_cost": float(ai_eval.get("learning_cost", 50)),
            "trust": float(ai_eval.get("trust", 50)),
            "community": self._calculate_community_score(article),
        }

        # 総合スコア計算（カテゴリ別ウェイト適用）
        total_score = (
            scores["practicality"] * self.weights.practicality
            + scores["reproducibility"] * self.weights.reproducibility
            + scores["freshness"] * self.weights.freshness
            + scores["learning_cost"] * self.weights.learning_cost
            + scores["trust"] * self.weights.trust
            + scores["community"] * self.weights.community
        )

        return {
            "scores": scores,
            "total_score": total_score,
            "weights": {
                "practicality": self.weights.practicality,
                "reproducibility": self.weights.reproducibility,
                "freshness": self.weights.freshness,
                "learning_cost": self.weights.learning_cost,
                "trust": self.weights.trust,
                "community": self.weights.community,
            },
            "ai_evaluation": {
                "reasoning": ai_eval.get("reasoning", ""),
                "recommendation": ai_eval.get("recommendation", "中程度"),
            },
            "category": self.category,
        }
