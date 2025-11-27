#!/usr/bin/env python3
"""
YouTube to TechArticle Converter

YouTube動画情報をTechArticleモデルに変換する変換レイヤー
"""

import logging
from datetime import datetime
from typing import Any

from ..models import TechArticle, TechCategory, TechSource

logger = logging.getLogger(__name__)


class YouTubeToArticleConverter:
    """YouTube動画情報をTechArticleに変換"""

    # カテゴリマッピング
    CATEGORY_MAPPING = {
        "web_dev": TechCategory.DEV_TOOL,
        "general_tech": TechCategory.DEV_TOOL,
        "tutorial": TechCategory.TUTORIAL,
        "python": TechCategory.PYTHON_PACKAGE,
        "javascript": TechCategory.NPM_PACKAGE,
        "mcp": TechCategory.MCP_SERVER,
        "claude_tips": TechCategory.BEST_PRACTICE,
        "best_practices": TechCategory.BEST_PRACTICE,
    }

    @classmethod
    def convert(cls, youtube_discovery: dict[str, Any]) -> TechArticle:
        """
        YouTube動画情報をTechArticleに変換

        Args:
            youtube_discovery: YouTubeMonitor.check_all_channels()からの発見データ

        Returns:
            TechArticle

        Example:
            >>> discovery = {
            ...     "type": "youtube",
            ...     "video_id": "dQw4w9WgXcQ",
            ...     "title": "Learn Python in 10 minutes",
            ...     "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            ...     "description": "A quick intro to Python...",
            ...     "transcript": "Hello everyone, today...",
            ...     "channel": "Fireship",
            ...     "category": "tutorial",
            ...     "tags": ["python", "tutorial", "beginner"],
            ...     "thumbnail": "https://...",
            ...     "published_at": "2025-10-29T00:00:00Z",
            ... }
            >>> article = YouTubeToArticleConverter.convert(discovery)
            >>> article.source == TechSource.YOUTUBE
            True
        """
        # カテゴリマッピング
        youtube_category = youtube_discovery.get("category", "general_tech")
        tech_category = cls.CATEGORY_MAPPING.get(
            youtube_category, TechCategory.TUTORIAL
        )

        # タグからカテゴリを推測（より正確に）
        tags = youtube_discovery.get("tags", [])
        if "mcp" in tags:
            tech_category = TechCategory.MCP_SERVER
        elif "python" in tags and youtube_category != "tutorial":
            tech_category = TechCategory.PYTHON_PACKAGE
        elif any(tag in tags for tag in ["javascript", "typescript", "react", "vue"]):
            tech_category = TechCategory.NPM_PACKAGE

        # published_at を datetime に変換
        published_at_str = youtube_discovery.get("published_at")
        published_at = None
        if published_at_str:
            try:
                # ISO 8601形式をパース（Zで終わる場合も対応）
                published_at = datetime.fromisoformat(
                    published_at_str.replace("Z", "+00:00")
                )
            except (ValueError, AttributeError) as e:
                logger.warning(f"⚠️  Failed to parse published_at: {e}")

        # トランスクリプトをcontentとして使用
        content = youtube_discovery.get("transcript", "") or youtube_discovery.get(
            "description", ""
        )

        # TechArticle作成
        article = TechArticle(
            title=youtube_discovery["title"],
            url=youtube_discovery["url"],
            source=TechSource.YOUTUBE,
            category=tech_category,
            description=youtube_discovery.get("description", "")[:500],
            author=youtube_discovery.get("channel", "Unknown"),
            published_at=published_at,
            content=content[:2000],  # 最初の2000文字
            tags=tags,
            # YouTube特有のメトリクス（将来的にviews/likes APIで取得可能）
            likes=0,
            views=0,
            comments=0,
        )

        logger.debug(
            f"✅ Converted YouTube video '{article.title}' to TechArticle "
            f"(category: {article.category})"
        )

        return article

    @classmethod
    def convert_batch(
        cls, youtube_discoveries: list[dict[str, Any]]
    ) -> list[TechArticle]:
        """
        複数のYouTube動画情報をバッチ変換

        Args:
            youtube_discoveries: YouTubeMonitorからの発見データリスト

        Returns:
            TechArticleリスト
        """
        articles = []
        for discovery in youtube_discoveries:
            try:
                article = cls.convert(discovery)
                articles.append(article)
            except Exception as e:
                logger.error(
                    f"❌ Failed to convert YouTube video "
                    f"'{discovery.get('title', 'Unknown')}': {e}"
                )

        logger.info(f"✅ Converted {len(articles)}/{len(youtube_discoveries)} videos")
        return articles


# 便利関数
def youtube_to_article(youtube_discovery: dict[str, Any]) -> TechArticle:
    """
    YouTube動画情報をTechArticleに変換（ショートカット関数）

    Args:
        youtube_discovery: YouTubeMonitor.check_all_channels()からの発見データ

    Returns:
        TechArticle
    """
    return YouTubeToArticleConverter.convert(youtube_discovery)


def youtube_to_articles(
    youtube_discoveries: list[dict[str, Any]],
) -> list[TechArticle]:
    """
    複数のYouTube動画情報をバッチ変換（ショートカット関数）

    Args:
        youtube_discoveries: YouTubeMonitorからの発見データリスト

    Returns:
        TechArticleリスト
    """
    return YouTubeToArticleConverter.convert_batch(youtube_discoveries)
