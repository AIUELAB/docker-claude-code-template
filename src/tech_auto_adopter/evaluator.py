#!/usr/bin/env python3
"""
Tech Evaluator - 技術評価エンジン
"""

import logging
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

from .models import TechArticle, TechCategory, TechEvaluation
from .notifications import NotificationManager

# .envファイルを読み込み
load_dotenv()

logger = logging.getLogger(__name__)


class TechEvaluator:
    """技術評価エンジン"""

    def __init__(
        self,
        project_root: str = ".",
        consultation_api_url: str | None = None,
        enable_notifications: bool = True
    ):
        """
        初期化

        Args:
            project_root: プロジェクトルート
            consultation_api_url: consultation API URL (デフォルト: http://localhost:8001)
            enable_notifications: 通知機能を有効化（デフォルト: True）
        """
        self.project_root = Path(project_root)
        self.consultation_api_url = consultation_api_url or os.getenv(
            "CONSULTATION_API_URL", "http://localhost:8001"
        )

        # 通知マネージャー
        self.notification_manager = NotificationManager() if enable_notifications else None

        # 統計情報
        self.stats = {
            "evaluations_performed": 0,
            "high_score_count": 0,
            "adopted_count": 0,
            "ai_evaluations": 0,
            "ai_errors": 0,
            "notifications_sent": 0,
        }

    async def evaluate(self, article: TechArticle) -> TechEvaluation:
        """
        技術記事・ツールを評価

        Args:
            article: 技術記事

        Returns:
            評価結果
        """
        logger.info(f"📊 Evaluating: {article.title}")

        evaluation = TechEvaluation(article=article)

        # 各スコアを計算
        evaluation.popularity_score = self._calculate_popularity_score(article)
        evaluation.quality_score = self._calculate_quality_score(article)
        evaluation.security_score = self._calculate_security_score(article)
        evaluation.compatibility_score = self._calculate_compatibility_score(article)

        # AI評価（consultation APIと統合）
        evaluation.ai_evaluation = await self._ai_evaluate(article)

        self.stats["evaluations_performed"] += 1

        # 高スコア候補の通知
        if evaluation.total_score >= 70:
            self.stats["high_score_count"] += 1

            # 通知送信（非同期）
            if self.notification_manager:
                try:
                    await self.notification_manager.notify_high_score_candidate(
                        title=article.title,
                        url=article.url,
                        score=evaluation.total_score,
                        category=article.category.value if article.category else "unknown",
                        source=self._extract_source(article.url)
                    )
                    self.stats["notifications_sent"] += 1
                    logger.info(f"📬 High score notification sent for: {article.title}")
                except Exception as e:
                    logger.warning(f"⚠️  Failed to send notification: {e}")

        # 自動採用の通知
        if evaluation.should_adopt:
            self.stats["adopted_count"] += 1

            # 通知送信（非同期）
            if self.notification_manager:
                try:
                    adoption_reason = self._build_adoption_reason(evaluation)
                    await self.notification_manager.notify_auto_adopted(
                        title=article.title,
                        url=article.url,
                        score=evaluation.total_score,
                        reason=adoption_reason
                    )
                    self.stats["notifications_sent"] += 1
                    logger.info(f"📬 Auto-adoption notification sent for: {article.title}")
                except Exception as e:
                    logger.warning(f"⚠️  Failed to send notification: {e}")

        logger.info(
            f"✅ Evaluation complete: {evaluation.total_score:.1f}/100 "
            f"(Adopt: {evaluation.should_adopt})"
        )

        return evaluation

    def _calculate_popularity_score(self, article: TechArticle) -> float:
        """
        人気度スコアを計算（改善版）

        Args:
            article: 技術記事

        Returns:
            人気度スコア (0-100)

        改善内容:
            - いいね数/スター数の正規化を修正
            - 重み付けを調整してより実用的なスコアリングに
            - YouTube動画の場合、YouTube Stats APIで計算済みのスコアを優先使用（Phase 7.2）
        """
        # YouTube動画の場合、YouTube Stats APIで計算済みのスコアを優先使用
        if article.metadata.get("popularity_score") is not None:
            return article.metadata["popularity_score"]

        # GitHub/その他の場合は従来のロジック
        # GitHubスター（最大100点）→ 60%の重み
        stars_score = 0.0
        if article.github_stars and article.github_stars > 0:
            stars_score = min((article.github_stars / 500.0) * 100.0, 100.0)

        # likes（最大100点）→ 40%の重み
        likes_score = 0.0
        if article.likes and article.likes > 0:
            likes_score = min((article.likes / 300.0) * 100.0, 100.0)

        score = 0.6 * stars_score + 0.4 * likes_score

        # コミュニティエンゲージメント（最大10点のボーナス）
        if getattr(article, "github_issues", 0) and article.github_issues > 20:
            score += min(article.github_issues / 10.0, 5.0)

        if getattr(article, "github_forks", 0) and article.github_forks > 50:
            score += min(article.github_forks / 20.0, 5.0)

        return min(score, 100.0)

    def _calculate_quality_score(self, article: TechArticle) -> float:
        """
        品質スコアを計算

        Args:
            article: 技術記事

        Returns:
            品質スコア (0-100)
        """
        score = 50.0  # ベーススコア

        # タイトルの長さ（適度な長さが望ましい）
        if 10 <= len(article.title) <= 80:
            score += 10.0

        # 説明文の存在
        if len(article.description) > 50:
            score += 10.0

        # タグの数（適切なタグ付け）
        if 2 <= len(article.tags) <= 10:
            score += 10.0

        # GitHubの場合、フォーク数も考慮
        if article.github_forks > 0:
            score += min(article.github_forks / 2.0, 20.0)

        return min(score, 100.0)

    def _calculate_security_score(self, article: TechArticle) -> float:
        """
        セキュリティスコアを計算

        Args:
            article: 技術記事

        Returns:
            セキュリティスコア (0-100)
        """
        score = 80.0  # デフォルトは比較的安全

        # 信頼できるソースから+10点
        trusted_sources = [
            "zenn.dev",
            "qiita.com",
            "github.com",
            "pypi.org",
            "npmjs.com",
        ]

        if any(source in article.url for source in trusted_sources):
            score += 10.0

        # 公式っぽいGitHubリポジトリ
        if article.github_url and article.github_stars > 100:
            score += 10.0

        return min(score, 100.0)

    def _calculate_compatibility_score(self, article: TechArticle) -> float:
        """
        適合性スコアを計算（AIUELABプロジェクトとの相性）

        Args:
            article: 技術記事

        Returns:
            適合性スコア (0-100)
        """
        score = 50.0  # ベーススコア

        # カテゴリに応じた評価
        category_scores = {
            TechCategory.MCP_SERVER: 100.0,  # MCPサーバーは最優先
            TechCategory.PYTHON_PACKAGE: 90.0,
            TechCategory.DEV_TOOL: 80.0,
            TechCategory.BEST_PRACTICE: 85.0,
            TechCategory.TUTORIAL: 70.0,
            TechCategory.NPM_PACKAGE: 75.0,
            TechCategory.LIBRARY: 80.0,
        }

        if article.category:
            score = category_scores.get(article.category, 50.0)

        # 関連キーワードでブースト
        relevant_keywords = [
            "mcp",
            "claude",
            "anthropic",
            "ai",
            "automation",
            "productivity",
            "python",
            "typescript",
        ]

        text = f"{article.title} {' '.join(article.tags)}".lower()
        keyword_matches = sum(1 for keyword in relevant_keywords if keyword in text)

        # マッチしたキーワード数に応じてボーナス（最大+20点）
        score += min(keyword_matches * 3.0, 20.0)

        return min(score, 100.0)

    async def _ai_evaluate(self, article: TechArticle) -> dict:
        """
        AI評価（Claude + Codex協議）

        Args:
            article: 技術記事

        Returns:
            AI評価結果
        """
        try:
            # consultation APIに評価リクエスト送信
            async with httpx.AsyncClient(timeout=60.0) as client:
                # 評価プロンプト構築
                evaluation_prompt = self._build_evaluation_prompt(article)

                # APIリクエスト（開発環境ではテスト用エンドポイントを使用）
                endpoint = (
                    "/api/analyze/test"
                    if os.getenv("ENVIRONMENT") == "development"
                    else "/api/analyze"
                )
                response = await client.post(
                    f"{self.consultation_api_url}{endpoint}",
                    json={"task": evaluation_prompt, "quick": False},
                )
                response.raise_for_status()

                analysis = response.json()

                # 結果を整形
                ai_result = self._parse_ai_response(analysis)

                self.stats["ai_evaluations"] += 1
                logger.info(f"✅ AI evaluation completed: {ai_result.get('recommendation')}")

                return ai_result

        except httpx.HTTPError as e:
            logger.error(f"❌ AI evaluation failed (HTTP error): {e}")
            self.stats["ai_errors"] += 1

            # エラー通知送信
            if self.notification_manager and self.stats["ai_errors"] % 5 == 0:
                # 5回ごとにエラー通知（頻繁すぎる通知を防ぐ）
                try:
                    await self.notification_manager.notify_error(
                        title="AI Evaluation HTTP Error",
                        error_message=f"{str(e)}\n\nArticle: {article.title}",
                        component="TechEvaluator"
                    )
                    logger.info("📬 Error notification sent")
                except Exception as notify_error:
                    logger.warning(f"⚠️  Failed to send error notification: {notify_error}")

            return {
                "usefulness": "unknown",
                "risks": ["AI評価エラー"],
                "recommendation": "Manual review required",
                "confidence": 0.0,
                "complexity_metrics": {},
                "error": str(e),
            }
        except Exception as e:
            logger.error(f"❌ AI evaluation failed: {e}")
            self.stats["ai_errors"] += 1

            # エラー通知送信
            if self.notification_manager and self.stats["ai_errors"] % 5 == 0:
                # 5回ごとにエラー通知（頻繁すぎる通知を防ぐ）
                try:
                    await self.notification_manager.notify_error(
                        title="AI Evaluation Error",
                        error_message=f"{str(e)}\n\nArticle: {article.title}",
                        component="TechEvaluator"
                    )
                    logger.info("📬 Error notification sent")
                except Exception as notify_error:
                    logger.warning(f"⚠️  Failed to send error notification: {notify_error}")

            return {
                "usefulness": "unknown",
                "risks": ["AI評価エラー"],
                "recommendation": "Manual review required",
                "confidence": 0.0,
                "complexity_metrics": {},
                "error": str(e),
            }

    def _build_evaluation_prompt(self, article: TechArticle) -> str:
        """
        AI評価用プロンプトを構築

        Args:
            article: 技術記事

        Returns:
            評価プロンプト
        """
        prompt_parts = [
            f"技術記事/ツールの評価を依頼します：",
            f"",
            f"【タイトル】{article.title}",
            f"【URL】{article.url}",
            f"【カテゴリ】{article.category.value}",
        ]

        if article.description:
            prompt_parts.append(f"【説明】{article.description}")

        if article.tags:
            prompt_parts.append(f"【タグ】{', '.join(article.tags)}")

        prompt_parts.extend(
            [
                f"",
                f"以下の観点で評価してください：",
                f"1. 有用性（usefulness）: この技術の実用性と価値",
                f"2. リスク（risks）: 潜在的な問題点や懸念事項",
                f"3. 推奨度（recommendation）: 採用すべきかの判断",
                f"",
                f"JSON形式で回答してください：",
                f'{{',
                f'  "usefulness": "high|medium|low",',
                f'  "risks": ["リスク1", "リスク2"],',
                f'  "recommendation": "推奨コメント"',
                f'}}',
            ]
        )

        return "\n".join(prompt_parts)

    def _parse_ai_response(self, analysis: dict) -> dict:
        """
        AI応答を解析

        Args:
            analysis: consultation APIからの応答

        Returns:
            整形済みAI評価結果
        """
        # デフォルト値
        result = {
            "usefulness": "medium",
            "risks": [],
            "recommendation": "Further evaluation needed",
            "confidence": 0.0,
            "complexity_metrics": {},
        }

        # complexity情報から評価を推測
        if "complexity" in analysis:
            complexity_data = analysis["complexity"]
            result["complexity_metrics"] = complexity_data

            # リスクレベルから有用性を評価
            risk_level = complexity_data.get("risk_level", 0.0)
            if risk_level < 0.3:
                result["usefulness"] = "high"
                result["confidence"] = 0.8
            elif risk_level < 0.6:
                result["usefulness"] = "medium"
                result["confidence"] = 0.6
            else:
                result["usefulness"] = "low"
                result["confidence"] = 0.4
                result["risks"].append("High complexity risk detected")

        # 分析結果からテキストを抽出
        if "result" in analysis:
            result["recommendation"] = str(analysis["result"])

        return result

    def _extract_source(self, url: str) -> str:
        """
        URLからソース名を抽出

        Args:
            url: URL

        Returns:
            ソース名（例: YouTube, GitHub, Zenn）
        """
        if "youtube.com" in url or "youtu.be" in url:
            return "YouTube"
        elif "github.com" in url:
            return "GitHub"
        elif "zenn.dev" in url:
            return "Zenn"
        elif "qiita.com" in url:
            return "Qiita"
        elif "dev.to" in url:
            return "Dev.to"
        else:
            # ドメイン名を抽出
            try:
                from urllib.parse import urlparse
                domain = urlparse(url).netloc
                return domain.replace("www.", "").split(".")[0].capitalize()
            except Exception:
                return "Web"

    def _build_adoption_reason(self, evaluation: TechEvaluation) -> str:
        """
        自動採用理由を構築

        Args:
            evaluation: 評価結果

        Returns:
            採用理由テキスト
        """
        reasons = []

        if evaluation.total_score >= 80:
            reasons.append(f"高スコア（{evaluation.total_score:.1f}点）")

        if evaluation.popularity_score >= 70:
            reasons.append("高い人気度")

        if evaluation.quality_score >= 70:
            reasons.append("高品質")

        if evaluation.compatibility_score >= 80:
            reasons.append("プロジェクトと高い適合性")

        if evaluation.ai_evaluation.get("usefulness") == "high":
            reasons.append("AI評価: 高い有用性")

        if not reasons:
            reasons.append("自動採用基準を満たす")

        return "、".join(reasons)

    async def close(self):
        """リソースをクローズ"""
        if self.notification_manager:
            await self.notification_manager.close()

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return self.stats.copy()
