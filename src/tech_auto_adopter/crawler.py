#!/usr/bin/env python3
"""
Tech Crawler - 技術情報収集エンジン
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

import httpx

from .models import TechArticle, TechCategory, TechSource

logger = logging.getLogger(__name__)


class TechCrawler:
    """技術情報収集エンジン"""

    def __init__(self, cache_dir: str = ".tech_cache") -> None:
        """
        初期化

        Args:
            cache_dir: キャッシュディレクトリ
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)

        # 統計情報
        self.stats = {
            "articles_discovered": 0,
            "articles_cached": 0,
            "api_calls": 0,
            "errors": 0,
        }

    async def crawl_all(self) -> list[TechArticle]:
        """
        全ソースから情報収集

        Returns:
            発見した技術記事リスト
        """
        logger.info("🔍 Starting comprehensive tech crawl...")

        tasks = [
            self.crawl_zenn(),
            self.crawl_qiita(),
            self.crawl_github_trending(),
            # self.crawl_pypi(),  # 実装予定
            # self.crawl_npm(),   # 実装予定
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_articles: list[TechArticle] = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Crawl error: {result}")
                self.stats["errors"] += 1
            elif isinstance(result, list):
                all_articles.extend(result)

        self.stats["articles_discovered"] = len(all_articles)
        logger.info(f"✅ Crawl complete: {len(all_articles)} articles discovered")

        return all_articles

    async def crawl_zenn(self, limit: int = 20) -> list[TechArticle]:
        """
        Zennのトレンド記事を取得

        Args:
            limit: 取得記事数

        Returns:
            Zenn記事リスト
        """
        logger.info("📰 Crawling Zenn...")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Zenn APIからトレンド記事を取得
                response = await client.get(
                    "https://zenn.dev/api/articles",
                    params={
                        "order": "daily",  # デイリーランキング
                        "count": limit,
                    },
                )
                response.raise_for_status()
                data = response.json()

            self.stats["api_calls"] += 1

            articles = []
            for item in data.get("articles", []):
                # MCP、Claude、AI関連記事を優先
                tags = [tag.get("name", "") for tag in item.get("topics", [])]
                is_relevant = any(
                    keyword in " ".join(tags).lower()
                    for keyword in ["mcp", "claude", "ai", "python", "typescript"]
                )

                if not is_relevant:
                    continue

                article = TechArticle(
                    title=item.get("title", ""),
                    url=f"https://zenn.dev{item.get('path', '')}",
                    source=TechSource.ZENN,
                    description=item.get("emoji", "") + " " + item.get("title", ""),
                    author=item.get("user", {}).get("username", ""),
                    published_at=self._parse_datetime(item.get("published_at")),
                    likes=item.get("liked_count", 0),
                    tags=tags,
                )

                # カテゴリ推定
                article.category = self._estimate_category(article)

                articles.append(article)

            logger.info(f"✅ Found {len(articles)} relevant Zenn articles")
            return articles

        except Exception as e:
            logger.error(f"Failed to crawl Zenn: {e}")
            return []

    async def crawl_qiita(self, limit: int = 20) -> list[TechArticle]:
        """
        Qiitaのトレンド記事を取得

        Args:
            limit: 取得記事数

        Returns:
            Qiita記事リスト
        """
        logger.info("📰 Crawling Qiita...")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Qiita APIからトレンド記事を取得
                response = await client.get(
                    "https://qiita.com/api/v2/items",
                    params={"page": 1, "per_page": limit, "query": "MCP OR Claude OR AI"},
                )
                response.raise_for_status()
                data = response.json()

            self.stats["api_calls"] += 1

            articles = []
            for item in data:
                tags = [tag.get("name", "") for tag in item.get("tags", [])]

                article = TechArticle(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    source=TechSource.QIITA,
                    description=item.get("rendered_body", "")[:200],
                    author=item.get("user", {}).get("id", ""),
                    published_at=self._parse_datetime(item.get("created_at")),
                    likes=item.get("likes_count", 0),
                    comments=item.get("comments_count", 0),
                    tags=tags,
                )

                article.category = self._estimate_category(article)
                articles.append(article)

            logger.info(f"✅ Found {len(articles)} Qiita articles")
            return articles

        except Exception as e:
            logger.error(f"Failed to crawl Qiita: {e}")
            return []

    async def crawl_github_trending(self, language: str = "python") -> list[TechArticle]:
        """
        GitHub Trendingを取得

        Args:
            language: プログラミング言語

        Returns:
            トレンドリポジトリリスト
        """
        logger.info(f"📰 Crawling GitHub Trending ({language})...")

        try:
            # GitHub Trending (非公式API)
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    "https://api.github.com/search/repositories",
                    params={
                        "q": f"language:{language} mcp OR claude",
                        "sort": "stars",
                        "order": "desc",
                        "per_page": 20,
                    },
                )
                response.raise_for_status()
                data = response.json()

            self.stats["api_calls"] += 1

            articles = []
            for item in data.get("items", []):
                article = TechArticle(
                    title=item.get("full_name", ""),
                    url=item.get("html_url", ""),
                    source=TechSource.GITHUB,
                    description=item.get("description", ""),
                    author=item.get("owner", {}).get("login", ""),
                    github_url=item.get("html_url", ""),
                    github_stars=item.get("stargazers_count", 0),
                    github_forks=item.get("forks_count", 0),
                    tags=[language, "github"],
                )

                article.category = TechCategory.LIBRARY
                articles.append(article)

            logger.info(f"✅ Found {len(articles)} GitHub repositories")
            return articles

        except Exception as e:
            logger.error(f"Failed to crawl GitHub: {e}")
            return []

    def _estimate_category(self, article: TechArticle) -> TechCategory:
        """
        記事のカテゴリを推定

        Args:
            article: 技術記事

        Returns:
            推定カテゴリ
        """
        text = f"{article.title} {article.description} {' '.join(article.tags)}".lower()

        if "mcp" in text and "server" in text:
            return TechCategory.MCP_SERVER
        elif "pypi" in text or "pip install" in text:
            return TechCategory.PYTHON_PACKAGE
        elif "npm" in text or "yarn add" in text:
            return TechCategory.NPM_PACKAGE
        elif "tutorial" in text or "how to" in text:
            return TechCategory.TUTORIAL
        elif "best practice" in text or "tips" in text:
            return TechCategory.BEST_PRACTICE
        else:
            return TechCategory.DEV_TOOL

    def _parse_datetime(self, date_str: str | None) -> datetime | None:
        """日時文字列をパース"""
        if not date_str:
            return None

        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except Exception:
            return None

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return self.stats.copy()
