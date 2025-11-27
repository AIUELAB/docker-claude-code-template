#!/usr/bin/env python3
"""
Tech Auto-Adopter Doc Generator Unit Tests

ドキュメント自動生成エンジンのユニットテスト
"""

from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from src.tech_auto_adopter.doc_generator import DocGenerator
from src.tech_auto_adopter.models import (
    TechArticle,
    TechCategory,
    TechEvaluation,
    TechSource,
)
from src.tech_auto_adopter.tests.compatibility import CompatibilityResult
from src.tech_auto_adopter.tests.performance import PerformanceMetrics
from src.tech_auto_adopter.tests.sandbox import TestResult
from src.tech_auto_adopter.tests.test_runner import ComprehensiveTestResult


@pytest.fixture
def mock_evaluation():
    """モック評価結果"""
    article = TechArticle(
        title="Test Package",
        url="https://example.com/test",
        source=TechSource.GITHUB,
        category=TechCategory.PYTHON_PACKAGE,
        package_name="test-package",
        package_version="1.0.0",
        github_url="https://github.com/test/package",
        github_stars=1500,
        github_forks=200,
        description="A test package for testing",
        discovered_at=datetime.now(),
    )

    return TechEvaluation(
        article=article,
        popularity_score=85.0,
        quality_score=90.0,
        security_score=95.0,
        compatibility_score=88.0,
        ai_recommendation="Recommended for adoption",
    )


@pytest.fixture
def mock_test_results():
    """モックテスト結果"""
    return ComprehensiveTestResult(
        package_name="test-package",
        package_version="1.0.0",
        sandbox_result=TestResult(
            success=True,
            message="Installation successful",
            duration=5.2,
        ),
        compatibility_result=CompatibilityResult(
            compatible=True,
            message="No conflicts detected",
            conflicts=[],
            warnings=[],
            dependencies_resolved={},
        ),
        performance_metrics=PerformanceMetrics(
            import_time=0.015,
            memory_usage=12.5,
            package_size=2.3,
            startup_overhead=0.02,
        ),
        all_tests_passed=True,
        adoption_recommended=True,
        failure_reasons=[],
        tested_at=datetime.now(),
        total_duration=10.5,
    )


class TestDocGeneratorInit:
    """DocGenerator初期化テスト"""

    def test_init_default(self):
        """デフォルト初期化"""
        doc_gen = DocGenerator()

        assert doc_gen.project_root == Path(".")
        assert doc_gen.stats["docs_generated"] == 0
        assert doc_gen.stats["examples_generated"] == 0
        assert doc_gen.stats["api_calls"] == 0

    def test_init_with_params(self):
        """パラメータ指定初期化"""
        doc_gen = DocGenerator(
            project_root="/tmp/test",
            anthropic_api_key="test_key",
        )

        assert doc_gen.project_root == Path("/tmp/test")
        assert doc_gen.api_key == "test_key"

    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "env_key"})
    def test_init_with_env_key(self):
        """環境変数からAPIキー取得"""
        doc_gen = DocGenerator()

        assert doc_gen.api_key == "env_key"


class TestDocGeneratorMethods:
    """DocGeneratorメソッドテスト"""

    @pytest.mark.asyncio
    async def test_generate_complete_docs_success(self, mock_evaluation, mock_test_results):
        """完全ドキュメント生成成功テスト"""
        doc_gen = DocGenerator(anthropic_api_key="test_key")

        with patch.object(
            doc_gen, "_generate_usage_example", new_callable=AsyncMock
        ) as mock_example:
            mock_example.return_value = "```python\nimport test_package\n```"

            result = await doc_gen.generate_complete_docs(mock_evaluation, mock_test_results)

            assert "# test-package - 技術導入ドキュメント" in result
            assert "Tech Auto-Adopter により自動生成" in result
            assert "test-package" in result
            assert doc_gen.stats["docs_generated"] == 1

    @pytest.mark.asyncio
    async def test_generate_complete_docs_failure(self, mock_evaluation, mock_test_results):
        """完全ドキュメント生成失敗テスト"""
        doc_gen = DocGenerator()

        with patch.object(
            doc_gen, "_generate_usage_example", new_callable=AsyncMock
        ) as mock_example:
            mock_example.side_effect = Exception("API Error")

            result = await doc_gen.generate_complete_docs(mock_evaluation, mock_test_results)

            # フォールバックドキュメントが返される
            assert "# test-package - 技術導入ドキュメント" in result
            assert doc_gen.stats["docs_generated"] == 0

    @pytest.mark.asyncio
    async def test_generate_usage_example_with_api_key(self, mock_evaluation):
        """API使用例生成テスト（APIキーあり）"""
        doc_gen = DocGenerator(anthropic_api_key="test_key")

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = Mock()
            mock_response.json.return_value = {
                "content": [{"text": "```python\nimport test_package\ntest_package.run()\n```"}]
            }
            mock_response.raise_for_status = Mock()

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            result = await doc_gen._generate_usage_example(mock_evaluation)

            assert "import test_package" in result
            assert doc_gen.stats["api_calls"] == 1
            assert doc_gen.stats["examples_generated"] == 1

    @pytest.mark.asyncio
    async def test_generate_usage_example_without_api_key(self, mock_evaluation):
        """API使用例生成テスト（APIキーなし）"""
        doc_gen = DocGenerator()

        result = await doc_gen._generate_usage_example(mock_evaluation)

        assert "```python" in result
        assert "import test-package" in result
        assert "TODO" in result
        assert doc_gen.stats["api_calls"] == 0

    @pytest.mark.asyncio
    async def test_generate_usage_example_api_failure(self, mock_evaluation):
        """API使用例生成失敗テスト"""
        doc_gen = DocGenerator(anthropic_api_key="test_key")

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                side_effect=httpx.RequestError("Connection error")
            )

            result = await doc_gen._generate_usage_example(mock_evaluation)

            # フォールバック例が返される
            assert "```python" in result
            assert "import test-package" in result

    def test_generate_fallback_example(self):
        """フォールバック例生成テスト"""
        doc_gen = DocGenerator()

        result = doc_gen._generate_fallback_example("my-package")

        assert "```python" in result
        assert "import my-package" in result
        assert "TODO" in result
        assert "エラーハンドリング" in result

    def test_build_documentation(self, mock_evaluation, mock_test_results):
        """ドキュメント構築テスト"""
        doc_gen = DocGenerator()

        usage_example = "```python\nimport test_package\n```"
        result = doc_gen._build_documentation(
            mock_evaluation, mock_test_results, usage_example
        )

        # タイトルとメタデータ
        assert "# test-package - 技術導入ドキュメント" in result
        assert "Tech Auto-Adopter により自動生成" in result

        # 概要セクション
        assert "## 📋 概要" in result
        assert "A test package for testing" in result

        # 評価スコア
        assert "## 📊 評価スコア" in result
        assert "85.0/100" in result  # popularity_score

        # インストール
        assert "## 🚀 インストール" in result
        assert "pip install test-package" in result

        # 使用例
        assert "## 💡 使用例" in result
        assert "import test_package" in result

        # テスト結果
        assert "## 🧪 テスト結果" in result
        assert "✅ 成功" in result

        # 参考リンク
        assert "## 🔗 参考リンク" in result
        assert "https://github.com/test/package" in result
        assert "1500 ⭐" in result

    def test_build_documentation_with_conflicts(self, mock_evaluation):
        """ドキュメント構築テスト（競合あり）"""
        doc_gen = DocGenerator()

        test_results = ComprehensiveTestResult(
            package_name="test-package",
            package_version="1.0.0",
            sandbox_result=TestResult(success=True, message="OK", duration=1.0),
            compatibility_result=CompatibilityResult(
                compatible=False,
                message="Conflicts detected",
                conflicts=["package-a>=2.0", "package-b<1.0"],
                warnings=["Deprecated API usage"],
                dependencies_resolved={},
            ),
            performance_metrics=PerformanceMetrics(
                import_time=0.1, memory_usage=10.0, package_size=5.0, startup_overhead=0.05
            ),
            all_tests_passed=False,
            adoption_recommended=False,
            failure_reasons=["Compatibility issues"],
            tested_at=datetime.now(),
            total_duration=5.0,
        )

        result = doc_gen._build_documentation(
            mock_evaluation, test_results, "```python\npass\n```"
        )

        assert "⚠️ 競合あり" in result
        assert "**競合:**" in result
        assert "package-a>=2.0" in result
        assert "**警告:**" in result
        assert "Deprecated API usage" in result
        assert "**失敗理由:**" in result
        assert "Compatibility issues" in result

    def test_build_fallback_documentation(self, mock_evaluation, mock_test_results):
        """フォールバックドキュメント構築テスト"""
        doc_gen = DocGenerator()

        result = doc_gen._build_fallback_documentation(mock_evaluation, mock_test_results)

        assert "# test-package - 技術導入ドキュメント" in result
        assert "TODO" in result

    def test_get_score_label(self):
        """スコアラベル取得テスト"""
        doc_gen = DocGenerator()

        assert doc_gen._get_score_label(95.0) == "優秀"
        assert doc_gen._get_score_label(75.0) == "良好"
        assert doc_gen._get_score_label(65.0) == "可"
        assert doc_gen._get_score_label(55.0) == "要改善"
        assert doc_gen._get_score_label(30.0) == "不十分"

    @pytest.mark.asyncio
    async def test_update_readme_success(self, mock_evaluation, tmp_path):
        """README更新成功テスト"""
        doc_gen = DocGenerator(project_root=str(tmp_path))

        # テスト用README作成
        readme_path = tmp_path / "README.md"
        readme_path.write_text("# Project\n\n## 新規導入技術\n", encoding="utf-8")

        await doc_gen.update_readme(mock_evaluation)

        updated_content = readme_path.read_text(encoding="utf-8")
        assert "### test-package" in updated_content
        assert "/100" in updated_content  # 計算値のため概算チェック
        assert "https://github.com/test/package" in updated_content

    @pytest.mark.asyncio
    async def test_update_readme_no_file(self, mock_evaluation, tmp_path):
        """README更新テスト（ファイルなし）"""
        doc_gen = DocGenerator(project_root=str(tmp_path))

        # READMEが存在しない場合
        await doc_gen.update_readme(mock_evaluation)

        # エラーなく完了すること
        assert True

    @pytest.mark.asyncio
    async def test_update_readme_no_section(self, mock_evaluation, tmp_path):
        """README更新テスト（セクションなし）"""
        doc_gen = DocGenerator(project_root=str(tmp_path))

        readme_path = tmp_path / "README.md"
        readme_path.write_text("# Project\n\nExisting content", encoding="utf-8")

        await doc_gen.update_readme(mock_evaluation)

        updated_content = readme_path.read_text(encoding="utf-8")
        assert "## 新規導入技術" in updated_content

    @pytest.mark.asyncio
    async def test_generate_changelog_entry(self, mock_evaluation):
        """CHANGELOGエントリ生成テスト"""
        doc_gen = DocGenerator()

        result = await doc_gen.generate_changelog_entry(mock_evaluation)

        assert "### Added" in result
        assert "**test-package**" in result
        assert "評価スコア:" in result
        assert "A test package for testing" in result

    @pytest.mark.asyncio
    async def test_update_changelog_success(self, mock_evaluation, tmp_path):
        """CHANGELOG更新成功テスト"""
        doc_gen = DocGenerator(project_root=str(tmp_path))

        changelog_path = tmp_path / "CHANGELOG.md"
        changelog_path.write_text("# Changelog\n\n## [Unreleased]\n\n", encoding="utf-8")

        await doc_gen.update_changelog(mock_evaluation)

        updated_content = changelog_path.read_text(encoding="utf-8")
        assert "### Added" in updated_content
        assert "**test-package**" in updated_content

    @pytest.mark.asyncio
    async def test_update_changelog_create_new(self, mock_evaluation, tmp_path):
        """CHANGELOG更新テスト（新規作成）"""
        doc_gen = DocGenerator(project_root=str(tmp_path))

        await doc_gen.update_changelog(mock_evaluation)

        changelog_path = tmp_path / "CHANGELOG.md"
        assert changelog_path.exists()

        content = changelog_path.read_text(encoding="utf-8")
        assert "# Changelog" in content
        assert "## [Unreleased]" in content

    @pytest.mark.asyncio
    async def test_update_changelog_no_unreleased_section(self, mock_evaluation, tmp_path):
        """CHANGELOG更新テスト（Unreleasedセクションなし）"""
        doc_gen = DocGenerator(project_root=str(tmp_path))

        changelog_path = tmp_path / "CHANGELOG.md"
        changelog_path.write_text("# Changelog\n\nExisting content", encoding="utf-8")

        await doc_gen.update_changelog(mock_evaluation)

        updated_content = changelog_path.read_text(encoding="utf-8")
        assert "## [Unreleased]" in updated_content
        assert "### Added" in updated_content

    def test_get_stats_no_operations(self):
        """統計情報取得テスト（操作なし）"""
        doc_gen = DocGenerator()

        stats = doc_gen.get_stats()

        assert stats["docs_generated"] == 0
        assert stats["examples_generated"] == 0
        assert stats["api_calls"] == 0

    def test_get_stats_with_operations(self):
        """統計情報取得テスト（操作あり）"""
        doc_gen = DocGenerator()
        doc_gen.stats["docs_generated"] = 5
        doc_gen.stats["examples_generated"] = 3
        doc_gen.stats["api_calls"] = 7

        stats = doc_gen.get_stats()

        assert stats["docs_generated"] == 5
        assert stats["examples_generated"] == 3
        assert stats["api_calls"] == 7
