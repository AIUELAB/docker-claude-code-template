#!/usr/bin/env python3
"""
evaluator.py のユニットテスト
"""

import pytest
from datetime import datetime

from src.tech_auto_adopter.evaluator import TechEvaluator
from src.tech_auto_adopter.models import (
    TechArticle,
    TechCategory,
    TechSource,
)


@pytest.fixture
def evaluator():
    """TechEvaluatorインスタンス"""
    return TechEvaluator()


@pytest.fixture
def sample_article():
    """サンプル記事"""
    return TechArticle(
        title="Test Package - Awesome Tool",
        url="https://github.com/test/awesome-tool",
        source=TechSource.GITHUB,
        category=TechCategory.PYTHON_PACKAGE,
        description="A great testing tool for Python developers",
        tags=["python", "testing", "automation", "mcp"],
        discovered_at=datetime.now(),
        package_name="awesome-tool",
        package_version="1.0.0",
        github_url="https://github.com/test/awesome-tool",
        github_stars=250,
        github_forks=50,
        likes=150,
    )


class TestTechEvaluator:
    """TechEvaluatorのテストクラス"""

    def test_init(self, evaluator):
        """初期化テスト"""
        assert evaluator.stats["evaluations_performed"] == 0
        assert evaluator.stats["high_score_count"] == 0
        assert evaluator.stats["adopted_count"] == 0

    @pytest.mark.asyncio
    async def test_evaluate_basic(self, evaluator, sample_article):
        """基本的な評価テスト"""
        evaluation = await evaluator.evaluate(sample_article)

        assert evaluation.article == sample_article
        assert 0 <= evaluation.popularity_score <= 100
        assert 0 <= evaluation.quality_score <= 100
        assert 0 <= evaluation.security_score <= 100
        assert 0 <= evaluation.compatibility_score <= 100
        assert 0 <= evaluation.total_score <= 100

        # 統計情報が更新される
        assert evaluator.stats["evaluations_performed"] == 1

    @pytest.mark.asyncio
    async def test_evaluate_high_score(self, evaluator, sample_article):
        """高スコア記事の評価"""
        # 高スコアになるように設定
        sample_article.github_stars = 1000
        sample_article.likes = 500
        sample_article.category = TechCategory.MCP_SERVER

        evaluation = await evaluator.evaluate(sample_article)

        # 高スコアのカウント
        assert evaluation.total_score >= 70
        assert evaluator.stats["high_score_count"] == 1

    def test_calculate_popularity_score_with_github_stars(self, evaluator):
        """GitHubスター数による人気度スコア計算"""
        article = TechArticle(
            title="Test",
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            github_stars=500,  # 500スター = 60%ウェイトで100点
            likes=0,
        )

        score = evaluator._calculate_popularity_score(article)
        assert score == 60.0  # 100 * 0.6 = 60

    def test_calculate_popularity_score_with_likes(self, evaluator):
        """いいね数による人気度スコア計算"""
        article = TechArticle(
            title="Test",
            url="https://zenn.dev/test/article",
            source=TechSource.ZENN,
            github_stars=0,
            likes=300,  # 300いいね = 最大スコア
        )

        score = evaluator._calculate_popularity_score(article)
        assert score == 40.0  # likes only = 40% weight

    def test_calculate_popularity_score_combined(self, evaluator):
        """GitHubスターといいねの組み合わせ"""
        article = TechArticle(
            title="Test",
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            github_stars=250,  # 50点 × 0.6 = 30点
            likes=150,  # 50点 × 0.4 = 20点
        )

        score = evaluator._calculate_popularity_score(article)
        assert 45 <= score <= 55  # 合計約50点

    def test_calculate_popularity_score_zero(self, evaluator):
        """スターもいいねもない場合"""
        article = TechArticle(
            title="Test",
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            github_stars=0,
            likes=0,
        )

        score = evaluator._calculate_popularity_score(article)
        assert score == 0.0

    def test_calculate_quality_score_ideal(self, evaluator):
        """理想的な品質スコア"""
        article = TechArticle(
            title="Awesome Tool for Python Testing",  # 適度な長さ
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            description="A comprehensive description of the tool with more than 50 characters",
            tags=["python", "testing", "automation", "ci"],  # 適切なタグ数
            github_forks=100,  # フォーク数
        )

        score = evaluator._calculate_quality_score(article)
        assert score >= 80  # 高品質

    def test_calculate_quality_score_minimal(self, evaluator):
        """最小限の品質スコア"""
        article = TechArticle(
            title="Test",  # 短すぎる
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            description="Short",  # 短い説明
            tags=[],  # タグなし
            github_forks=0,
        )

        score = evaluator._calculate_quality_score(article)
        assert score == 50.0  # ベーススコアのみ

    def test_calculate_quality_score_with_forks(self, evaluator):
        """フォーク数によるボーナス"""
        article = TechArticle(
            title="Test Package",
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            description="Description",
            tags=["test"],
            github_forks=40,  # 40フォーク = 20点ボーナス（最大）
        )

        score = evaluator._calculate_quality_score(article)
        assert score >= 70  # ベース50 + フォーク20

    def test_calculate_security_score_trusted_source(self, evaluator):
        """信頼できるソースからのセキュリティスコア"""
        trusted_urls = [
            "https://zenn.dev/test",
            "https://qiita.com/test",
            "https://github.com/test/repo",
            "https://pypi.org/project/test",
            "https://npmjs.com/package/test",
        ]

        for url in trusted_urls:
            article = TechArticle(
                title="Test",
                url=url,
                source=TechSource.ZENN,
                github_stars=0,
            )

            score = evaluator._calculate_security_score(article)
            assert score >= 90  # 信頼できるソース = 高スコア

    def test_calculate_security_score_with_popular_github(self, evaluator):
        """人気のあるGitHubリポジトリ"""
        article = TechArticle(
            title="Test",
            url="https://github.com/test/repo",
            source=TechSource.GITHUB,
            github_url="https://github.com/test/repo",
            github_stars=150,  # 100スター以上
        )

        score = evaluator._calculate_security_score(article)
        assert score == 100.0  # 最大スコア

    def test_calculate_security_score_unknown_source(self, evaluator):
        """未知のソース"""
        article = TechArticle(
            title="Test",
            url="https://unknown-site.com/article",
            source=TechSource.ZENN,
            github_stars=0,
        )

        score = evaluator._calculate_security_score(article)
        assert score == 80.0  # デフォルトスコア

    def test_calculate_compatibility_score_mcp_server(self, evaluator):
        """MCPサーバーの適合性（最優先）"""
        article = TechArticle(
            title="MCP Server for Testing",
            url="https://github.com/test/mcp-server",
            source=TechSource.GITHUB,
            category=TechCategory.MCP_SERVER,
            tags=["mcp", "server"],
        )

        score = evaluator._calculate_compatibility_score(article)
        assert score == 100.0  # MCPサーバー = 最高優先度

    def test_calculate_compatibility_score_python_package(self, evaluator):
        """Pythonパッケージの適合性"""
        article = TechArticle(
            title="Python Testing Package",
            url="https://github.com/test/package",
            source=TechSource.GITHUB,
            category=TechCategory.PYTHON_PACKAGE,
            tags=["python", "testing"],
        )

        score = evaluator._calculate_compatibility_score(article)
        assert score >= 90  # Python = 高優先度

    def test_calculate_compatibility_score_with_keywords(self, evaluator):
        """関連キーワードによるボーナス"""
        article = TechArticle(
            title="MCP Claude AI Automation Tool",
            url="https://github.com/test/tool",
            source=TechSource.GITHUB,
            category=TechCategory.DEV_TOOL,
            tags=["mcp", "claude", "anthropic", "ai", "automation", "python"],
        )

        score = evaluator._calculate_compatibility_score(article)
        # ベース80 + キーワードボーナス（6キーワード × 3 = 18点）= 98
        assert score >= 95  # 柔軟な評価

    def test_calculate_compatibility_score_no_category(self, evaluator):
        """カテゴリなしの適合性"""
        article = TechArticle(
            title="Test Article",
            url="https://example.com/article",
            source=TechSource.ZENN,
            category=None,
            tags=[],
        )

        score = evaluator._calculate_compatibility_score(article)
        assert score == 50.0  # ベーススコアのみ

    @pytest.mark.asyncio
    async def test_ai_evaluate(self, evaluator, sample_article):
        """AI評価（スタブ実装のテスト）"""
        result = await evaluator._ai_evaluate(sample_article)

        assert "usefulness" in result
        assert "risks" in result
        assert "recommendation" in result

    def test_get_stats(self, evaluator):
        """統計情報の取得"""
        stats = evaluator.get_stats()

        assert "evaluations_performed" in stats
        assert "high_score_count" in stats
        assert "adopted_count" in stats

    @pytest.mark.asyncio
    async def test_multiple_evaluations_stats(self, evaluator):
        """複数評価時の統計情報"""
        articles = [
            TechArticle(
                title=f"MCP Test Package {i}",
                url=f"https://github.com/test/repo{i}",
                source=TechSource.GITHUB,
                github_stars=200 * i,  # より高いスター数
                github_forks=50 * i,
                likes=100 * i,
                category=TechCategory.MCP_SERVER,  # 最高適合性カテゴリ
                tags=["mcp", "python", "ai"],
            )
            for i in range(1, 4)
        ]

        for article in articles:
            await evaluator.evaluate(article)

        stats = evaluator.get_stats()
        assert stats["evaluations_performed"] == 3
        assert stats["high_score_count"] >= 2  # 少なくとも2つは高スコア（i=2,3）

    @pytest.mark.asyncio
    async def test_evaluate_boundary_scores(self, evaluator):
        """境界値スコアのテスト"""
        # 最低スコア記事
        low_article = TechArticle(
            title="T",
            url="https://unknown.com/article",
            source=TechSource.ZENN,
            description="",
            tags=[],
            github_stars=0,
            likes=0,
        )

        low_eval = await evaluator.evaluate(low_article)
        assert 0 <= low_eval.total_score < 70

        # 最高スコア記事
        high_article = TechArticle(
            title="MCP Server for Claude AI Automation",
            url="https://github.com/test/mcp-server",
            source=TechSource.GITHUB,
            category=TechCategory.MCP_SERVER,
            description="A comprehensive MCP server with extensive features",
            tags=["mcp", "claude", "anthropic", "ai", "automation", "python"],
            github_url="https://github.com/test/mcp-server",
            github_stars=1000,
            github_forks=200,
            likes=500,
        )

        high_eval = await evaluator.evaluate(high_article)
        assert high_eval.total_score >= 80
        assert high_eval.should_adopt is True
