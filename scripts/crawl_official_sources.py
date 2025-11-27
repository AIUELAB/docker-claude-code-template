#!/usr/bin/env python3
"""
Official Sources Crawler Script

公式ブログ（RSS）とGitHub Trendingから技術情報を収集してDBに保存
"""

import argparse
import asyncio
import hashlib
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.models import TechArticle
from src.tech_auto_adopter.sources.github_trending import GitHubTrendingCrawler
from src.tech_auto_adopter.sources.rss_crawler import RSSCrawler
from src.tech_auto_adopter.web.database import AsyncSessionLocal
from src.tech_auto_adopter.web.models_db import Discovery

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def generate_discovery_id(url: str) -> str:
    """
    URLからユニークIDを生成

    Args:
        url: 記事URL

    Returns:
        ハッシュベースのID
    """
    return hashlib.sha256(url.encode()).hexdigest()[:16]


async def article_to_discovery(article: TechArticle, session: AsyncSession) -> Discovery | None:
    """
    TechArticleをDiscoveryモデルに変換してDBに保存

    Args:
        article: 技術記事
        session: DBセッション

    Returns:
        保存したDiscovery（重複の場合はNone）
    """
    discovery_id = generate_discovery_id(article.url)

    # 既存チェック
    stmt = select(Discovery).where(Discovery.id == discovery_id)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        logger.debug(f"Already exists: {article.title}")
        return None

    # 新規Discovery作成
    discovery = Discovery(
        id=discovery_id,
        title=article.title,
        url=article.url,
        source=article.source.value,
        category=article.category.value if article.category else "dev_tool",
        package_name=article.package_name or article.metadata.get("source_name", ""),
        description=article.description or "",
        total_score=0.0,  # 初期値（評価前）
        popularity_score=0.0,
        quality_score=0.0,
        security_score=0.0,
        compatibility_score=0.0,
        github_stars=article.github_stars or 0,
        github_url=article.github_url,
        documentation_url=None,
        status="discovered",
        discovered_at=article.discovered_at or datetime.now(timezone.utc),
        evaluated_at=None,
        # 翻訳キャッシュ（Phase 1: 英語タイトルをそのまま設定）
        title_ja=article.title,
        description_ja=None,
        description_summary_ja=None,
        translated_at=None,
    )

    session.add(discovery)
    await session.commit()
    await session.refresh(discovery)

    logger.info(f"Saved: {discovery.title}")
    return discovery


async def crawl_rss_sources() -> int:
    """
    RSSソースをクロールしてDBに保存

    Returns:
        保存した記事数
    """
    logger.info("=== Starting RSS Crawl ===")

    crawler = RSSCrawler()
    articles = crawler.crawl_all_official_blogs()

    if not articles:
        logger.warning("No articles found from RSS sources")
        return 0

    # DB保存
    saved_count = 0
    async with AsyncSessionLocal() as session:
        for article in articles:
            discovery = await article_to_discovery(article, session)
            if discovery:
                saved_count += 1

    logger.info(f"RSS Crawl complete: {saved_count} new articles saved")
    return saved_count


async def crawl_github_trending() -> int:
    """
    GitHub TrendingをクロールしてDBに保存

    Returns:
        保存したリポジトリ数
    """
    logger.info("=== Starting GitHub Trending Crawl ===")

    crawler = GitHubTrendingCrawler()
    articles = crawler.crawl_all_trending()

    if not articles:
        logger.warning("No repositories found from GitHub Trending")
        return 0

    # DB保存
    saved_count = 0
    async with AsyncSessionLocal() as session:
        for article in articles:
            discovery = await article_to_discovery(article, session)
            if discovery:
                saved_count += 1

    logger.info(f"GitHub Trending Crawl complete: {saved_count} new repositories saved")
    return saved_count


async def crawl_all_sources() -> dict[str, int]:
    """
    すべてのソースをクロール

    Returns:
        ソース別の保存件数
    """
    logger.info("=== Starting Official Sources Crawl ===")

    results = {}

    # RSS クロール
    try:
        rss_count = await crawl_rss_sources()
        results["rss"] = rss_count
    except Exception as e:
        logger.error(f"RSS crawl failed: {e}")
        results["rss"] = 0

    # GitHub Trending クロール
    try:
        github_count = await crawl_github_trending()
        results["github_trending"] = github_count
    except Exception as e:
        logger.error(f"GitHub Trending crawl failed: {e}")
        results["github_trending"] = 0

    total = sum(results.values())
    logger.info(f"=== Crawl Complete: {total} total new discoveries ===")
    logger.info(f"Breakdown: {results}")

    return results


async def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(description="Crawl official sources for tech information")
    parser.add_argument(
        "--source",
        choices=["all", "rss", "github"],
        default="all",
        help="Source to crawl (default: all)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # クロール実行
    if args.source == "all":
        results = await crawl_all_sources()
    elif args.source == "rss":
        count = await crawl_rss_sources()
        results = {"rss": count}
    elif args.source == "github":
        count = await crawl_github_trending()
        results = {"github_trending": count}

    # サマリー表示
    print("\n" + "=" * 50)
    print("Crawl Summary")
    print("=" * 50)
    for source, count in results.items():
        print(f"  {source}: {count} new discoveries")
    print(f"  Total: {sum(results.values())} new discoveries")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
