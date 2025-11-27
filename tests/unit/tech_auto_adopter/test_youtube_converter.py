#!/usr/bin/env python3
"""
YouTubeToArticleConverter 単体テスト
"""

import pytest
from datetime import datetime

from src.tech_auto_adopter.discovery.youtube_to_article import (
    YouTubeToArticleConverter,
    youtube_to_article,
    youtube_to_articles,
)
from src.tech_auto_adopter.models import TechArticle, TechCategory, TechSource


class TestYouTubeToArticleConverter:
    """YouTubeToArticleConverter テストクラス"""

    @pytest.fixture
    def sample_youtube_discovery(self):
        """サンプルYouTube発見データ"""
        return {
            "type": "youtube",
            "video_id": "dQw4w9WgXcQ",
            "title": "Learn Python in 10 minutes - Complete Tutorial",
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "description": "A comprehensive Python tutorial for beginners. Learn the basics of Python programming...",
            "transcript": "Hello everyone, today we're going to learn Python programming. Python is a powerful language...",
            "channel": "Fireship",
            "category": "tutorial",
            "tags": ["python", "tutorial", "programming", "beginner"],
            "thumbnail": "https://i.ytimg.com/vi/dQw4w9WgXcQ/maxresdefault.jpg",
            "published_at": "2025-10-29T00:00:00Z",
            "discovered_at": "2025-10-29T06:00:00Z",
            "source": "youtube:Fireship",
        }

    def test_convert_basic(self, sample_youtube_discovery):
        """基本的な変換テスト"""
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)

        assert isinstance(article, TechArticle)
        assert article.title == sample_youtube_discovery["title"]
        assert article.url == sample_youtube_discovery["url"]
        assert article.source == TechSource.YOUTUBE
        assert article.category == TechCategory.TUTORIAL
        assert article.author == "Fireship"
        assert len(article.tags) == 4

    def test_convert_category_mapping_tutorial(self, sample_youtube_discovery):
        """カテゴリマッピング（tutorial）テスト"""
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.category == TechCategory.TUTORIAL

    def test_convert_category_mapping_mcp(self, sample_youtube_discovery):
        """カテゴリマッピング（MCP）テスト"""
        sample_youtube_discovery["tags"] = ["mcp", "claude", "ai"]
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.category == TechCategory.MCP_SERVER

    def test_convert_category_mapping_python_package(self, sample_youtube_discovery):
        """カテゴリマッピング（Python Package）テスト"""
        sample_youtube_discovery["category"] = "python"
        sample_youtube_discovery["tags"] = ["python", "package", "pip"]
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.category == TechCategory.PYTHON_PACKAGE

    def test_convert_category_mapping_npm_package(self, sample_youtube_discovery):
        """カテゴリマッピング（NPM Package）テスト"""
        sample_youtube_discovery["tags"] = ["javascript", "react", "npm"]
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.category == TechCategory.NPM_PACKAGE

    def test_convert_published_at_parsing(self, sample_youtube_discovery):
        """published_atのパーステスト"""
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.published_at is not None
        assert isinstance(article.published_at, datetime)

    def test_convert_published_at_invalid(self, sample_youtube_discovery):
        """published_atが不正な場合のテスト"""
        sample_youtube_discovery["published_at"] = "invalid-date"
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.published_at is None  # パース失敗時はNone

    def test_convert_content_from_transcript(self, sample_youtube_discovery):
        """トランスクリプトからcontentを生成"""
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.content.startswith("Hello everyone")
        assert len(article.content) <= 2000  # 最大2000文字に制限

    def test_convert_content_from_description_when_no_transcript(
        self, sample_youtube_discovery
    ):
        """トランスクリプトがない場合はdescriptionを使用"""
        sample_youtube_discovery["transcript"] = None
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.content.startswith("A comprehensive")

    def test_convert_description_truncation(self, sample_youtube_discovery):
        """説明が500文字に制限されることを確認"""
        sample_youtube_discovery["description"] = "A" * 1000
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert len(article.description) == 500

    def test_convert_batch_success(self, sample_youtube_discovery):
        """バッチ変換成功テスト"""
        discoveries = [sample_youtube_discovery] * 3
        articles = YouTubeToArticleConverter.convert_batch(discoveries)

        assert len(articles) == 3
        assert all(isinstance(article, TechArticle) for article in articles)
        assert all(article.source == TechSource.YOUTUBE for article in articles)

    def test_convert_batch_with_errors(self, sample_youtube_discovery):
        """バッチ変換でエラーが発生した場合のテスト"""
        discoveries = [
            sample_youtube_discovery,
            {"invalid": "data"},  # 不正なデータ
            sample_youtube_discovery,
        ]
        articles = YouTubeToArticleConverter.convert_batch(discoveries)

        # 不正なデータはスキップされ、有効なデータのみ変換される
        assert len(articles) == 2
        assert all(isinstance(article, TechArticle) for article in articles)

    def test_youtube_to_article_shortcut(self, sample_youtube_discovery):
        """ショートカット関数のテスト"""
        article = youtube_to_article(sample_youtube_discovery)
        assert isinstance(article, TechArticle)
        assert article.source == TechSource.YOUTUBE

    def test_youtube_to_articles_shortcut(self, sample_youtube_discovery):
        """バッチ変換ショートカット関数のテスト"""
        discoveries = [sample_youtube_discovery] * 2
        articles = youtube_to_articles(discoveries)
        assert len(articles) == 2
        assert all(isinstance(article, TechArticle) for article in articles)

    def test_convert_empty_tags(self, sample_youtube_discovery):
        """タグが空の場合のテスト"""
        sample_youtube_discovery["tags"] = []
        article = YouTubeToArticleConverter.convert(sample_youtube_discovery)
        assert article.tags == []
        assert isinstance(article.category, TechCategory)  # カテゴリは割り当てられる

    def test_convert_missing_optional_fields(self):
        """オプションフィールドが欠落している場合のテスト"""
        minimal_discovery = {
            "title": "Test Video",
            "url": "https://www.youtube.com/watch?v=test123",
            "channel": "Test Channel",
        }
        article = YouTubeToArticleConverter.convert(minimal_discovery)

        assert isinstance(article, TechArticle)
        assert article.title == "Test Video"
        assert article.description == ""  # デフォルト値
        assert article.content == ""  # transcript/descriptionがない場合
        assert article.tags == []  # デフォルト値
