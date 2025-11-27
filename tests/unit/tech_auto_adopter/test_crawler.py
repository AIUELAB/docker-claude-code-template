#!/usr/bin/env python3
"""
Tech Auto-Adopter Crawler Unit Tests

技術情報収集エンジンのユニットテスト
"""

from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.tech_auto_adopter.crawler import TechCrawler
from src.tech_auto_adopter.models import TechArticle, TechCategory, TechSource


@pytest.fixture
def crawler(tmp_path):
    """TechCrawlerインスタンス"""
    return TechCrawler(cache_dir=str(tmp_path / "cache"))


@pytest.fixture
def mock_zenn_response():
    """モックZenn APIレスポンス"""
    return {
        "articles": [
            {
                "title": "MCP Server入門",
                "path": "/articles/mcp-intro",
                "emoji": "🚀",
                "topics": [{"name": "mcp"}, {"name": "python"}],
                "user": {"username": "testuser"},
                "published_at": "2025-01-15T10:00:00Z",
                "liked_count": 100,
            },
            {
                "title": "Claude AI活用術",
                "path": "/articles/claude-tips",
                "emoji": "🤖",
                "topics": [{"name": "claude"}, {"name": "ai"}],
                "user": {"username": "aiuser"},
                "published_at": "2025-01-14T15:00:00Z",
                "liked_count": 50,
            },
            {
                "title": "非関連記事",
                "path": "/articles/other",
                "emoji": "📝",
                "topics": [{"name": "other"}],
                "user": {"username": "other"},
                "published_at": "2025-01-13T10:00:00Z",
                "liked_count": 10,
            },
        ]
    }


@pytest.fixture
def mock_qiita_response():
    """モックQiita APIレスポンス"""
    return [
        {
            "title": "MCPサーバー構築ガイド",
            "url": "https://qiita.com/test/items/1",
            "rendered_body": "<p>MCPサーバーの構築方法を解説します...</p>",
            "user": {"id": "testuser"},
            "created_at": "2025-01-15T10:00:00+09:00",
            "likes_count": 80,
            "comments_count": 5,
            "tags": [{"name": "MCP"}, {"name": "Python"}],
        },
        {
            "title": "Claude Code活用法",
            "url": "https://qiita.com/test/items/2",
            "rendered_body": "<p>Claude Codeの使い方...</p>",
            "user": {"id": "aiuser"},
            "created_at": "2025-01-14T12:00:00+09:00",
            "likes_count": 60,
            "comments_count": 3,
            "tags": [{"name": "Claude"}, {"name": "AI"}],
        },
    ]


@pytest.fixture
def mock_github_response():
    """モックGitHub APIレスポンス"""
    return {
        "items": [
            {
                "full_name": "test/mcp-server",
                "html_url": "https://github.com/test/mcp-server",
                "description": "A powerful MCP server implementation",
                "owner": {"login": "test"},
                "stargazers_count": 500,
                "forks_count": 50,
            },
            {
                "full_name": "user/claude-tool",
                "html_url": "https://github.com/user/claude-tool",
                "description": "Claude AI integration tool",
                "owner": {"login": "user"},
                "stargazers_count": 300,
                "forks_count": 30,
            },
        ]
    }


class TestTechCrawlerInit:
    """TechCrawler初期化テスト"""

    def test_init_default(self, tmp_path):
        """デフォルト初期化"""
        crawler = TechCrawler(cache_dir=str(tmp_path / "cache"))

        assert crawler.cache_dir == tmp_path / "cache"
        assert crawler.cache_dir.exists()
        assert crawler.stats["articles_discovered"] == 0
        assert crawler.stats["articles_cached"] == 0
        assert crawler.stats["api_calls"] == 0
        assert crawler.stats["errors"] == 0

    def test_init_existing_cache_dir(self, tmp_path):
        """既存キャッシュディレクトリの初期化"""
        cache_dir = tmp_path / "existing_cache"
        cache_dir.mkdir()

        crawler = TechCrawler(cache_dir=str(cache_dir))

        assert crawler.cache_dir.exists()


class TestCrawlAll:
    """crawl_all統合テスト"""

    @pytest.mark.asyncio
    async def test_crawl_all_success(self, crawler):
        """全ソースからの情報収集成功"""
        with patch.object(crawler, "crawl_zenn", new_callable=AsyncMock) as mock_zenn, \
             patch.object(crawler, "crawl_qiita", new_callable=AsyncMock) as mock_qiita, \
             patch.object(crawler, "crawl_github_trending", new_callable=AsyncMock) as mock_github:

            # モックデータ
            zenn_articles = [
                TechArticle(
                    title="Zenn Article",
                    url="https://zenn.dev/test",
                    source=TechSource.ZENN,
                )
            ]
            qiita_articles = [
                TechArticle(
                    title="Qiita Article",
                    url="https://qiita.com/test",
                    source=TechSource.QIITA,
                )
            ]
            github_articles = [
                TechArticle(
                    title="GitHub Repo",
                    url="https://github.com/test/repo",
                    source=TechSource.GITHUB,
                )
            ]

            mock_zenn.return_value = zenn_articles
            mock_qiita.return_value = qiita_articles
            mock_github.return_value = github_articles

            result = await crawler.crawl_all()

            assert len(result) == 3
            assert crawler.stats["articles_discovered"] == 3
            assert crawler.stats["errors"] == 0

    @pytest.mark.asyncio
    async def test_crawl_all_with_errors(self, crawler):
        """エラーハンドリングテスト"""
        with patch.object(crawler, "crawl_zenn", new_callable=AsyncMock) as mock_zenn, \
             patch.object(crawler, "crawl_qiita", new_callable=AsyncMock) as mock_qiita, \
             patch.object(crawler, "crawl_github_trending", new_callable=AsyncMock) as mock_github:

            # 1つ成功、2つ失敗
            mock_zenn.return_value = [
                TechArticle(
                    title="Success",
                    url="https://zenn.dev/test",
                    source=TechSource.ZENN,
                )
            ]
            mock_qiita.side_effect = Exception("API Error")
            mock_github.side_effect = Exception("Network Error")

            result = await crawler.crawl_all()

            assert len(result) == 1
            assert crawler.stats["articles_discovered"] == 1
            assert crawler.stats["errors"] == 2


class TestCrawlZenn:
    """Zennクロール テスト"""

    @pytest.mark.asyncio
    async def test_crawl_zenn_success(self, crawler, mock_zenn_response):
        """Zenn記事取得成功"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_zenn_response
            mock_response.raise_for_status = MagicMock()

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            articles = await crawler.crawl_zenn(limit=20)

            # 関連記事のみ取得（3記事中2記事）
            assert len(articles) == 2
            assert articles[0].title == "MCP Server入門"
            assert articles[0].source == TechSource.ZENN
            assert articles[0].likes == 100
            assert "mcp" in articles[0].tags
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_zenn_network_error(self, crawler):
        """Zenn取得時のネットワークエラー"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.RequestError("Connection failed")
            )

            articles = await crawler.crawl_zenn()

            assert len(articles) == 0

    @pytest.mark.asyncio
    async def test_crawl_zenn_empty_response(self, crawler):
        """Zenn空レスポンス"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {"articles": []}
            mock_response.raise_for_status = MagicMock()

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            articles = await crawler.crawl_zenn()

            assert len(articles) == 0


class TestCrawlQiita:
    """Qiitaクロール テスト"""

    @pytest.mark.asyncio
    async def test_crawl_qiita_success(self, crawler, mock_qiita_response):
        """Qiita記事取得成功"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_qiita_response
            mock_response.raise_for_status = MagicMock()

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            articles = await crawler.crawl_qiita(limit=20)

            assert len(articles) == 2
            assert articles[0].title == "MCPサーバー構築ガイド"
            assert articles[0].source == TechSource.QIITA
            assert articles[0].likes == 80
            assert articles[0].comments == 5
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_qiita_network_error(self, crawler):
        """Qiita取得時のネットワークエラー"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.RequestError("Connection failed")
            )

            articles = await crawler.crawl_qiita()

            assert len(articles) == 0


class TestCrawlGitHub:
    """GitHubクロール テスト"""

    @pytest.mark.asyncio
    async def test_crawl_github_success(self, crawler, mock_github_response):
        """GitHubリポジトリ取得成功"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_github_response
            mock_response.raise_for_status = MagicMock()

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            articles = await crawler.crawl_github_trending(language="python")

            assert len(articles) == 2
            assert articles[0].title == "test/mcp-server"
            assert articles[0].source == TechSource.GITHUB
            assert articles[0].github_stars == 500
            assert articles[0].github_forks == 50
            assert articles[0].category == TechCategory.LIBRARY
            assert crawler.stats["api_calls"] == 1

    @pytest.mark.asyncio
    async def test_crawl_github_network_error(self, crawler):
        """GitHub取得時のネットワークエラー"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.RequestError("Connection failed")
            )

            articles = await crawler.crawl_github_trending()

            assert len(articles) == 0


class TestEstimateCategory:
    """カテゴリ推定テスト"""

    def test_estimate_mcp_server(self, crawler):
        """MCPサーバーカテゴリ推定"""
        article = TechArticle(
            title="Building MCP Server",
            url="https://example.com",
            source=TechSource.GITHUB,
            description="How to build an MCP server",
            tags=["mcp", "server"],
        )

        category = crawler._estimate_category(article)

        assert category == TechCategory.MCP_SERVER

    def test_estimate_python_package(self, crawler):
        """Pythonパッケージカテゴリ推定"""
        article = TechArticle(
            title="New PyPI Package",
            url="https://example.com",
            source=TechSource.GITHUB,
            description="Install with pip install my-package",
            tags=["python", "pypi"],
        )

        category = crawler._estimate_category(article)

        assert category == TechCategory.PYTHON_PACKAGE

    def test_estimate_npm_package(self, crawler):
        """NPMパッケージカテゴリ推定"""
        article = TechArticle(
            title="TypeScript Library",
            url="https://example.com",
            source=TechSource.GITHUB,
            description="Install with yarn add my-lib",
            tags=["typescript", "npm"],
        )

        category = crawler._estimate_category(article)

        assert category == TechCategory.NPM_PACKAGE

    def test_estimate_tutorial(self, crawler):
        """チュートリアルカテゴリ推定"""
        article = TechArticle(
            title="Tutorial: How to use MCP",
            url="https://example.com",
            source=TechSource.ZENN,
            description="Step by step tutorial",
            tags=["tutorial"],
        )

        category = crawler._estimate_category(article)

        assert category == TechCategory.TUTORIAL

    def test_estimate_best_practice(self, crawler):
        """ベストプラクティスカテゴリ推定"""
        article = TechArticle(
            title="Best Practices for MCP",
            url="https://example.com",
            source=TechSource.QIITA,
            description="Tips and best practices",
            tags=["tips"],
        )

        category = crawler._estimate_category(article)

        assert category == TechCategory.BEST_PRACTICE

    def test_estimate_default(self, crawler):
        """デフォルトカテゴリ推定"""
        article = TechArticle(
            title="Generic Article",
            url="https://example.com",
            source=TechSource.GITHUB,
            description="Some description",
            tags=["other"],
        )

        category = crawler._estimate_category(article)

        assert category == TechCategory.DEV_TOOL


class TestParseDatetime:
    """日時パーステスト"""

    def test_parse_datetime_iso_format(self, crawler):
        """ISO形式の日時パース"""
        result = crawler._parse_datetime("2025-01-15T10:00:00Z")

        assert result is not None
        assert result.year == 2025
        assert result.month == 1
        assert result.day == 15

    def test_parse_datetime_with_timezone(self, crawler):
        """タイムゾーン付き日時パース"""
        result = crawler._parse_datetime("2025-01-15T10:00:00+09:00")

        assert result is not None
        assert result.year == 2025

    def test_parse_datetime_none(self, crawler):
        """None入力"""
        result = crawler._parse_datetime(None)

        assert result is None

    def test_parse_datetime_invalid_format(self, crawler):
        """無効な形式"""
        result = crawler._parse_datetime("invalid-date")

        assert result is None


class TestGetStats:
    """統計情報取得テスト"""

    def test_get_stats_initial(self, crawler):
        """初期状態の統計情報"""
        stats = crawler.get_stats()

        assert stats["articles_discovered"] == 0
        assert stats["articles_cached"] == 0
        assert stats["api_calls"] == 0
        assert stats["errors"] == 0

    @pytest.mark.asyncio
    async def test_get_stats_after_crawl(self, crawler, mock_zenn_response):
        """クロール後の統計情報"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_zenn_response
            mock_response.raise_for_status = MagicMock()

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            await crawler.crawl_zenn()

            stats = crawler.get_stats()

            assert stats["api_calls"] == 1
