#!/usr/bin/env python3
"""
YouTube Discovery & Evaluation Pipeline Runner

YouTube監視 → AI評価 → 自動採用の完全パイプラインを実行
"""

import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent / "src"))

from tech_auto_adopter.discovery.youtube_evaluator_integration import (
    YouTubeEvaluatorPipeline,
)


def setup_logging(verbose: bool = False):
    """ロギング設定"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(".tech_cache/youtube_discovery.log"),
        ],
    )


async def main():
    """メイン処理"""
    import argparse

    parser = argparse.ArgumentParser(
        description="YouTube Discovery & Evaluation Pipeline"
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=24,
        help="何時間前までの動画を取得するか（デフォルト: 24）",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=70.0,
        help="自動採用のスコア閾値（デフォルト: 70.0）",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="詳細ログを表示"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="評価のみ実行（自動採用はスキップ）",
    )

    args = parser.parse_args()

    # ロギング設定
    setup_logging(args.verbose)

    # .envファイルをロード
    project_root = Path(__file__).parent
    load_dotenv(project_root / ".env")

    # パイプライン実行
    logger = logging.getLogger(__name__)
    logger.info("🚀 Starting YouTube Discovery & Evaluation Pipeline")
    logger.info(f"   Hours back: {args.hours}")
    logger.info(f"   Auto-adopt threshold: {args.threshold}")
    logger.info(f"   Dry run: {args.dry_run}")

    try:
        pipeline = YouTubeEvaluatorPipeline(project_root)

        if args.dry_run:
            # Dry run: 評価のみ
            logger.info("\n⚠️  DRY RUN MODE - Auto-adoption disabled")
            discoveries = await pipeline.monitor.check_all_channels(args.hours)
            logger.info(f"✅ Would discover {len(discoveries)} videos")

            from tech_auto_adopter.discovery.youtube_to_article import (
                YouTubeToArticleConverter,
            )

            articles = YouTubeToArticleConverter.convert_batch(discoveries)
            logger.info(f"✅ Would convert {len(articles)} articles")

            for i, article in enumerate(articles[:5], 1):  # 最初の5件を表示
                logger.info(f"\n📺 [{i}] {article.title}")
                logger.info(f"   URL: {article.url}")
                logger.info(f"   Channel: {article.author}")
                logger.info(f"   Category: {article.category}")
                logger.info(f"   Tags: {', '.join(article.tags[:5])}")

        else:
            # 本番実行
            summary = await pipeline.run_discovery_and_evaluation(
                hours_back=args.hours, auto_adopt_threshold=args.threshold
            )

            # サマリー表示
            logger.info("\n" + "=" * 60)
            logger.info("✅ Pipeline completed successfully")
            logger.info("=" * 60)
            logger.info(f"Videos discovered: {summary['stats']['videos_discovered']}")
            logger.info(
                f"Evaluations performed: {summary['stats']['evaluations_performed']}"
            )
            logger.info(f"High score count: {summary['stats']['high_score_count']}")
            logger.info(f"Auto-adopted: {summary['stats']['auto_adopted_count']}")

    except KeyboardInterrupt:
        logger.info("\n⚠️  Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ Pipeline failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
