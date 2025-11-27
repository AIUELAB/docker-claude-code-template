"""
Sitemap Parser - XML Sitemapの解析
"""

import logging
from typing import Optional
from datetime import datetime
from xml.etree import ElementTree as ET

import httpx

logger = logging.getLogger(__name__)


class SitemapParser:
    """XMLサイトマップパーサー"""

    def __init__(self, timeout: float = 30.0):
        """
        初期化

        Args:
            timeout: HTTPタイムアウト（秒）
        """
        self.timeout = timeout
        self.user_agent = "TechAutoAdopter/1.0 (News Crawler; +https://github.com/aiuelab)"

    async def parse_sitemap(
        self,
        sitemap_url: str,
        url_filter: Optional[str] = None
    ) -> list[dict]:
        """
        サイトマップをパースしてURLリストを取得

        Args:
            sitemap_url: サイトマップURL
            url_filter: URLフィルタ（この文字列を含むURLのみ抽出）

        Returns:
            URLリスト [{'loc': str, 'lastmod': Optional[str], 'priority': Optional[float]}]
        """
        logger.info(f"📡 Parsing sitemap: {sitemap_url}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    sitemap_url,
                    headers={'User-Agent': self.user_agent},
                    follow_redirects=True
                )

                if response.status_code != 200:
                    logger.error(f"Sitemap fetch failed: {response.status_code}")
                    return []

            # XML パース
            root = ET.fromstring(response.content)

            # 名前空間対応
            namespace = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}

            urls = []

            # <sitemap>タグがあればサイトマップインデックス
            sitemaps = root.findall('.//ns:sitemap', namespace)
            if sitemaps:
                logger.info(f"📋 Sitemap index found, parsing {len(sitemaps)} sub-sitemaps")
                # サイトマップインデックスの場合、再帰的に各サイトマップをパース
                for sitemap in sitemaps:
                    loc = sitemap.find('ns:loc', namespace)
                    if loc is not None and loc.text:
                        sub_urls = await self.parse_sitemap(loc.text, url_filter)
                        urls.extend(sub_urls)
                return urls

            # 通常のサイトマップ（<url>タグ）
            url_entries = root.findall('.//ns:url', namespace)

            for url_entry in url_entries:
                loc = url_entry.find('ns:loc', namespace)
                if loc is None or not loc.text:
                    continue

                url_text = loc.text.strip()

                # フィルタ適用
                if url_filter and url_filter not in url_text:
                    continue

                # lastmod抽出
                lastmod_elem = url_entry.find('ns:lastmod', namespace)
                lastmod = lastmod_elem.text if lastmod_elem is not None else None

                # priority抽出
                priority_elem = url_entry.find('ns:priority', namespace)
                priority = None
                if priority_elem is not None and priority_elem.text:
                    try:
                        priority = float(priority_elem.text)
                    except ValueError:
                        pass

                urls.append({
                    'loc': url_text,
                    'lastmod': lastmod,
                    'priority': priority
                })

            logger.info(f"✅ Parsed {len(urls)} URLs from sitemap")
            return urls

        except ET.ParseError as e:
            logger.error(f"XML parse error: {e}")
            return []
        except Exception as e:
            logger.error(f"Failed to parse sitemap {sitemap_url}: {e}")
            return []

    def filter_news_urls(self, urls: list[dict], path_pattern: str = '/news/') -> list[dict]:
        """
        ニュース記事URLのみフィルタ

        Args:
            urls: URLリスト
            path_pattern: パスパターン（デフォルト: '/news/'）

        Returns:
            フィルタ後のURLリスト
        """
        filtered = [url for url in urls if path_pattern in url['loc']]
        logger.info(f"🔍 Filtered {len(filtered)}/{len(urls)} news URLs")
        return filtered

    def sort_by_lastmod(self, urls: list[dict], reverse: bool = True) -> list[dict]:
        """
        lastmodでソート（新しい順）

        Args:
            urls: URLリスト
            reverse: 降順（新しい順）ならTrue

        Returns:
            ソート後のURLリスト
        """
        def get_lastmod_datetime(url_dict):
            lastmod = url_dict.get('lastmod')
            if not lastmod:
                return datetime.min

            try:
                # ISO 8601 パース
                from dateutil import parser as date_parser
                return date_parser.parse(lastmod)
            except:
                return datetime.min

        sorted_urls = sorted(urls, key=get_lastmod_datetime, reverse=reverse)
        return sorted_urls
