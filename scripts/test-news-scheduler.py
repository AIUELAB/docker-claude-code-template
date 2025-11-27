#!/usr/bin/env python3
"""
News Crawler Scheduler テストスクリプト

使用方法:
    python scripts/test-news-scheduler.py       # 1回だけ実行
    python scripts/test-news-scheduler.py --run  # 継続実行（Ctrl+Cで停止）
"""

import asyncio
import logging
import sys
from pathlib import Path

# プロジェクトルートをPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.news_crawler.scheduler import NewsCrawlerScheduler
from src.tech_auto_adopter.news_crawler.crawl_history import CrawlHistory

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_single_run():
    """単発実行テスト"""
    print("\n" + "="*60)
    print("🧪 Testing News Crawler Scheduler (Single Run)")
    print("="*60 + "\n")

    scheduler = NewsCrawlerScheduler(interval_minutes=60)

    # 1回だけクロール実行
    await scheduler.run_scheduled_crawl()

    # 履歴確認
    print("\n" + "="*60)
    print("📊 Crawl History")
    print("="*60 + "\n")

    history = CrawlHistory()

    for site in ['openai', 'cursor', 'anthropic']:
        latest = history.get_latest_crawl(site)
        if latest:
            print(f"🔹 {site.upper()}")
            print(f"   Started: {latest['started_at']}")
            print(f"   Duration: {latest['duration_seconds']:.1f}s")
            print(f"   New: {latest['articles_new']}, "
                  f"Updated: {latest['articles_updated']}, "
                  f"Skipped: {latest['articles_skipped']}")
            print(f"   Errors: {latest['error_count']}")
            print()

    # 統計表示
    print("="*60)
    print("📈 Statistics (Last 7 Days)")
    print("="*60 + "\n")

    for site in ['openai', 'cursor', 'anthropic']:
        stats = history.get_stats(site=site, days=7)
        print(f"🔹 {site.upper()}")
        print(f"   Total Crawls: {stats['total_crawls']}")
        print(f"   Success Rate: {stats['success_rate']:.1f}%")
        print(f"   New Articles: {stats['total_new_articles']}")
        print(f"   Updated Articles: {stats['total_updated_articles']}")
        print(f"   Avg Duration: {stats['avg_duration']:.1f}s")
        print()


def test_continuous_run():
    """継続実行テスト（5分間隔）"""
    print("\n" + "="*60)
    print("🧪 Testing News Crawler Scheduler (Continuous Run)")
    print("="*60 + "\n")
    print("ℹ️  Running with 5-minute interval...")
    print("⌨️  Press Ctrl+C to stop\n")

    # 短い間隔でテスト
    scheduler = NewsCrawlerScheduler(interval_minutes=5)
    scheduler.run_forever()


async def main():
    """メイン関数"""
    import argparse

    parser = argparse.ArgumentParser(description='News Crawler Scheduler Test')
    parser.add_argument(
        '--run',
        action='store_true',
        help='Run continuously (default: single run test)'
    )

    args = parser.parse_args()

    if args.run:
        test_continuous_run()
    else:
        await test_single_run()

    print("\n✅ Test completed!")


if __name__ == '__main__':
    asyncio.run(main())
