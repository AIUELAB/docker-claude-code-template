"""
TechCrawlerの単体テスト
"""

from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.tech_auto_adopter.crawler import TechCrawler
from src.tech_auto_adopter.models import TechArticle, TechCategory, TechSource


class TestTechCrawler:
    """TechCrawlerのテスト"""

    def test_init(self, tmp_path):
        """初期化テスト"""
        cache_dir = tmp_path / "test_cache"
        crawler = TechCrawler(cache_dir=str(cache_dir))

        assert crawler.cache_dir == cache_dir
        assert cache_dir.exists()
        assert crawler.stats["articles_discovered"] == 0
        assert crawler.stats["api_calls"] == 0
        assert crawler.stats["errors"] == 0

    def test_init_default_cache_dir(self):
        """デフォルトキャッシュディレクトリテスト"""
        crawler = TechCrawler()
        assert crawler.cache_dir == Path(".tech_cache")

    def test_get_stats(self):
        """統計情報取得テスト"""
        crawler = TechCrawler()
        crawler.stats["articles_discovered"] = 10
        crawler.stats["api_calls"] = 5

        stats = crawler.get_stats()

        assert stats["articles_discovered"] == 10
        assert stats["api_calls"] == 5
        # コピーが返されることを確認
        stats["articles_discovered"] = 999
        assert crawler.stats["articles_discovered"] == 10

    def test_parse_datetime_valid(self):
        """日時パース（正常）テスト"""
        crawler = TechCrawler()

        # ISO format with Z
        result = crawler._parse_datetime("2025-01-15T10:30:00Z")
        assert result is not None
        assert result.year == 2025
        assert result.month == 1
        assert result.day == 15

        # ISO format with timezone
        result = crawler._parse_datetime("2025-01-15T10:30:00+09:00")
        assert result is not None
        assert result.year == 2025

    def test_parse_datetime_none(self):
        """日時パース（None）テスト"""
        crawler = TechCrawler()
        result = crawler._parse_datetime(None)
        assert result is None

    def test_parse_datetime_invalid(self):
        """日時パース（不正）テスト"""
        crawler = TechCrawler()
        result = crawler._parse_datetime("invalid-date")
        assert result is None

    def test_estimate_category_mcp_server(self):
        """カテゴリ推定（MCPサーバー）テスト"""
        crawler = TechCrawler()

        article = TechArticle(
            title="Building an MCP Server with Python",
            url="https://example.com/mcp",
            source=TechSource.ZENN,
            description="How to create a custom MCP server",
            tags=["mcp", "server", "python"],
        )

        category = crawler._estimate_category(article)
        assert category == TechCategory.MCP_SERVER

    def test_estimate_category_python_package(self):
        """カテゴリ推定（Pythonパッケージ）テスト"""
        crawler = TechCrawler()

        article = TechArticle(
            title="New Python Package on PyPI",
            url="https://example.com/pkg",
            source=TechSource.QIITA,
            description="pip install awesome-package",
            tags=["python", "pypi"],
        )

        category = crawler._estimate_category(article)
        assert category == TechCategory.PYTHON_PACKAGE

    def test_estimate_category_npm_package(self):
        """カテゴリ推定（NPMパッケージ）テスト"""
        crawler = TechCrawler()

        article = TechArticle(
            title="New TypeScript Library",
            url="https://example.com/lib",
            source=TechSource.GITHUB,
            description="yarn add awesome-lib",
            tags=["typescript", "npm"],
        )

        category = crawler._estimate_category(article)
        assert category == TechCategory.NPM_PACKAGE

    def test_estimate_category_tutorial(self):
        """カテゴリ推定（チュートリアル）テスト"""
        crawler = TechCrawler()

        article = TechArticle(
            title="How to Build a FastAPI App",
            url="https://example.com/tutorial",
            source=TechSource.ZENN,
            description="Step-by-step tutorial for beginners",
            tags=["tutorial", "fastapi"],
        )

        category = crawler._estimate_category(article)
        assert category == TechCategory.TUTORIAL

    def test_estimate_category_best_practice(self):
        """カテゴリ推定（ベストプラクティス）テスト"""
        crawler = TechCrawler()

        article = TechArticle(
            title="Python Best Practices 2025",
            url="https://example.com/tips",
            source=TechSource.QIITA,
            description="Tips and best practices for clean code",
            tags=["python", "tips"],
        )

        category = crawler._estimate_category(article)
        assert category == TechCategory.BEST_PRACTICE

    def test_estimate_category_dev_tool(self):
        """カテゴリ推定（開発ツール・デフォルト）テスト"""
        crawler = TechCrawler()

        article = TechArticle(
            title="New Development Tool",
            url="https://example.com/tool",
            source=TechSource.GITHUB,
            description="A useful development tool",
            tags=["tool", "development"],
        )

        category = crawler._estimate_category(article)
        assert category == TechCategory.DEV_TOOL

    @pytest.mark.asyncio
    async def test_crawl_zenn_success(self):
        """Zennクロール（成功）テスト"""
        crawler = TechCrawler()

        mock_response_data = {
            "articles": [
                {
                    "title": "MCP Server Tutorial",
                    "path": "/articles/mcp-tutorial",
                    "emoji": "🚀",
                    "user": {"username": "test_user"},
                    "published_at": "2025-01-15T10:00:00Z",
                    "liked_count": 100,
                    "topics": [{"name": "mcp"}, {"name": "python"}],
                },
                {
                    "title": "Unrelated Article",
                    "path": "/articles/other",
                    "emoji": "📝",
                    "user": {"username": "other_user"},
                    "published_at": "2025-01-14T10:00:00Z",
                    "liked_count": 50,
                    "topics": [{"name": "java"}, {"name": "spring"}],
                },
            ]
        }

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_response_data)
        mock_response.raise_for_status = MagicMock()

        mock_client_instance = AsyncMock()
        mock_client_instance.get = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value = mock_client_instance

            articles = await crawler.crawl_zenn(limit=20)

            # 関連記事のみが返される（MCPに関連）
            assert len(articles) == 1
            assert articles[0].title == "MCP Server Tutorial"
            assert articles[0].source == TechSource.ZENN
            assert articles[0].url == "https://zenn.dev/articles/mcp-tutorial"
            assert articles[0].likes == 100
            assert "mcp" in articles[0].tags
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_zenn_http_error(self):
        """Zennクロール（HTTPエラー）テスト"""
        crawler = TechCrawler()

        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404 Not Found", request=MagicMock(), response=MagicMock()
        )

        mock_client_instance = AsyncMock()
        mock_client_instance.get = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value = mock_client_instance

            articles = await crawler.crawl_zenn()

            assert articles == []

    @pytest.mark.asyncio
    async def test_crawl_qiita_success(self):
        """Qiitaクロール（成功）テスト"""
        crawler = TechCrawler()

        mock_response_data = [
            {
                "title": "Claude AI Integration",
                "url": "https://qiita.com/test/items/123",
                "rendered_body": "This is a test article about Claude AI and MCP integration.",
                "user": {"id": "test_user"},
                "created_at": "2025-01-15T10:00:00+09:00",
                "likes_count": 50,
                "comments_count": 10,
                "tags": [{"name": "Claude"}, {"name": "AI"}],
            }
        ]

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_response_data)
        mock_response.raise_for_status = MagicMock()

        mock_client_instance = AsyncMock()
        mock_client_instance.get = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value = mock_client_instance

            articles = await crawler.crawl_qiita(limit=10)

            assert len(articles) == 1
            assert articles[0].title == "Claude AI Integration"
            assert articles[0].source == TechSource.QIITA
            assert articles[0].likes == 50
            assert articles[0].comments == 10
            assert "Claude" in articles[0].tags
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_qiita_error(self):
        """Qiitaクロール（エラー）テスト"""
        crawler = TechCrawler()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.side_effect = Exception("Network error")

            articles = await crawler.crawl_qiita()

            assert articles == []

    @pytest.mark.asyncio
    async def test_crawl_github_trending_success(self):
        """GitHubトレンドクロール（成功）テスト"""
        crawler = TechCrawler()

        mock_response_data = {
            "items": [
                {
                    "full_name": "awesome/mcp-server",
                    "html_url": "https://github.com/awesome/mcp-server",
                    "description": "An awesome MCP server implementation",
                    "owner": {"login": "awesome"},
                    "stargazers_count": 1000,
                    "forks_count": 50,
                }
            ]
        }

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_response_data)
        mock_response.raise_for_status = MagicMock()

        mock_client_instance = AsyncMock()
        mock_client_instance.get = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value = mock_client_instance

            articles = await crawler.crawl_github_trending(language="python")

            assert len(articles) == 1
            assert articles[0].title == "awesome/mcp-server"
            assert articles[0].source == TechSource.GITHUB
            assert articles[0].github_stars == 1000
            assert articles[0].github_forks == 50
            assert articles[0].category == TechCategory.LIBRARY
            assert "python" in articles[0].tags
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_github_trending_error(self):
        """GitHubトレンドクロール（エラー）テスト"""
        crawler = TechCrawler()

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.side_effect = Exception("API error")

            articles = await crawler.crawl_github_trending()

            assert articles == []

    @pytest.mark.asyncio
    async def test_crawl_all_success(self):
        """全ソースクロール（成功）テスト"""
        crawler = TechCrawler()

        # 各クロールメソッドをモック
        with (
            patch.object(crawler, "crawl_zenn", return_value=[MagicMock(), MagicMock()]),
            patch.object(crawler, "crawl_qiita", return_value=[MagicMock()]),
            patch.object(crawler, "crawl_github_trending", return_value=[MagicMock(), MagicMock(), MagicMock()]),
        ):
            articles = await crawler.crawl_all()

            # 合計6記事
            assert len(articles) == 6
            assert crawler.stats["articles_discovered"] == 6
            assert crawler.stats["errors"] == 0

    @pytest.mark.asyncio
    async def test_crawl_all_with_errors(self):
        """全ソースクロール（一部エラー）テスト"""
        crawler = TechCrawler()

        # Zennは成功、Qiitaは失敗、GitHubは成功
        with (
            patch.object(crawler, "crawl_zenn", return_value=[MagicMock()]),
            patch.object(crawler, "crawl_qiita", side_effect=Exception("API error")),
            patch.object(crawler, "crawl_github_trending", return_value=[MagicMock(), MagicMock()]),
        ):
            articles = await crawler.crawl_all()

            # 成功した分のみカウント
            assert len(articles) == 3
            assert crawler.stats["errors"] == 1

    @pytest.mark.asyncio
    async def test_crawl_zenn_empty_response(self):
        """Zennクロール（空レスポンス）テスト"""
        crawler = TechCrawler()

        mock_response_data = {"articles": []}

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_response_data)
        mock_response.raise_for_status = MagicMock()

        mock_client_instance = AsyncMock()
        mock_client_instance.get = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value = mock_client_instance

            articles = await crawler.crawl_zenn()

            assert articles == []
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_zenn_no_relevant_articles(self):
        """Zennクロール（関連記事なし）テスト"""
        crawler = TechCrawler()

        mock_response_data = {
            "articles": [
                {
                    "title": "Unrelated Article 1",
                    "path": "/articles/other1",
                    "emoji": "📝",
                    "user": {"username": "user1"},
                    "published_at": "2025-01-15T10:00:00Z",
                    "liked_count": 10,
                    "topics": [{"name": "java"}, {"name": "spring"}],
                },
                {
                    "title": "Unrelated Article 2",
                    "path": "/articles/other2",
                    "emoji": "📝",
                    "user": {"username": "user2"},
                    "published_at": "2025-01-14T10:00:00Z",
                    "liked_count": 5,
                    "topics": [{"name": "go"}, {"name": "kubernetes"}],
                },
            ]
        }

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_response_data)
        mock_response.raise_for_status = MagicMock()

        mock_client_instance = AsyncMock()
        mock_client_instance.get = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value = mock_client_instance

            articles = await crawler.crawl_zenn()

            # 関連キーワード（mcp, claude, ai, python, typescript）がないため空
            assert articles == []
