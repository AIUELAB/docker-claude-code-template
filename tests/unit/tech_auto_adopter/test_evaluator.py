#!/usr/bin/env python3
"""
Tech Auto-Adopter Evaluator Unit Tests

技術評価エンジンのユニットテスト
"""

from datetime import datetime
from pathlib import Path

import pytest

from src.tech_auto_adopter.evaluator import TechEvaluator
from src.tech_auto_adopter.models import TechArticle, TechCategory, TechSource


@pytest.fixture
def evaluator():
    """TechEvaluatorインスタンス"""
    return TechEvaluator(project_root="/tmp/test")


@pytest.fixture
def basic_article():
    """基本的な技術記事"""
    return TechArticle(
        title="Test Package",
        url="https://example.com/test",
        source=TechSource.GITHUB,
        category=TechCategory.PYTHON_PACKAGE,
        discovered_at=datetime.now(),
    )


@pytest.fixture
def popular_article():
    """人気の高い技術記事"""
    return TechArticle(
        title="Popular Package with Good Description",
        url="https://github.com/test/popular",
        source=TechSource.GITHUB,
        category=TechCategory.MCP_SERVER,
        package_name="popular-package",
        package_version="2.0.0",
        github_url="https://github.com/test/popular",
        github_stars=1000,
        github_forks=200,
        likes=500,
        description="This is a comprehensive description with more than 50 characters for testing quality score.",
        tags=["mcp", "claude", "ai", "automation", "python"],
        discovered_at=datetime.now(),
    )


class TestTechEvaluatorInit:
    """TechEvaluator初期化テスト"""

    def test_init_default(self):
        """デフォルト初期化"""
        evaluator = TechEvaluator()

        assert evaluator.project_root == Path(".")
        assert evaluator.stats["evaluations_performed"] == 0
        assert evaluator.stats["high_score_count"] == 0
        assert evaluator.stats["adopted_count"] == 0

    def test_init_with_params(self):
        """パラメータ指定初期化"""
        evaluator = TechEvaluator(project_root="/tmp/test")

        assert evaluator.project_root == Path("/tmp/test")


class TestTechEvaluatorEvaluate:
    """TechEvaluator評価テスト"""

    @pytest.mark.asyncio
    async def test_evaluate_basic_article(self, evaluator, basic_article):
        """基本記事の評価テスト"""
        result = await evaluator.evaluate(basic_article)

        assert result.article == basic_article
        assert 0 <= result.popularity_score <= 100
        assert 0 <= result.quality_score <= 100
        assert 0 <= result.security_score <= 100
        assert 0 <= result.compatibility_score <= 100
        assert 0 <= result.total_score <= 100
        assert evaluator.stats["evaluations_performed"] == 1

    @pytest.mark.asyncio
    async def test_evaluate_popular_article(self, evaluator, popular_article):
        """人気記事の評価テスト"""
        result = await evaluator.evaluate(popular_article)

        # 人気の高い記事は高スコアを獲得
        assert result.popularity_score >= 50
        assert result.quality_score >= 70
        assert result.security_score >= 90
        assert result.compatibility_score >= 90
        assert result.total_score >= 70
        assert result.should_adopt is True
        assert evaluator.stats["high_score_count"] == 1

    @pytest.mark.asyncio
    async def test_evaluate_increments_stats(self, evaluator, basic_article):
        """評価実行で統計情報が更新されるテスト"""
        await evaluator.evaluate(basic_article)
        await evaluator.evaluate(basic_article)

        assert evaluator.stats["evaluations_performed"] == 2


class TestPopularityScore:
    """人気度スコア計算テスト"""

    def test_calculate_popularity_score_no_data(self, evaluator, basic_article):
        """データなしの人気度スコア"""
        basic_article.likes = 0
        basic_article.github_stars = 0

        score = evaluator._calculate_popularity_score(basic_article)

        assert score == 0.0

    def test_calculate_popularity_score_likes_only(self, evaluator, basic_article):
        """いいね数のみの人気度スコア"""
        basic_article.likes = 100  # 100いいね = 約13.3点 (100/3*0.4)
        basic_article.github_stars = 0

        score = evaluator._calculate_popularity_score(basic_article)

        assert 10 <= score <= 20

    def test_calculate_popularity_score_stars_only(self, evaluator, basic_article):
        """GitHubスター数のみの人気度スコア"""
        basic_article.likes = 0
        basic_article.github_stars = 100  # 100スター = 12点 (100/5*0.6)

        score = evaluator._calculate_popularity_score(basic_article)

        assert 10 <= score <= 15

    def test_calculate_popularity_score_max_likes(self, evaluator, basic_article):
        """最大いいね数の人気度スコア"""
        basic_article.likes = 1000  # 300以上で最大点
        basic_article.github_stars = 0

        score = evaluator._calculate_popularity_score(basic_article)

        assert score == 40.0  # 100*0.4

    def test_calculate_popularity_score_max_stars(self, evaluator, basic_article):
        """最大スター数の人気度スコア"""
        basic_article.likes = 0
        basic_article.github_stars = 1000  # 500以上で最大点

        score = evaluator._calculate_popularity_score(basic_article)

        assert score == 60.0  # 100*0.6

    def test_calculate_popularity_score_combined(self, evaluator, basic_article):
        """いいね数とスター数の組み合わせ"""
        basic_article.likes = 300  # 40点
        basic_article.github_stars = 500  # 60点

        score = evaluator._calculate_popularity_score(basic_article)

        assert score == 100.0

    def test_calculate_popularity_score_capped_at_100(self, evaluator, basic_article):
        """人気度スコアが100を超えない"""
        basic_article.likes = 10000
        basic_article.github_stars = 10000

        score = evaluator._calculate_popularity_score(basic_article)

        assert score == 100.0


class TestQualityScore:
    """品質スコア計算テスト"""

    def test_calculate_quality_score_minimal(self, evaluator, basic_article):
        """最小限のデータでの品質スコア"""
        basic_article.title = "T"  # 短すぎるタイトル
        basic_article.description = ""
        basic_article.tags = []
        basic_article.github_forks = 0

        score = evaluator._calculate_quality_score(basic_article)

        assert score == 50.0  # ベーススコアのみ

    def test_calculate_quality_score_good_title(self, evaluator, basic_article):
        """適切なタイトル長での品質スコア"""
        basic_article.title = "This is a good title length"  # 10-80文字
        basic_article.description = ""
        basic_article.tags = []

        score = evaluator._calculate_quality_score(basic_article)

        assert score == 60.0  # ベース50 + タイトル10

    def test_calculate_quality_score_good_description(self, evaluator, basic_article):
        """十分な説明文での品質スコア"""
        basic_article.description = "A" * 60  # 50文字以上
        basic_article.tags = []

        score = evaluator._calculate_quality_score(basic_article)

        assert 60 <= score <= 70  # タイトルとdescriptionのボーナス

    def test_calculate_quality_score_good_tags(self, evaluator, basic_article):
        """適切なタグ数での品質スコア"""
        basic_article.tags = ["tag1", "tag2", "tag3"]  # 2-10個
        basic_article.description = ""

        score = evaluator._calculate_quality_score(basic_article)

        assert 60 <= score <= 70  # タイトルとタグのボーナス

    def test_calculate_quality_score_with_forks(self, evaluator, basic_article):
        """フォーク数での品質スコア"""
        basic_article.github_forks = 40  # 20点追加
        basic_article.description = ""
        basic_article.tags = []

        score = evaluator._calculate_quality_score(basic_article)

        assert 70 <= score <= 80  # ベース + タイトル + フォーク

    def test_calculate_quality_score_perfect(self, evaluator, basic_article):
        """完璧な品質スコア"""
        basic_article.title = "Perfect Package Title"
        basic_article.description = "A" * 100
        basic_article.tags = ["tag1", "tag2", "tag3", "tag4", "tag5"]
        basic_article.github_forks = 100

        score = evaluator._calculate_quality_score(basic_article)

        assert score == 100.0

    def test_calculate_quality_score_capped_at_100(self, evaluator, basic_article):
        """品質スコアが100を超えない"""
        basic_article.title = "Perfect Package Title"
        basic_article.description = "A" * 100
        basic_article.tags = ["tag1", "tag2", "tag3"]
        basic_article.github_forks = 10000

        score = evaluator._calculate_quality_score(basic_article)

        assert score == 100.0


class TestSecurityScore:
    """セキュリティスコア計算テスト"""

    def test_calculate_security_score_default(self, evaluator, basic_article):
        """デフォルトのセキュリティスコア"""
        basic_article.url = "https://unknown-site.com/test"
        basic_article.github_url = None
        basic_article.github_stars = 0

        score = evaluator._calculate_security_score(basic_article)

        assert score == 80.0  # デフォルト

    def test_calculate_security_score_trusted_source_zenn(self, evaluator, basic_article):
        """信頼できるソース（Zenn）でのセキュリティスコア"""
        basic_article.url = "https://zenn.dev/test/article"

        score = evaluator._calculate_security_score(basic_article)

        assert score == 90.0  # 80 + 10

    def test_calculate_security_score_trusted_source_qiita(self, evaluator, basic_article):
        """信頼できるソース（Qiita）でのセキュリティスコア"""
        basic_article.url = "https://qiita.com/test/items/123"

        score = evaluator._calculate_security_score(basic_article)

        assert score == 90.0

    def test_calculate_security_score_trusted_source_github(self, evaluator, basic_article):
        """信頼できるソース（GitHub）でのセキュリティスコア"""
        basic_article.url = "https://github.com/test/repo"

        score = evaluator._calculate_security_score(basic_article)

        assert score == 90.0

    def test_calculate_security_score_popular_github_repo(self, evaluator, basic_article):
        """人気のGitHubリポジトリでのセキュリティスコア"""
        basic_article.url = "https://github.com/test/repo"
        basic_article.github_url = "https://github.com/test/repo"
        basic_article.github_stars = 150

        score = evaluator._calculate_security_score(basic_article)

        assert score == 100.0  # 80 + 10 (trusted) + 10 (popular)

    def test_calculate_security_score_capped_at_100(self, evaluator, basic_article):
        """セキュリティスコアが100を超えない"""
        basic_article.url = "https://github.com/test/repo"
        basic_article.github_url = "https://github.com/test/repo"
        basic_article.github_stars = 10000

        score = evaluator._calculate_security_score(basic_article)

        assert score == 100.0


class TestCompatibilityScore:
    """適合性スコア計算テスト"""

    def test_calculate_compatibility_score_no_category(self, evaluator, basic_article):
        """カテゴリなしの適合性スコア"""
        basic_article.category = None
        basic_article.title = "Test"
        basic_article.tags = []

        score = evaluator._calculate_compatibility_score(basic_article)

        assert score == 50.0  # デフォルト

    def test_calculate_compatibility_score_mcp_server(self, evaluator, basic_article):
        """MCPサーバーカテゴリの適合性スコア"""
        basic_article.category = TechCategory.MCP_SERVER
        basic_article.tags = []

        score = evaluator._calculate_compatibility_score(basic_article)

        assert score == 100.0  # 最優先カテゴリ

    def test_calculate_compatibility_score_python_package(self, evaluator, basic_article):
        """Pythonパッケージカテゴリの適合性スコア"""
        basic_article.category = TechCategory.PYTHON_PACKAGE
        basic_article.tags = []

        score = evaluator._calculate_compatibility_score(basic_article)

        assert score == 90.0

    def test_calculate_compatibility_score_with_keywords(self, evaluator, basic_article):
        """関連キーワードでの適合性スコアブースト"""
        basic_article.category = TechCategory.PYTHON_PACKAGE
        basic_article.title = "MCP Claude AI Automation Tool"
        basic_article.tags = ["mcp", "claude", "ai", "automation"]

        score = evaluator._calculate_compatibility_score(basic_article)

        # ベース90 + キーワード6個 * 3 = 108 → 100 (cap)
        assert score == 100.0

    def test_calculate_compatibility_score_keywords_only(self, evaluator, basic_article):
        """キーワードのみでの適合性スコア"""
        basic_article.category = None  # ベース50
        basic_article.title = "AI Python"
        basic_article.tags = ["ai", "python"]

        score = evaluator._calculate_compatibility_score(basic_article)

        assert score == 56.0  # 50 + (2 keywords * 3)

    def test_calculate_compatibility_score_max_keyword_bonus(self, evaluator, basic_article):
        """最大キーワードボーナス"""
        basic_article.category = TechCategory.TUTORIAL  # 70点
        basic_article.title = "MCP Claude Anthropic AI Automation Productivity Python TypeScript"
        basic_article.tags = ["mcp", "claude", "ai"]

        score = evaluator._calculate_compatibility_score(basic_article)

        assert score == 90.0  # 70 + 20 (max keyword bonus)

    def test_calculate_compatibility_score_capped_at_100(self, evaluator, basic_article):
        """適合性スコアが100を超えない"""
        basic_article.category = TechCategory.MCP_SERVER  # 100点
        basic_article.title = "MCP Claude AI"
        basic_article.tags = ["mcp", "ai"]

        score = evaluator._calculate_compatibility_score(basic_article)

        assert score == 100.0


class TestAIEvaluate:
    """AI評価テスト"""

    @pytest.mark.asyncio
    async def test_ai_evaluate_basic(self, evaluator, basic_article, monkeypatch):
        """AI評価の基本テスト"""
        import httpx

        class MockResponse:
            def json(self):
                return {
                    "complexity": {"risk_level": 0.3},
                    "result": "Test evaluation result",
                }

            def raise_for_status(self):
                pass

        class MockClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def post(self, *args, **kwargs):
                return MockResponse()

        monkeypatch.setattr("httpx.AsyncClient", MockClient)
        result = await evaluator._ai_evaluate(basic_article)

        assert isinstance(result, dict)
        assert "usefulness" in result
        assert "risks" in result
        assert "recommendation" in result
        assert "confidence" in result

    @pytest.mark.asyncio
    async def test_ai_evaluate_updates_stats_on_success(self, evaluator, basic_article, monkeypatch):
        """AI評価成功時に統計情報が更新される"""
        import httpx

        class MockResponse:
            def json(self):
                return {
                    "complexity": {"risk_level": 0.3},
                    "result": "Test evaluation result",
                }

            def raise_for_status(self):
                pass

        class MockClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def post(self, *args, **kwargs):
                return MockResponse()

        monkeypatch.setattr("httpx.AsyncClient", MockClient)
        initial_ai_evaluations = evaluator.stats.get("ai_evaluations", 0)

        result = await evaluator._ai_evaluate(basic_article)

        assert evaluator.stats["ai_evaluations"] == initial_ai_evaluations + 1
        assert evaluator.stats.get("ai_errors", 0) == 0

    @pytest.mark.asyncio
    async def test_ai_evaluate_handles_http_error(self, evaluator, basic_article, monkeypatch):
        """HTTPエラー時のエラーハンドリング"""
        import httpx

        class MockClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def post(self, *args, **kwargs):
                raise httpx.HTTPStatusError("500 Server Error", request=None, response=None)

        monkeypatch.setattr("httpx.AsyncClient", MockClient)

        result = await evaluator._ai_evaluate(basic_article)

        # エラー時はフォールバック値を返す
        assert result["usefulness"] == "unknown"
        assert "AI評価エラー" in result["risks"]
        assert "error" in result
        assert evaluator.stats.get("ai_errors", 0) >= 1

    @pytest.mark.asyncio
    async def test_ai_evaluate_handles_timeout(self, evaluator, basic_article, monkeypatch):
        """タイムアウト時のエラーハンドリング"""
        import httpx

        class MockClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def post(self, *args, **kwargs):
                raise httpx.TimeoutException("Request timeout")

        monkeypatch.setattr("httpx.AsyncClient", MockClient)

        result = await evaluator._ai_evaluate(basic_article)

        assert result["usefulness"] == "unknown"
        assert "error" in result

    def test_build_evaluation_prompt(self, evaluator, basic_article):
        """評価プロンプト構築テスト"""
        prompt = evaluator._build_evaluation_prompt(basic_article)

        assert basic_article.title in prompt
        assert basic_article.url in prompt
        assert basic_article.category.value in prompt
        assert "有用性" in prompt
        assert "リスク" in prompt
        assert "推奨度" in prompt

    def test_build_evaluation_prompt_with_description(self, evaluator, basic_article):
        """説明付き評価プロンプト構築"""
        basic_article.description = "Test description"
        prompt = evaluator._build_evaluation_prompt(basic_article)

        assert "Test description" in prompt

    def test_build_evaluation_prompt_with_tags(self, evaluator, basic_article):
        """タグ付き評価プロンプト構築"""
        basic_article.tags = ["tag1", "tag2", "tag3"]
        prompt = evaluator._build_evaluation_prompt(basic_article)

        assert "tag1" in prompt
        assert "tag2" in prompt

    def test_parse_ai_response_default(self, evaluator):
        """AI応答解析（デフォルト値）"""
        analysis = {}
        result = evaluator._parse_ai_response(analysis)

        assert result["usefulness"] == "medium"
        assert result["risks"] == []
        assert result["confidence"] == 0.0

    def test_parse_ai_response_low_risk(self, evaluator):
        """AI応答解析（低リスク）"""
        analysis = {
            "complexity": {"risk_level": 0.2, "cyclomatic_complexity": 5},
            "result": "Low risk assessment",
        }
        result = evaluator._parse_ai_response(analysis)

        assert result["usefulness"] == "high"
        assert result["confidence"] == 0.8
        assert result["recommendation"] == "Low risk assessment"

    def test_parse_ai_response_medium_risk(self, evaluator):
        """AI応答解析（中リスク）"""
        analysis = {
            "complexity": {"risk_level": 0.5},
            "result": "Medium risk assessment",
        }
        result = evaluator._parse_ai_response(analysis)

        assert result["usefulness"] == "medium"
        assert result["confidence"] == 0.6

    def test_parse_ai_response_high_risk(self, evaluator):
        """AI応答解析（高リスク）"""
        analysis = {
            "complexity": {"risk_level": 0.8},
            "result": "High risk assessment",
        }
        result = evaluator._parse_ai_response(analysis)

        assert result["usefulness"] == "low"
        assert result["confidence"] == 0.4
        assert "High complexity risk detected" in result["risks"]


class TestGetStats:
    """統計情報取得テスト"""

    def test_get_stats_initial(self, evaluator):
        """初期状態の統計情報"""
        stats = evaluator.get_stats()

        assert stats["evaluations_performed"] == 0
        assert stats["high_score_count"] == 0
        assert stats["adopted_count"] == 0

    @pytest.mark.asyncio
    async def test_get_stats_after_evaluations(self, evaluator, basic_article, popular_article):
        """評価実行後の統計情報"""
        await evaluator.evaluate(basic_article)
        await evaluator.evaluate(popular_article)

        stats = evaluator.get_stats()

        assert stats["evaluations_performed"] == 2
        assert stats["high_score_count"] >= 1  # popular_articleは高スコア
