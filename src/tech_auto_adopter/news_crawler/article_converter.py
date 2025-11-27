"""
Article Converter - NewsArticle → TechArticle 変換

ニュースクローラーで取得した記事をTech Auto-Adopter評価システムで
処理できる形式に変換します。
"""

import logging
from datetime import datetime

from ..models import TechArticle, TechCategory, TechSource
from .models import NewsArticle

logger = logging.getLogger(__name__)


class ArticleConverter:
    """NewsArticle → TechArticle コンバーター"""

    # サイトID → TechSource マッピング
    SOURCE_MAPPING = {
        'openai': TechSource.GITHUB,  # OpenAI関連はGitHub系として扱う
        'cursor': TechSource.GITHUB,  # Cursor関連もGitHub系として扱う
        'anthropic': TechSource.GITHUB,
    }

    # カテゴリ判定キーワード
    CATEGORY_KEYWORDS = {
        TechCategory.MCP_SERVER: [
            'mcp', 'model context protocol', 'claude code', 'server'
        ],
        TechCategory.DEV_TOOL: [
            'tool', 'cli', 'editor', 'ide', 'cursor', 'vscode'
        ],
        TechCategory.BEST_PRACTICE: [
            'best practice', 'guide', 'how to', 'tutorial', 'introduction'
        ],
        TechCategory.LIBRARY: [
            'library', 'framework', 'package', 'sdk'
        ],
        TechCategory.TUTORIAL: [
            'getting started', 'walkthrough', 'example', 'demo'
        ],
    }

    def __init__(self):
        """初期化"""
        self.stats = {
            'total_converted': 0,
            'by_category': {},
            'by_source': {},
        }

    def convert(self, news_article: NewsArticle) -> TechArticle:
        """
        NewsArticleをTechArticleに変換

        Args:
            news_article: ニュース記事

        Returns:
            Tech Auto-Adopter用の記事オブジェクト
        """
        # ソース判定
        source = self._determine_source(news_article)

        # カテゴリ判定
        category = self._determine_category(news_article)

        # TechArticle作成
        tech_article = TechArticle(
            title=news_article.title,
            url=news_article.canonical_url,
            source=source,
            category=category,
            description=news_article.summary or "",
            author=news_article.author or "",
            published_at=news_article.published_at,
            discovered_at=news_article.fetched_at,

            # メトリクス（ニュース記事には無いので0）
            likes=0,
            comments=0,
            views=0,

            # コンテンツ
            content=news_article.content_text or "",
            tags=news_article.tags or [],

            # GitHub/パッケージ情報（今後拡張可能）
            github_url=None,
            github_stars=0,
            github_forks=0,
            package_name=None,
            package_version=None,
        )

        # 統計更新
        self.stats['total_converted'] += 1
        self.stats['by_category'][category.value] = \
            self.stats['by_category'].get(category.value, 0) + 1
        self.stats['by_source'][source.value] = \
            self.stats['by_source'].get(source.value, 0) + 1

        logger.debug(
            f"✅ Converted: {news_article.title[:50]}... "
            f"(source: {source.value}, category: {category.value})"
        )

        return tech_article

    def _determine_source(self, article: NewsArticle) -> TechSource:
        """
        記事のソースを判定

        Args:
            article: ニュース記事

        Returns:
            TechSource
        """
        site = article.site.lower()

        # サイトIDから直接マッピング
        if site in self.SOURCE_MAPPING:
            return self.SOURCE_MAPPING[site]

        # URLからの判定
        url_lower = article.canonical_url.lower()
        if 'github.com' in url_lower:
            return TechSource.GITHUB
        elif 'pypi.org' in url_lower:
            return TechSource.PYPI
        elif 'npmjs.com' in url_lower:
            return TechSource.NPM
        elif 'youtube.com' in url_lower or 'youtu.be' in url_lower:
            return TechSource.YOUTUBE

        # デフォルト（公式ブログなのでGitHub系扱い）
        return TechSource.GITHUB

    def _determine_category(self, article: NewsArticle) -> TechCategory:
        """
        記事のカテゴリを判定

        Args:
            article: ニュース記事

        Returns:
            TechCategory
        """
        # タイトルと要約を小文字化
        text = f"{article.title} {article.summary or ''}".lower()

        # キーワードマッチング
        category_scores = {}
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                category_scores[category] = score

        # 最高スコアのカテゴリを返す
        if category_scores:
            return max(category_scores, key=category_scores.get)

        # デフォルト（開発ツール）
        return TechCategory.DEV_TOOL

    def get_stats(self) -> dict:
        """
        変換統計を取得

        Returns:
            統計情報
        """
        return {
            'total_converted': self.stats['total_converted'],
            'by_category': dict(self.stats['by_category']),
            'by_source': dict(self.stats['by_source']),
        }

    def reset_stats(self):
        """統計をリセット"""
        self.stats = {
            'total_converted': 0,
            'by_category': {},
            'by_source': {},
        }
