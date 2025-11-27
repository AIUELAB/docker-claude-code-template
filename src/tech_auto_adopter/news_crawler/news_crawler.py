"""
News Crawler - メインクローラークラス
"""

import asyncio
import logging
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse
from urllib.parse import parse_qs, urlencode, urlunparse

import httpx
import feedparser
from dateutil import parser as date_parser

from .feed_discoverer import FeedDiscoverer
from .content_extractor import ContentExtractor
from .models import NewsArticle, CrawlResult
from .retry_handler import RetryHandler, RateLimiter, get_rate_limiter
from .sitemap_parser import SitemapParser

logger = logging.getLogger(__name__)


class NewsCrawler:
    """
    ニュースクローラー

    OpenAI, Cursor, Anthropicのニュース記事を収集
    """

    def __init__(
        self,
        db_path: str = ".tech_cache/news_articles.db",
        timeout: float = 30.0,
        rate_limit_seconds: float = 1.0
    ):
        """
        初期化

        Args:
            db_path: SQLiteデータベースパス
            timeout: HTTPタイムアウト（秒）
            rate_limit_seconds: レート制限（秒/リクエスト）
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True, parents=True)

        self.timeout = timeout
        self.rate_limit_seconds = rate_limit_seconds
        self.user_agent = "TechAutoAdopter/1.0 (News Crawler; +https://github.com/aiuelab)"

        self.feed_discoverer = FeedDiscoverer(timeout=timeout)
        self.content_extractor = ContentExtractor()
        self.retry_handler = RetryHandler()
        self.sitemap_parser = SitemapParser(timeout=timeout)

        # サイト設定
        self.sites = {
            'openai': {
                'name': 'OpenAI',
                'base_url': 'https://openai.com/ja-JP/news/',
                'lang_default': 'ja'
            },
            'cursor': {
                'name': 'Cursor',
                'base_url': 'https://cursor.com/ja/blog',
                'lang_default': 'ja'
            },
            'anthropic': {
                'name': 'Anthropic',
                'base_url': 'https://www.anthropic.com/news',
                'lang_default': 'en'
            }
        }

        self._init_db()

    def _init_db(self):
        """データベース初期化（既存スキーマを使用）"""
        conn = sqlite3.connect(self.db_path)
        # 既存のテーブルがあればそのまま使用
        # なければ作成（既存スキーマと同じ）
        conn.close()
        logger.info(f"✅ Database initialized: {self.db_path}")

    async def crawl_all_sites(self) -> dict[str, CrawlResult]:
        """
        全サイトをクロール

        Returns:
            サイト別のクロール結果
        """
        logger.info("🚀 Starting news crawl for all sites...")

        results = {}

        for site_id, site_config in self.sites.items():
            logger.info(f"\n{'='*60}")
            logger.info(f"📰 Crawling {site_config['name']} ({site_id})")
            logger.info(f"{'='*60}")

            start_time = time.time()

            try:
                result = await self.crawl_site(site_id)
                result.duration_seconds = time.time() - start_time
                results[site_id] = result

                logger.info(f"✅ {site_config['name']}: {result.articles_found} articles found, "
                          f"{result.articles_new} new, {result.articles_updated} updated")

            except Exception as e:
                logger.error(f"❌ Failed to crawl {site_config['name']}: {e}", exc_info=True)
                results[site_id] = CrawlResult(
                    site=site_id,
                    success=False,
                    errors=[str(e)],
                    duration_seconds=time.time() - start_time
                )

            # レート制限
            await asyncio.sleep(self.rate_limit_seconds)

        return results

    async def crawl_site(self, site_id: str) -> CrawlResult:
        """
        特定サイトをクロール

        Args:
            site_id: サイトID ('openai', 'cursor', 'anthropic')

        Returns:
            クロール結果
        """
        site_config = self.sites.get(site_id)
        if not site_config:
            raise ValueError(f"Unknown site: {site_id}")

        result = CrawlResult(site=site_id, success=True)

        # 1. フィード発見
        feed_urls = await self.feed_discoverer.discover_feeds(site_config['base_url'])

        article_urls = []

        if feed_urls:
            # 2a. フィードから記事URL抽出
            for feed_url in feed_urls:
                logger.info(f"📡 Parsing feed: {feed_url}")
                urls = await self._parse_feed(feed_url, site_id)
                article_urls.extend(urls)
                result.articles_found += len(urls)
        else:
            # 2b. フィードがない場合、サイトマップを試行
            logger.warning(f"⚠️  No feeds found for {site_id}, trying sitemap")
            sitemap_url = await self.feed_discoverer.discover_sitemap(site_config['base_url'])

            if sitemap_url:
                logger.info(f"📋 Using sitemap: {sitemap_url}")
                sitemap_entries = await self.sitemap_parser.parse_sitemap(sitemap_url, url_filter='/news/')

                # 最新順にソート
                sitemap_entries = self.sitemap_parser.sort_by_lastmod(sitemap_entries, reverse=True)

                # 最新100件に制限（初回クロールのため）
                sitemap_entries = sitemap_entries[:100]

                article_urls = [entry['loc'] for entry in sitemap_entries]
                result.articles_found += len(article_urls)
            else:
                logger.error(f"❌ No feeds or sitemap found for {site_id}")
                result.success = False
                result.errors.append("No feeds or sitemap found")
                return result

        # 重複除去
        article_urls = list(set(article_urls))
        logger.info(f"📋 Found {len(article_urls)} unique articles")

        # 3. 各記事を取得・保存
        for url in article_urls:
            try:
                article = await self._fetch_and_extract(url, site_id, site_config)

                if article:
                    # コンテンツハッシュが生成されていることを確認
                    if article.hash_content is None:
                        logger.warning(f"⚠️  Skipping {url}: No content hash (content extraction failed)")
                        result.articles_skipped += 1
                    else:
                        # DB保存
                        is_new, is_updated = self._save_article(article)

                        if is_new:
                            result.articles_new += 1
                        elif is_updated:
                            result.articles_updated += 1
                        else:
                            result.articles_skipped += 1

                # レート制限
                await asyncio.sleep(self.rate_limit_seconds)

            except Exception as e:
                error_msg = f"{url}: {str(e)}"
                logger.error(f"Failed to process {url}: {e}")
                result.errors.append(error_msg)

                # 403エラーの特別ログ
                if "403" in str(e) or "Forbidden" in str(e):
                    logger.warning(f"🚫 Access denied (403) for {url} - This URL may require authentication or be blocked")

        return result

    async def _parse_feed(self, feed_url: str, site_id: str) -> list[str]:
        """
        RSSフィードをパースして記事URLリストを抽出

        Args:
            feed_url: フィードURL
            site_id: サイトID

        Returns:
            記事URLリスト
        """
        async def _fetch_feed():
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    feed_url,
                    headers={'User-Agent': self.user_agent},
                    follow_redirects=True
                )
                response.raise_for_status()
                return response

        try:
            # RetryHandlerで再試行付き取得
            rate_limiter = get_rate_limiter(site_id, requests_per_second=1.0)
            await rate_limiter.acquire()

            response = await self.retry_handler.execute_with_retry(_fetch_feed)

            if response is None:
                logger.error(f"Feed fetch failed after retries: {feed_url}")
                return []

            feed = feedparser.parse(response.text)

            urls = []
            for entry in feed.entries:
                url = entry.get('link', '')
                if url:
                    # URL正規化
                    url = self._normalize_url(url)
                    urls.append(url)

            logger.info(f"✅ Parsed {len(urls)} articles from feed")
            return urls

        except Exception as e:
            logger.error(f"Failed to parse feed {feed_url}: {e}")
            return []

    async def _fetch_and_extract(
        self,
        url: str,
        site_id: str,
        site_config: dict
    ) -> Optional[NewsArticle]:
        """
        記事URLを取得してコンテンツを抽出

        Args:
            url: 記事URL
            site_id: サイトID
            site_config: サイト設定

        Returns:
            NewsArticle（失敗時None）
        """
        # DB から既存記事の ETag/Last-Modified を取得
        existing_etag, existing_last_modified = self._get_existing_cache_headers(url)

        async def _fetch_article():
            headers = {'User-Agent': self.user_agent}

            # 条件付きGETリクエスト（変更検出）
            if existing_etag:
                headers['If-None-Match'] = existing_etag
            if existing_last_modified:
                headers['If-Modified-Since'] = existing_last_modified

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    url,
                    headers=headers,
                    follow_redirects=True
                )
                response.raise_for_status()
                return response

        try:
            # RetryHandlerで再試行付き取得
            rate_limiter = get_rate_limiter(site_id, requests_per_second=1.0)
            await rate_limiter.acquire()

            response = await self.retry_handler.execute_with_retry(_fetch_article)

            if response is None:
                logger.warning(f"Article fetch failed after retries: {url}")
                return None

            # 304 Not Modified の場合
            if response.status_code == 304:
                logger.debug(f"⏭️  Not modified (304): {url}")
                # fetched_at のみ更新して終了
                self._update_fetched_at(url)
                return None

            # コンテンツ抽出
            extracted = self.content_extractor.extract_from_html(response.text, url)

            # NewsArticle作成
            article = NewsArticle(
                canonical_url=url,  # TODO: canonical抽出
                url=url,
                site=site_id,
                lang=extracted.get('lang', site_config['lang_default']),
                title=extracted.get('title', ''),
                summary=extracted.get('summary'),
                content_text=extracted.get('content_text'),
                content_html=extracted.get('content_html'),
                author=extracted.get('author'),
                hero_image_url=extracted.get('hero_image_url'),
                og_meta=extracted.get('og_meta', {}),
                twitter_meta=extracted.get('twitter_meta', {}),
                source_type='rss'
            )

            # published_at パース
            if extracted.get('published_at'):
                try:
                    article.published_at = date_parser.parse(extracted['published_at'])
                except:
                    pass

            # ハッシュ生成
            article.generate_hashes()

            # 読了時間推定
            article.estimate_reading_time()

            # ETag / Last-Modified
            article.etag = response.headers.get('etag')
            article.last_modified = response.headers.get('last-modified')

            logger.debug(f"✅ Extracted: {article.title[:50]}...")

            return article

        except Exception as e:
            logger.error(f"Failed to fetch/extract {url}: {e}")
            return None

    def _normalize_url(self, url: str) -> str:
        """
        URL正規化（トラッキングパラメータ除去等）

        Args:
            url: 元のURL

        Returns:
            正規化されたURL
        """
        parsed = urlparse(url)

        # トラッキングパラメータ除去
        tracking_params = {
            'utm_source', 'utm_medium', 'utm_campaign',
            'utm_content', 'utm_term', 'ref', 'source',
            'fbclid', 'gclid'
        }

        query = parse_qs(parsed.query)
        clean_query = {k: v for k, v in query.items() if k not in tracking_params}

        # 再構築
        normalized = urlunparse((
            parsed.scheme,
            parsed.netloc.lower(),
            parsed.path,
            '',  # params
            urlencode(clean_query, doseq=True),
            ''  # fragment
        ))

        return normalized

    def _save_article(self, article: NewsArticle) -> tuple[bool, bool]:
        """
        記事をDBに保存（UPSERT）

        Args:
            article: 記事データ

        Returns:
            (is_new, is_updated)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 既存チェック
        cursor.execute(
            "SELECT id, hash_content FROM articles WHERE canonical_url = ?",
            (article.canonical_url,)
        )
        existing = cursor.fetchone()

        data = article.to_db_dict()

        if existing:
            # 既存記事
            if existing[1] != article.hash_content:
                # コンテンツ更新あり
                cursor.execute(f"""
                    UPDATE articles SET
                        {', '.join(f"{k} = ?" for k in data.keys())}
                    WHERE canonical_url = ?
                """, list(data.values()) + [article.canonical_url])
                conn.commit()
                conn.close()
                logger.debug(f"📝 Updated: {article.title[:50]}...")
                return False, True
            else:
                # 変更なし
                conn.close()
                logger.debug(f"⏭️  Skipped (no change): {article.title[:50]}...")
                return False, False
        else:
            # 新規記事
            cursor.execute(f"""
                INSERT INTO articles ({', '.join(data.keys())})
                VALUES ({', '.join('?' * len(data))})
            """, list(data.values()))
            conn.commit()
            conn.close()
            logger.info(f"✨ New article: {article.title}")
            return True, False

    def _get_existing_cache_headers(self, url: str) -> tuple[Optional[str], Optional[str]]:
        """
        既存記事のETag/Last-Modifiedヘッダーを取得

        Args:
            url: 記事URL

        Returns:
            (etag, last_modified)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT etag, last_modified FROM articles WHERE canonical_url = ?",
            (url,)
        )
        result = cursor.fetchone()
        conn.close()

        if result:
            return result[0], result[1]
        return None, None

    def _update_fetched_at(self, url: str):
        """
        fetched_atのみ更新（304 Not Modifiedの場合）

        Args:
            url: 記事URL
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE articles SET fetched_at = CURRENT_TIMESTAMP WHERE canonical_url = ?",
            (url,)
        )
        conn.commit()
        conn.close()

    def get_recent_articles(self, site: Optional[str] = None, limit: int = 10) -> list[dict]:
        """
        最新記事を取得

        Args:
            site: サイトID（Noneなら全サイト）
            limit: 取得件数

        Returns:
            記事リスト
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        if site:
            cursor = conn.execute("""
                SELECT * FROM articles
                WHERE site = ?
                ORDER BY published_at DESC, fetched_at DESC
                LIMIT ?
            """, (site, limit))
        else:
            cursor = conn.execute("""
                SELECT * FROM articles
                ORDER BY published_at DESC, fetched_at DESC
                LIMIT ?
            """, (limit,))

        articles = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return articles
