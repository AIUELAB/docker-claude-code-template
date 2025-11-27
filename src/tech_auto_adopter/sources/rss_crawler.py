#!/usr/bin/env python3
"""
RSS Feed Crawler for Tech Auto-Adopter

公式ブログのRSS/Atomフィードをクロールして技術情報を収集
"""

import hashlib
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import feedparser
import yaml

from ..models import TechArticle, TechCategory, TechSource

logger = logging.getLogger(__name__)


class RSSCrawler:
    """RSS/Atomフィードクローラー"""

    def __init__(self, config_path: str | Path = "config/sources.yaml"):
        """
        初期化

        Args:
            config_path: ソース設定ファイルのパス
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.cache_dir = Path(self.config.get("global_settings", {})
                              .get("cache", {})
                              .get("directory", ".tech_cache/sources"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self) -> dict[str, Any]:
        """設定ファイルを読み込み"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _get_category_from_config(self, category_str: str) -> TechCategory:
        """カテゴリ文字列をTechCategoryに変換"""
        category_mapping = {
            "claude_ai": TechCategory.DEV_TOOL,
            "openai": TechCategory.DEV_TOOL,
            "swift": TechCategory.LIBRARY,
            "cursor": TechCategory.DEV_TOOL,
            "python": TechCategory.LIBRARY,
            "dev_tool": TechCategory.DEV_TOOL,
        }
        return category_mapping.get(category_str, TechCategory.TUTORIAL)

    def _parse_feed(self, url: str) -> feedparser.FeedParserDict | None:
        """
        RSSフィードをパース

        Args:
            url: フィードURL

        Returns:
            パース結果（失敗時はNone）
        """
        try:
            logger.info(f"Fetching RSS feed: {url}")
            feed = feedparser.parse(url)

            if feed.bozo:
                logger.warning(f"Feed parsing had issues: {url} - {feed.bozo_exception}")

            return feed
        except Exception as e:
            logger.error(f"Failed to parse feed {url}: {e}")
            return None

    def _filter_entry(self, entry: Any, filters: dict[str, Any]) -> bool:
        """
        エントリがフィルタ条件を満たすか判定

        Args:
            entry: フィードエントリ
            filters: フィルタ設定

        Returns:
            条件を満たす場合True
        """
        # キーワードフィルタ
        keywords = filters.get("keywords", [])
        if keywords:
            title = entry.get("title", "").lower()
            summary = entry.get("summary", "").lower()
            content = title + " " + summary

            if not any(keyword.lower() in content for keyword in keywords):
                logger.debug(f"Filtered by keywords: {entry.get('title')}")
                return False

        # 文字数フィルタ
        min_word_count = filters.get("min_word_count", 0)
        if min_word_count > 0:
            summary = entry.get("summary", "")
            word_count = len(summary.split())
            if word_count < min_word_count:
                logger.debug(f"Filtered by word count ({word_count} < {min_word_count}): {entry.get('title')}")
                return False

        # 日付フィルタ
        max_age_days = filters.get("max_age_days", 0)
        if max_age_days > 0:
            published = entry.get("published_parsed") or entry.get("updated_parsed")
            if published:
                published_dt = datetime(*published[:6], tzinfo=timezone.utc)
                age = datetime.now(timezone.utc) - published_dt
                if age > timedelta(days=max_age_days):
                    logger.debug(f"Filtered by age ({age.days} days): {entry.get('title')}")
                    return False

        return True

    def _generate_id(self, url: str) -> str:
        """
        URLからユニークIDを生成

        Args:
            url: 記事URL

        Returns:
            ハッシュベースのID
        """
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    def _entry_to_article(self, entry: Any, source_name: str, category: TechCategory) -> TechArticle:
        """
        フィードエントリをTechArticleに変換

        Args:
            entry: フィードエントリ
            source_name: ソース名
            category: カテゴリ

        Returns:
            TechArticle
        """
        # 公開日時の取得
        published = entry.get("published_parsed") or entry.get("updated_parsed")
        published_at = None
        if published:
            published_at = datetime(*published[:6], tzinfo=timezone.utc)

        # 作者の取得
        author = entry.get("author", "")
        if not author and entry.get("authors"):
            author = ", ".join([a.get("name", "") for a in entry["authors"]])

        # タグの取得
        tags = []
        if entry.get("tags"):
            tags = [tag.get("term", "") for tag in entry["tags"] if tag.get("term")]

        # コンテンツの取得
        content = ""
        if entry.get("content"):
            content = entry["content"][0].get("value", "")
        elif entry.get("summary"):
            content = entry.get("summary", "")

        # ソースの判定（blog記事として扱う）
        source = TechSource.GITHUB  # デフォルト
        if "anthropic" in source_name.lower():
            source = TechSource.GITHUB  # Anthropicブログ
        elif "openai" in source_name.lower():
            source = TechSource.GITHUB  # OpenAIブログ
        elif "swift" in source_name.lower():
            source = TechSource.GITHUB  # Swift.orgブログ

        return TechArticle(
            title=entry.get("title", "Untitled"),
            url=entry.get("link", ""),
            source=source,
            category=category,
            description=entry.get("summary", "")[:500],  # 最初の500文字
            author=author,
            published_at=published_at,
            discovered_at=datetime.now(timezone.utc),
            content=content,
            tags=tags,
            metadata={
                "source_name": source_name,
                "feed_type": "rss",
            }
        )

    def crawl_source(self, source_config: dict[str, Any]) -> list[TechArticle]:
        """
        単一のRSSソースをクロール

        Args:
            source_config: ソース設定

        Returns:
            取得した記事のリスト
        """
        url = source_config.get("url")
        if not url:
            logger.error(f"No URL in source config: {source_config.get('name')}")
            return []

        feed = self._parse_feed(url)
        if not feed or not feed.entries:
            logger.warning(f"No entries found in feed: {source_config.get('name')}")
            return []

        articles = []
        filters = source_config.get("filters", {})
        category_str = source_config.get("category", "dev_tool")
        category = self._get_category_from_config(category_str)
        source_name = source_config.get("name", "Unknown")

        for entry in feed.entries:
            if self._filter_entry(entry, filters):
                article = self._entry_to_article(entry, source_name, category)
                articles.append(article)
                logger.info(f"Crawled: {article.title}")

        logger.info(f"Crawled {len(articles)} articles from {source_name}")
        return articles

    def crawl_all_official_blogs(self) -> list[TechArticle]:
        """
        設定ファイル内のすべての公式ブログをクロール

        Returns:
            取得した全記事のリスト
        """
        official_blogs = self.config.get("sources", {}).get("official_blogs", [])

        if not official_blogs:
            logger.warning("No official blogs configured")
            return []

        all_articles = []
        for blog_config in official_blogs:
            try:
                articles = self.crawl_source(blog_config)
                all_articles.extend(articles)
            except Exception as e:
                logger.error(f"Failed to crawl {blog_config.get('name')}: {e}")
                continue

        logger.info(f"Total articles crawled: {len(all_articles)}")
        return all_articles
