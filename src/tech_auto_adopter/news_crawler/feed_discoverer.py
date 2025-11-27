"""
Feed Discoverer - RSS/Atom/Sitemapの発見と検証
"""

import asyncio
import logging
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx
import feedparser
from selectolax.parser import HTMLParser

logger = logging.getLogger(__name__)


class FeedDiscoverer:
    """RSS/Atom/Sitemap フィード発見器"""

    def __init__(self, timeout: float = 30.0):
        """
        初期化

        Args:
            timeout: HTTPリクエストタイムアウト（秒）
        """
        self.timeout = timeout
        self.user_agent = "TechAutoAdopter/1.0 (News Crawler; +https://github.com/aiuelab)"

    async def discover_feeds(self, site_url: str) -> list[str]:
        """
        サイトからフィードURLを発見

        優先順位:
        1. 既知のフィードURL（設定から）
        2. HTMLのlink[rel="alternate"]
        3. 一般的なパス（/feed, /rss, /atom.xml等）

        Args:
            site_url: サイトURL

        Returns:
            発見したフィードURLリスト
        """
        logger.info(f"🔍 Discovering feeds for {site_url}")

        # 既知のフィードURLマップ
        known_feeds = {
            'openai.com': [
                'https://openai.com/news/rss.xml',
                'https://openai.com/feed.xml',
            ],
            'cursor.com': [
                'https://cursor.com/blog/rss.xml',
                'https://cursor.com/blog/feed.xml',
            ],
            'anthropic.com': [
                'https://www.anthropic.com/news/rss.xml',
                'https://www.anthropic.com/feed.xml',
            ]
        }

        domain = urlparse(site_url).netloc
        feeds = []

        # 1. 既知のフィードを試行
        if domain in known_feeds:
            for feed_url in known_feeds[domain]:
                if await self._validate_feed(feed_url):
                    feeds.append(feed_url)
                    logger.info(f"✅ Found known feed: {feed_url}")

        # 2. HTMLから自動発見
        if not feeds:
            discovered = await self._discover_from_html(site_url)
            feeds.extend(discovered)

        # 3. 一般的なパスを試行
        if not feeds:
            common_paths = [
                '/feed',
                '/rss',
                '/feed.xml',
                '/rss.xml',
                '/atom.xml',
                '/blog/feed',
                '/blog/rss',
                '/news/feed',
                '/news/rss',
            ]

            for path in common_paths:
                feed_url = urljoin(site_url, path)
                if await self._validate_feed(feed_url):
                    feeds.append(feed_url)
                    logger.info(f"✅ Found feed at common path: {feed_url}")
                    break  # 1つ見つかればOK

        if not feeds:
            logger.warning(f"❌ No feeds found for {site_url}")

        return feeds

    async def _validate_feed(self, feed_url: str) -> bool:
        """
        フィードURLが有効か検証

        Args:
            feed_url: フィードURL

        Returns:
            有効ならTrue
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    feed_url,
                    headers={'User-Agent': self.user_agent},
                    follow_redirects=True
                )

                if response.status_code != 200:
                    return False

                # feedparserでパース試行
                feed = feedparser.parse(response.text)

                # エラーチェック
                if feed.bozo and not feed.entries:
                    return False

                # エントリが1つ以上あればOK
                return len(feed.entries) > 0

        except Exception as e:
            logger.debug(f"Failed to validate feed {feed_url}: {e}")
            return False

    async def _discover_from_html(self, site_url: str) -> list[str]:
        """
        HTMLから<link rel="alternate">を探してフィードを発見

        Args:
            site_url: サイトURL

        Returns:
            発見したフィードURLリスト
        """
        feeds = []

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    site_url,
                    headers={'User-Agent': self.user_agent},
                    follow_redirects=True
                )

                if response.status_code != 200:
                    return feeds

                parser = HTMLParser(response.text)

                # <link rel="alternate" type="application/rss+xml">
                for link in parser.css('link[rel="alternate"]'):
                    link_type = link.attributes.get('type', '')
                    href = link.attributes.get('href', '')

                    if 'rss' in link_type or 'atom' in link_type or 'feed' in link_type:
                        feed_url = urljoin(site_url, href)
                        if await self._validate_feed(feed_url):
                            feeds.append(feed_url)
                            logger.info(f"✅ Discovered feed from HTML: {feed_url}")

        except Exception as e:
            logger.error(f"Failed to discover from HTML {site_url}: {e}")

        return feeds

    async def discover_sitemap(self, site_url: str) -> Optional[str]:
        """
        サイトマップURLを発見

        Args:
            site_url: サイトURL

        Returns:
            サイトマップURL（見つからなければNone）
        """
        domain = urlparse(site_url).netloc
        scheme = urlparse(site_url).scheme

        sitemap_url = f"{scheme}://{domain}/sitemap.xml"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.head(
                    sitemap_url,
                    headers={'User-Agent': self.user_agent},
                    follow_redirects=True
                )

                if response.status_code == 200:
                    logger.info(f"✅ Found sitemap: {sitemap_url}")
                    return sitemap_url

        except Exception as e:
            logger.debug(f"Sitemap not found at {sitemap_url}: {e}")

        return None
