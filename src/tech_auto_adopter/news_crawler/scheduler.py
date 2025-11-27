"""
News Crawler Scheduler - 定期実行スケジューラー
"""

import asyncio
import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from .news_crawler import NewsCrawler
from .crawl_history import CrawlHistory
from .notifier import get_notifier
from .evaluator_integration import NewsEvaluatorIntegration

logger = logging.getLogger(__name__)


class NewsCrawlerScheduler:
    """ニュースクローラースケジューラー"""

    def __init__(
        self,
        db_path: str = ".tech_cache/news_articles.db",
        interval_minutes: int = 60,
        enable_evaluation: bool = True,
        enable_auto_adoption: bool = False
    ):
        """
        初期化

        Args:
            db_path: データベースパス
            interval_minutes: クロール間隔（分）
            enable_evaluation: 記事評価を有効化（デフォルト: True）
            enable_auto_adoption: 自動採用を有効化（デフォルト: False）
        """
        self.crawler = NewsCrawler(db_path=db_path)
        self.history = CrawlHistory(db_path=db_path)
        self.notifier = get_notifier()
        self.scheduler = AsyncIOScheduler()
        self.interval_minutes = interval_minutes

        # 評価システム（オプション）
        self.enable_evaluation = enable_evaluation
        if enable_evaluation:
            self.evaluator_integration = NewsEvaluatorIntegration(
                db_path=db_path,
                enable_auto_adoption=enable_auto_adoption
            )
            logger.info("✅ Article evaluation enabled")
        else:
            self.evaluator_integration = None

    async def run_scheduled_crawl(self):
        """スケジュール実行されるクロール処理"""
        logger.info("="*60)
        logger.info(f"🕐 Scheduled crawl started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)

        try:
            # 全サイトクロール
            results = await self.crawler.crawl_all_sites()

            # 履歴記録
            for site_id, result in results.items():
                # 発見方法の判定
                discovery_method = "rss"  # デフォルト
                if site_id == "anthropic" and result.articles_found > 0:
                    discovery_method = "sitemap"

                # 履歴エントリ作成
                entry_id = self.history.start_crawl(site_id, discovery_method)

                # 結果を記録
                self.history.complete_crawl(
                    entry_id=entry_id,
                    success=result.success,
                    articles_found=result.articles_found,
                    articles_new=result.articles_new,
                    articles_updated=result.articles_updated,
                    articles_skipped=result.articles_skipped,
                    duration_seconds=result.duration_seconds,
                    errors=result.errors
                )

            # サマリー表示
            self._print_summary(results)

            # 通知送信（新規記事がある場合のみ）
            total_new = sum(r.articles_new for r in results.values())
            if total_new > 0:
                self.notifier.notify_crawl_results(results)
                logger.info(f"📬 Notification sent ({total_new} new articles)")

            # 記事評価（有効な場合）
            if self.enable_evaluation and total_new > 0:
                logger.info("\n" + "="*60)
                logger.info("📊 Evaluating new articles...")
                logger.info("="*60)

                try:
                    evaluations = await self.evaluator_integration.evaluate_new_articles()

                    # 評価統計を表示
                    eval_stats = self.evaluator_integration.get_stats()
                    logger.info(f"\n📈 Evaluation Summary:")
                    logger.info(f"  - Articles evaluated: {eval_stats['articles_evaluated']}")
                    logger.info(f"  - High score candidates: {eval_stats['high_score_count']}")
                    logger.info(f"  - Auto-adopted: {eval_stats['adopted_count']}")

                    # 高スコア記事を表示
                    high_score_articles = self.evaluator_integration.get_high_score_articles(limit=5)
                    if high_score_articles:
                        logger.info(f"\n🌟 Top {len(high_score_articles)} High Score Articles:")
                        for article in high_score_articles:
                            logger.info(
                                f"  - {article['article_title'][:50]}... "
                                f"(score: {article['total_score']:.1f})"
                            )

                except Exception as e:
                    logger.error(f"❌ Article evaluation failed: {e}", exc_info=True)

        except Exception as e:
            logger.error(f"❌ Scheduled crawl failed: {e}", exc_info=True)
            # エラー通知
            self.notifier.notify_error("all_sites", str(e))

        logger.info("="*60)
        logger.info(f"✅ Scheduled crawl completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)

    def _print_summary(self, results: dict):
        """クロール結果のサマリーを表示"""
        logger.info("\n📊 Crawl Summary:")
        logger.info("-" * 60)

        total_found = 0
        total_new = 0
        total_updated = 0
        total_errors = 0

        for site_id, result in results.items():
            status_icon = "✅" if result.success else "❌"
            logger.info(f"{status_icon} {site_id.upper()}: "
                       f"{result.articles_new} new, "
                       f"{result.articles_updated} updated, "
                       f"{result.articles_skipped} skipped "
                       f"({result.duration_seconds:.1f}s)")

            total_found += result.articles_found
            total_new += result.articles_new
            total_updated += result.articles_updated
            total_errors += len(result.errors)

        logger.info("-" * 60)
        logger.info(f"📈 TOTAL: {total_new} new, {total_updated} updated ({total_errors} errors)")
        logger.info("")

    def start(self):
        """スケジューラーを起動"""
        # インターバルトリガー（N分ごと）
        self.scheduler.add_job(
            self.run_scheduled_crawl,
            trigger=IntervalTrigger(minutes=self.interval_minutes),
            id='news_crawler_interval',
            name=f'News Crawler (every {self.interval_minutes} min)',
            replace_existing=True
        )

        # 起動時に1回実行
        self.scheduler.add_job(
            self.run_scheduled_crawl,
            trigger='date',
            id='news_crawler_startup',
            name='News Crawler (startup)',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info(f"🚀 News Crawler Scheduler started (interval: {self.interval_minutes} min)")

    def stop(self):
        """スケジューラーを停止"""
        self.scheduler.shutdown()
        logger.info("⏹️  News Crawler Scheduler stopped")

    def run_forever(self):
        """スケジューラーを永続実行"""
        self.start()

        try:
            # イベントループを維持
            asyncio.get_event_loop().run_forever()
        except (KeyboardInterrupt, SystemExit):
            logger.info("🛑 Shutting down scheduler...")
            self.stop()


def main():
    """メイン関数"""
    import argparse

    parser = argparse.ArgumentParser(description='News Crawler Scheduler')
    parser.add_argument(
        '--interval',
        type=int,
        default=60,
        help='Crawl interval in minutes (default: 60)'
    )
    parser.add_argument(
        '--db-path',
        type=str,
        default='.tech_cache/news_articles.db',
        help='Database path'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Log level'
    )

    args = parser.parse_args()

    # ログ設定
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # スケジューラー起動
    scheduler = NewsCrawlerScheduler(
        db_path=args.db_path,
        interval_minutes=args.interval
    )

    scheduler.run_forever()


if __name__ == '__main__':
    main()
