"""
Content Extractor - 記事本文・メタデータの抽出
"""

import logging
from typing import Optional
from urllib.parse import urljoin

from selectolax.parser import HTMLParser
from readability import Document
from langdetect import detect, LangDetectException

logger = logging.getLogger(__name__)


class ContentExtractor:
    """記事コンテンツ抽出器"""

    def extract_from_html(self, html: str, url: str) -> dict:
        """
        HTMLから記事コンテンツを抽出

        Args:
            html: HTML文字列
            url: 元のURL

        Returns:
            抽出結果の辞書
        """
        parser = HTMLParser(html)

        # 基本メタデータ
        result = {
            'title': self._extract_title(parser),
            'author': self._extract_author(parser),
            'published_at': self._extract_published_date(parser),
            'summary': self._extract_summary(parser),
            'hero_image_url': self._extract_hero_image(parser, url),
            'og_meta': self._extract_og_metadata(parser),
            'twitter_meta': self._extract_twitter_metadata(parser),
            'lang': 'en',  # デフォルト
        }

        # 本文抽出（Readability）
        try:
            doc = Document(html)
            result['content_html'] = doc.summary()
            result['content_text'] = self._html_to_text(result['content_html'])
        except Exception as e:
            logger.warning(f"Readability extraction failed: {e}")
            # フォールバック：<article>タグから抽出
            result['content_html'], result['content_text'] = self._extract_main_content_fallback(parser)

        # 言語検出
        if result['content_text']:
            try:
                result['lang'] = detect(result['content_text'][:1000])
            except LangDetectException:
                pass

        return result

    def _extract_title(self, parser: HTMLParser) -> Optional[str]:
        """タイトル抽出（優先順位あり）"""
        # 1. og:title
        og_title = parser.css_first('meta[property="og:title"]')
        if og_title:
            return og_title.attributes.get('content', '').strip()

        # 2. <title>
        title_tag = parser.css_first('title')
        if title_tag:
            return title_tag.text().strip()

        # 3. <h1>
        h1 = parser.css_first('h1')
        if h1:
            return h1.text().strip()

        return None

    def _extract_author(self, parser: HTMLParser) -> Optional[str]:
        """著者名抽出"""
        # meta[name="author"]
        author_meta = parser.css_first('meta[name="author"]')
        if author_meta:
            return author_meta.attributes.get('content', '').strip()

        # JSON-LD
        for script in parser.css('script[type="application/ld+json"]'):
            try:
                import json
                data = json.loads(script.text())
                if isinstance(data, dict):
                    author = data.get('author', {})
                    if isinstance(author, dict):
                        return author.get('name', '')
                    elif isinstance(author, str):
                        return author
            except:
                pass

        return None

    def _extract_published_date(self, parser: HTMLParser) -> Optional[str]:
        """公開日時抽出"""
        # meta[property="article:published_time"]
        published_meta = parser.css_first('meta[property="article:published_time"]')
        if published_meta:
            return published_meta.attributes.get('content', '').strip()

        # JSON-LD
        for script in parser.css('script[type="application/ld+json"]'):
            try:
                import json
                data = json.loads(script.text())
                if isinstance(data, dict):
                    date_published = data.get('datePublished')
                    if date_published:
                        return date_published
            except:
                pass

        # <time>
        time_tag = parser.css_first('time[datetime]')
        if time_tag:
            return time_tag.attributes.get('datetime', '').strip()

        return None

    def _extract_summary(self, parser: HTMLParser) -> Optional[str]:
        """要約抽出"""
        # og:description
        og_desc = parser.css_first('meta[property="og:description"]')
        if og_desc:
            return og_desc.attributes.get('content', '').strip()

        # meta[name="description"]
        desc_meta = parser.css_first('meta[name="description"]')
        if desc_meta:
            return desc_meta.attributes.get('content', '').strip()

        return None

    def _extract_hero_image(self, parser: HTMLParser, base_url: str) -> Optional[str]:
        """ヒーロー画像URL抽出"""
        # og:image
        og_image = parser.css_first('meta[property="og:image"]')
        if og_image:
            img_url = og_image.attributes.get('content', '').strip()
            return urljoin(base_url, img_url) if img_url else None

        # 最初の大きな画像
        for img in parser.css('img'):
            src = img.attributes.get('src', '')
            if src and (img.attributes.get('width', 0) or 0) > 400:
                return urljoin(base_url, src)

        return None

    def _extract_og_metadata(self, parser: HTMLParser) -> dict:
        """Open Graph メタデータ抽出"""
        og_meta = {}
        for meta in parser.css('meta[property^="og:"]'):
            prop = meta.attributes.get('property', '')
            content = meta.attributes.get('content', '')
            if prop and content:
                key = prop.replace('og:', '')
                og_meta[key] = content

        return og_meta

    def _extract_twitter_metadata(self, parser: HTMLParser) -> dict:
        """Twitter Card メタデータ抽出"""
        twitter_meta = {}
        for meta in parser.css('meta[name^="twitter:"]'):
            name = meta.attributes.get('name', '')
            content = meta.attributes.get('content', '')
            if name and content:
                key = name.replace('twitter:', '')
                twitter_meta[key] = content

        return twitter_meta

    def _extract_main_content_fallback(self, parser: HTMLParser) -> tuple[str, str]:
        """
        フォールバック：<article>タグから本文抽出

        Returns:
            (content_html, content_text)
        """
        article = parser.css_first('article')
        if article:
            html_content = article.html
            text_content = article.text()
            return html_content, text_content

        # さらにフォールバック：<main>
        main = parser.css_first('main')
        if main:
            html_content = main.html
            text_content = main.text()
            return html_content, text_content

        return '', ''

    def _html_to_text(self, html: str) -> str:
        """HTMLをプレーンテキストに変換"""
        if not html:
            return ''

        parser = HTMLParser(html)

        # スクリプト・スタイル除去
        for tag in parser.css('script, style, nav, footer, aside'):
            tag.decompose()

        return parser.body.text(separator=' ', strip=True)
