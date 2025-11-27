#!/usr/bin/env python3
"""
Tech Auto-Adopter News Crawler テストスクリプト

使用方法:
    python scripts/test-news-crawler.py
    python scripts/test-news-crawler.py --site openai
    python scripts/test-news-crawler.py --discover-only
"""

import asyncio
import logging
import sys
from pathlib import Path

# プロジェクトルートをPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.news_crawler import NewsCrawler, FeedDiscoverer

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_feed_discovery():
    """フィード発見テスト"""
    print("\n" + "="*60)
    print("🔍 Feed Discovery Test")
    print("="*60 + "\n")

    discoverer = FeedDiscoverer()

    sites = {
        'OpenAI': 'https://openai.com/ja-JP/news/',
        'Cursor': 'https://cursor.com/ja/blog',
        'Anthropic': 'https://www.anthropic.com/news'
    }

    for name, url in sites.items():
        print(f"\n{'─'*60}")
        print(f"📡 Testing {name}: {url}")
        print(f"{'─'*60}")

        feeds = await discoverer.discover_feeds(url)

        if feeds:
            print(f"✅ Found {len(feeds)} feed(s):")
            for feed in feeds:
                print(f"   • {feed}")
        else:
            print(f"❌ No feeds found")

            # サイトマップも試行
            sitemap = await discoverer.discover_sitemap(url)
            if sitemap:
                print(f"ℹ️  Sitemap available: {sitemap}")


async def test_full_crawl(site_id: str = None):
    """フルクロールテスト"""
    print("\n" + "="*60)
    print("🚀 Full Crawl Test")
    print("="*60 + "\n")

    crawler = NewsCrawler()

    if site_id:
        # 特定サイトのみ
        result = await crawler.crawl_site(site_id)
        print_result(site_id, result)
    else:
        # 全サイト
        results = await crawler.crawl_all_sites()

        print("\n" + "="*60)
        print("📊 Crawl Results Summary")
        print("="*60 + "\n")

        for site, result in results.items():
            print_result(site, result)

    # 最新記事表示
    print("\n" + "="*60)
    print("📰 Recent Articles")
    print("="*60 + "\n")

    recent = crawler.get_recent_articles(site=site_id, limit=5)

    for i, article in enumerate(recent, 1):
        print(f"{i}. [{article['site'].upper()}] {article['title']}")
        print(f"   URL: {article['canonical_url']}")
        print(f"   Published: {article['published_at']}")
        print(f"   Lang: {article['lang']}, Reading time: {article['reading_time']}min")
        print()


def print_result(site: str, result):
    """クロール結果を整形表示"""
    print(f"{'─'*60}")
    print(f"Site: {site.upper()}")
    print(f"{'─'*60}")
    print(f"Status: {'✅ Success' if result.success else '❌ Failed'}")
    print(f"Articles Found: {result.articles_found}")
    print(f"  • New: {result.articles_new}")
    print(f"  • Updated: {result.articles_updated}")
    print(f"  • Skipped: {result.articles_skipped}")
    print(f"Duration: {result.duration_seconds:.2f}s")

    if result.errors:
        print(f"\n⚠️  Errors ({len(result.errors)}):")
        for error in result.errors[:3]:  # 最初の3件のみ表示
            print(f"  • {error}")
    print()


async def main():
    """メイン処理"""
    import argparse

    parser = argparse.ArgumentParser(description='Tech Auto-Adopter News Crawler Test')
    parser.add_argument(
        '--discover-only',
        action='store_true',
        help='フィード発見テストのみ実行'
    )
    parser.add_argument(
        '--site',
        choices=['openai', 'cursor', 'anthropic'],
        help='特定サイトのみクロール'
    )

    args = parser.parse_args()

    if args.discover_only:
        await test_feed_discovery()
    else:
        await test_full_crawl(site_id=args.site)

    print("\n✅ Test completed!")


if __name__ == '__main__':
    asyncio.run(main())
