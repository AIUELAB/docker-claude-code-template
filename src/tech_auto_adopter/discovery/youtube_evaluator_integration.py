#!/usr/bin/env python3
"""
YouTube Evaluator Integration

YouTube監視とAI評価システムの統合レイヤー
"""

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from ..evaluator import TechEvaluator
from ..models import TechArticle, TechEvaluation
from .youtube_monitor import YouTubeMonitor
from .youtube_stats import YouTubeStatsFetcher
from .youtube_to_article import YouTubeToArticleConverter

logger = logging.getLogger(__name__)


class YouTubeEvaluatorPipeline:
    """YouTube監視 → TechArticle変換 → AI評価の統合パイプライン"""

    def __init__(
        self,
        project_root: str | Path,
        api_key: str | None = None,
        consultation_api_url: str | None = None,
    ):
        """
        初期化

        Args:
            project_root: プロジェクトルート
            api_key: YouTube Data API Key
            consultation_api_url: Consultation API URL
        """
        self.project_root = Path(project_root)
        self.cache_dir = self.project_root / ".tech_cache"
        self.cache_dir.mkdir(exist_ok=True)

        # YouTube Monitor初期化
        self.monitor = YouTubeMonitor(project_root, api_key)

        # YouTube Stats Fetcher初期化
        self.stats_fetcher = YouTubeStatsFetcher(api_key)

        # Tech Evaluator初期化
        self.evaluator = TechEvaluator(project_root, consultation_api_url)

        # 統計情報
        self.stats = {
            "videos_discovered": 0,
            "articles_converted": 0,
            "evaluations_performed": 0,
            "high_score_count": 0,
            "auto_adopted_count": 0,
        }

    async def run_discovery_and_evaluation(
        self, hours_back: int = 24, auto_adopt_threshold: float = 70.0
    ) -> dict[str, Any]:
        """
        YouTube監視とAI評価の完全パイプライン実行

        Args:
            hours_back: 何時間前までの動画を取得するか
            auto_adopt_threshold: 自動採用のスコア閾値

        Returns:
            実行結果サマリー
        """
        logger.info("🚀 Starting YouTube discovery and evaluation pipeline")
        logger.info(f"   Hours back: {hours_back}")
        logger.info(f"   Auto-adopt threshold: {auto_adopt_threshold}")

        # Phase 1: YouTube監視
        logger.info("\n📺 Phase 1: YouTube discovery")
        discoveries = await self.monitor.check_all_channels(hours_back)
        self.stats["videos_discovered"] = len(discoveries)
        logger.info(f"✅ Discovered {len(discoveries)} new videos")

        if not discoveries:
            logger.info("ℹ️  No new videos found")
            return self._generate_summary()

        # Phase 2: TechArticle変換
        logger.info("\n🔄 Phase 2: Converting to TechArticles")
        articles = YouTubeToArticleConverter.convert_batch(discoveries)
        self.stats["articles_converted"] = len(articles)
        logger.info(f"✅ Converted {len(articles)} articles")

        # Phase 2.5: YouTube Stats統合
        logger.info("\n📊 Phase 2.5: Enriching with YouTube statistics")
        await self._enrich_with_youtube_stats(articles)
        logger.info(f"✅ Enriched {len(articles)} articles with YouTube stats")

        # Phase 3: AI評価
        logger.info("\n🤖 Phase 3: AI evaluation")
        evaluations = []
        high_score_articles = []

        for i, article in enumerate(articles, 1):
            logger.info(f"[{i}/{len(articles)}] Evaluating: {article.title}")
            try:
                evaluation = await self.evaluator.evaluate(article)
                evaluations.append(evaluation)
                self.stats["evaluations_performed"] += 1

                score = evaluation.total_score
                logger.info(
                    f"   Score: {score:.1f}/100 "
                    f"({'✅ Adopt' if evaluation.should_adopt else '❌ Skip'})"
                )

                if score >= auto_adopt_threshold:
                    self.stats["high_score_count"] += 1
                    high_score_articles.append((article, evaluation))
                    logger.info(f"   🎯 High score candidate: {article.title}")

            except Exception as e:
                logger.error(f"❌ Evaluation failed for '{article.title}': {e}")

        # Phase 4: 評価結果の保存
        logger.info("\n💾 Phase 4: Saving results")
        await self._save_evaluations(evaluations)
        await self._save_high_score_candidates(high_score_articles)

        # Phase 5: 自動採用（オプション）
        if high_score_articles:
            logger.info(f"\n🎯 Phase 5: Auto-adoption ({len(high_score_articles)} candidates)")
            self.stats["auto_adopted_count"] = await self._auto_adopt(
                high_score_articles
            )
            logger.info(f"✅ Auto-adopted {self.stats['auto_adopted_count']} items")

        # サマリー生成
        return self._generate_summary()

    async def _save_evaluations(self, evaluations: list[TechEvaluation]):
        """評価結果をキャッシュに保存"""
        cache_file = self.cache_dir / "youtube_evaluations.jsonl"
        try:
            with open(cache_file, "a", encoding="utf-8") as f:
                for evaluation in evaluations:
                    eval_data = {
                        "title": evaluation.article.title,
                        "url": evaluation.article.url,
                        "source": evaluation.article.source.value,
                        "category": evaluation.article.category.value,
                        "total_score": evaluation.total_score,
                        "popularity_score": evaluation.popularity_score,
                        "quality_score": evaluation.quality_score,
                        "security_score": evaluation.security_score,
                        "compatibility_score": evaluation.compatibility_score,
                        "should_adopt": evaluation.should_adopt,
                        "evaluated_at": evaluation.evaluated_at.isoformat(),
                    }
                    f.write(json.dumps(eval_data, ensure_ascii=False) + "\n")
            logger.info(f"✅ Saved {len(evaluations)} evaluations to {cache_file}")
        except Exception as e:
            logger.error(f"❌ Failed to save evaluations: {e}")

    async def _save_high_score_candidates(
        self, candidates: list[tuple[TechArticle, TechEvaluation]]
    ):
        """高スコア候補をキャッシュに保存"""
        cache_file = self.cache_dir / "youtube_high_score_candidates.jsonl"
        try:
            with open(cache_file, "a", encoding="utf-8") as f:
                for article, evaluation in candidates:
                    candidate_data = {
                        "title": article.title,
                        "url": article.url,
                        "description": article.description,
                        "channel": article.author,
                        "category": article.category.value,
                        "tags": article.tags,
                        "total_score": evaluation.total_score,
                        "evaluated_at": evaluation.evaluated_at.isoformat(),
                    }
                    f.write(json.dumps(candidate_data, ensure_ascii=False) + "\n")
            logger.info(f"✅ Saved {len(candidates)} high-score candidates")
        except Exception as e:
            logger.error(f"❌ Failed to save candidates: {e}")

    async def _auto_adopt(
        self, candidates: list[tuple[TechArticle, TechEvaluation]]
    ) -> int:
        """
        高スコア候補を自動採用リストに追加

        Args:
            candidates: 高スコア候補リスト

        Returns:
            自動採用された件数
        """
        adopted_file = self.cache_dir / "auto_adopted_urls.json"
        adopted_urls = set()

        # 既存の採用済みURLをロード
        if adopted_file.exists():
            try:
                with open(adopted_file, "r", encoding="utf-8") as f:
                    adopted_data = json.load(f)
                    adopted_urls = set(adopted_data.get("urls", []))
            except Exception as e:
                logger.warning(f"⚠️  Failed to load adopted URLs: {e}")

        # 新規採用
        newly_adopted = 0
        for article, evaluation in candidates:
            if article.url not in adopted_urls:
                adopted_urls.add(article.url)
                newly_adopted += 1
                logger.info(f"   ✅ Auto-adopted: {article.title}")

        # 保存
        try:
            with open(adopted_file, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "urls": sorted(list(adopted_urls)),
                        "count": len(adopted_urls),
                        "last_updated": asyncio.get_event_loop().time(),
                    },
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
            logger.info(f"💾 Saved {len(adopted_urls)} adopted URLs")
        except Exception as e:
            logger.error(f"❌ Failed to save adopted URLs: {e}")

        return newly_adopted

    async def _enrich_with_youtube_stats(self, articles: list[TechArticle]):
        """
        TechArticleにYouTube統計情報を追加

        Args:
            articles: TechArticleリスト（in-place更新）
        """
        from datetime import datetime

        for article in articles:
            # YouTube動画のみ処理
            if "youtube.com" not in article.url and "youtu.be" not in article.url:
                continue

            try:
                # YouTube Stats APIから統計情報を取得
                stats = await self.stats_fetcher.get_video_stats_from_url(article.url)

                if stats:
                    # metadataにYouTube統計情報を保存
                    article.metadata["youtube_stats"] = stats

                    # published_atから日数を計算
                    days_since_published = 1  # デフォルト値
                    if "published_at" in stats:
                        try:
                            from datetime import datetime

                            published_dt = datetime.fromisoformat(
                                stats["published_at"].replace("Z", "+00:00")
                            )
                            now = datetime.now(published_dt.tzinfo)
                            days_since_published = max((now - published_dt).days, 1)
                        except Exception as e:
                            logger.warning(
                                f"⚠️  Failed to parse published_at: {e}"
                            )

                    # popularity_scoreを計算
                    popularity_score = self.stats_fetcher.calculate_popularity_score(
                        view_count=stats.get("view_count", 0),
                        like_count=stats.get("like_count", 0),
                        comment_count=stats.get("comment_count", 0),
                        days_since_published=days_since_published,
                    )

                    article.metadata["popularity_score"] = popularity_score

                    logger.debug(
                        f"   📊 {article.title[:50]}... → popularity: {popularity_score:.1f}"
                    )

                else:
                    logger.warning(
                        f"⚠️  Failed to fetch YouTube stats for: {article.title}"
                    )
                    article.metadata["popularity_score"] = 0.0

            except Exception as e:
                logger.error(
                    f"❌ Error enriching article '{article.title}': {e}"
                )
                article.metadata["popularity_score"] = 0.0

    def _generate_summary(self) -> dict[str, Any]:
        """実行結果のサマリーを生成"""
        summary = {
            "pipeline": "YouTube Discovery & Evaluation",
            "timestamp": asyncio.get_event_loop().time(),
            "stats": self.stats.copy(),
            "evaluator_stats": self.evaluator.get_stats(),
        }

        logger.info("\n" + "=" * 60)
        logger.info("📊 Pipeline Summary")
        logger.info("=" * 60)
        logger.info(f"Videos discovered:       {self.stats['videos_discovered']}")
        logger.info(f"Articles converted:      {self.stats['articles_converted']}")
        logger.info(f"Evaluations performed:   {self.stats['evaluations_performed']}")
        logger.info(f"High score count:        {self.stats['high_score_count']}")
        logger.info(f"Auto-adopted:            {self.stats['auto_adopted_count']}")
        logger.info("=" * 60)

        return summary

    def get_stats(self) -> dict[str, Any]:
        """統計情報を取得"""
        return {
            "pipeline_stats": self.stats.copy(),
            "evaluator_stats": self.evaluator.get_stats(),
        }


async def run_youtube_pipeline(
    project_root: str | Path,
    hours_back: int = 24,
    auto_adopt_threshold: float = 70.0,
) -> dict[str, Any]:
    """
    YouTube監視パイプラインを実行（便利関数）

    Args:
        project_root: プロジェクトルート
        hours_back: 何時間前までの動画を取得するか
        auto_adopt_threshold: 自動採用のスコア閾値

    Returns:
        実行結果サマリー
    """
    pipeline = YouTubeEvaluatorPipeline(project_root)
    return await pipeline.run_discovery_and_evaluation(
        hours_back=hours_back, auto_adopt_threshold=auto_adopt_threshold
    )
