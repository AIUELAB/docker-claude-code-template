#!/usr/bin/env python3
"""
Tech Auto-Adopter PR Creator Unit Tests

PR自動作成エンジンのユニットテスト
"""

import subprocess
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import httpx
import pytest

from src.tech_auto_adopter.models import (
    AdoptionResult,
    TechArticle,
    TechCategory,
    TechSource,
    TechEvaluation,
)
from src.tech_auto_adopter.pr_creator import PRCreator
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
        github_stars=1000,
        discovered_at=datetime.now(),
    )

    return TechEvaluation(
        article=article,
        popularity_score=85.0,
        quality_score=90.0,
        security_score=95.0,
        compatibility_score=88.0,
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


class TestPRCreatorInit:
    """PRCreator初期化テスト"""

    def test_init_default(self):
        """デフォルト初期化"""
        pr_creator = PRCreator()

        assert pr_creator.project_root == Path(".")
        assert pr_creator.stats["prs_created"] == 0
        assert pr_creator.stats["prs_failed"] == 0
        assert pr_creator.stats["branches_created"] == 0

    def test_init_with_params(self):
        """パラメータ指定初期化"""
        pr_creator = PRCreator(
            project_root="/tmp/test",
            github_token="test_token",
            repo_owner="test_owner",
            repo_name="test_repo",
        )

        assert pr_creator.project_root == Path("/tmp/test")
        assert pr_creator.github_token == "test_token"
        assert pr_creator.repo_owner == "test_owner"
        assert pr_creator.repo_name == "test_repo"

    @patch.dict("os.environ", {"GITHUB_TOKEN": "env_token"})
    def test_init_with_env_token(self):
        """環境変数からトークン取得"""
        pr_creator = PRCreator()

        assert pr_creator.github_token == "env_token"

    @patch("subprocess.run")
    def test_detect_repo_owner_github(self, mock_run):
        """GitHubリポジトリオーナー検出"""
        mock_run.return_value = Mock(
            stdout="git@github.com:test-owner/test-repo.git\n",
            returncode=0,
        )

        pr_creator = PRCreator()

        assert pr_creator.repo_owner == "test-owner"

    @patch("subprocess.run")
    def test_detect_repo_owner_https(self, mock_run):
        """HTTPS URLからオーナー検出"""
        mock_run.return_value = Mock(
            stdout="https://github.com/test-owner/test-repo.git\n",
            returncode=0,
        )

        pr_creator = PRCreator()

        assert pr_creator.repo_owner == "test-owner"

    @patch("subprocess.run")
    def test_detect_repo_owner_failure(self, mock_run):
        """リポジトリオーナー検出失敗"""
        mock_run.side_effect = subprocess.CalledProcessError(1, ["git"])

        pr_creator = PRCreator()

        assert pr_creator.repo_owner == "unknown"

    @patch("subprocess.run")
    def test_detect_repo_name(self, mock_run):
        """リポジトリ名検出"""
        mock_run.return_value = Mock(
            stdout="git@github.com:test-owner/my-repo.git\n",
            returncode=0,
        )

        pr_creator = PRCreator()

        assert pr_creator.repo_name == "my-repo"


class TestPRCreatorMethods:
    """PRCreatorメソッドテスト"""

    @pytest.mark.asyncio
    async def test_create_adoption_pr_success(self, mock_evaluation, mock_test_results):
        """PR作成成功テスト"""
        pr_creator = PRCreator(
            project_root="/tmp/test",
            github_token="test_token",
            repo_owner="owner",
            repo_name="repo",
        )

        with patch.object(pr_creator, "_create_branch", new_callable=AsyncMock) as mock_branch, \
             patch.object(pr_creator, "_commit_changes", new_callable=AsyncMock) as mock_commit, \
             patch.object(pr_creator, "_create_github_pr", new_callable=AsyncMock) as mock_pr:

            mock_branch.return_value = "feat/test-branch"
            mock_pr.return_value = {
                "html_url": "https://github.com/owner/repo/pull/123",
                "number": 123,
            }

            result = await pr_creator.create_adoption_pr(
                mock_evaluation, mock_test_results, "# Docs"
            )

            assert result.pr_created is True
            assert result.pr_url == "https://github.com/owner/repo/pull/123"
            assert result.pr_number == 123
            assert result.status == "integrated"
            assert pr_creator.stats["prs_created"] == 1

    @pytest.mark.asyncio
    async def test_create_adoption_pr_failure(self, mock_evaluation, mock_test_results):
        """PR作成失敗テスト"""
        pr_creator = PRCreator()

        with patch.object(pr_creator, "_create_branch", new_callable=AsyncMock) as mock_branch:
            mock_branch.side_effect = Exception("Branch creation failed")

            result = await pr_creator.create_adoption_pr(
                mock_evaluation, mock_test_results
            )

            assert result.status == "failed"
            assert "Branch creation failed" in result.error_message
            assert pr_creator.stats["prs_failed"] == 1

    @pytest.mark.asyncio
    async def test_create_branch(self, mock_evaluation):
        """ブランチ作成テスト"""
        pr_creator = PRCreator(project_root="/tmp/test")

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)

            branch_name = await pr_creator._create_branch(mock_evaluation)

            assert branch_name.startswith("feat/tech-adopt-test-package-")
            assert pr_creator.stats["branches_created"] == 1
            mock_run.assert_called_once()

    @pytest.mark.asyncio
    async def test_commit_changes(self, mock_evaluation, mock_test_results):
        """変更コミットテスト"""
        pr_creator = PRCreator(project_root="/tmp/test")

        with patch.object(pr_creator, "_update_requirements", new_callable=AsyncMock) as mock_req, \
             patch("subprocess.run") as mock_run, \
             patch("pathlib.Path.write_text") as mock_write:

            mock_run.return_value = Mock(returncode=0)

            await pr_creator._commit_changes(
                mock_evaluation, mock_test_results, "# Documentation"
            )

            mock_req.assert_called_once_with(mock_evaluation)
            assert mock_run.call_count == 2  # git add, git commit

    @pytest.mark.asyncio
    async def test_update_requirements_new_package(self, mock_evaluation):
        """requirements.txt更新テスト（新規パッケージ）"""
        pr_creator = PRCreator(project_root="/tmp/test")

        with patch("pathlib.Path.exists", return_value=True), \
             patch("pathlib.Path.read_text", return_value="existing-package==1.0.0\n"), \
             patch("pathlib.Path.write_text") as mock_write:

            await pr_creator._update_requirements(mock_evaluation)

            written_content = mock_write.call_args[0][0]
            assert "test-package==1.0.0" in written_content

    @pytest.mark.asyncio
    async def test_update_requirements_existing_package(self, mock_evaluation):
        """requirements.txt更新テスト（既存パッケージ）"""
        pr_creator = PRCreator(project_root="/tmp/test")

        with patch("pathlib.Path.exists", return_value=True), \
             patch("pathlib.Path.read_text", return_value="test-package==0.9.0\n"), \
             patch("pathlib.Path.write_text") as mock_write:

            await pr_creator._update_requirements(mock_evaluation)

            # 既に存在する場合は更新しない
            mock_write.assert_not_called()

    def test_generate_commit_message(self, mock_evaluation, mock_test_results):
        """コミットメッセージ生成テスト"""
        pr_creator = PRCreator()

        message = pr_creator._generate_commit_message(
            mock_evaluation, mock_test_results
        )

        assert "feat(tech-adoption): Add test-package" in message
        assert "Evaluation Score: 89" in message  # 計算値のため概算チェック
        assert "Sandbox: PASSED" in message
        assert "Compatibility: PASSED" in message

    @pytest.mark.asyncio
    async def test_create_github_pr_success(self, mock_evaluation, mock_test_results):
        """GitHub PR作成成功テスト"""
        pr_creator = PRCreator(
            project_root="/tmp/test",
            github_token="test_token",
            repo_owner="owner",
            repo_name="repo",
        )

        with patch("subprocess.run") as mock_run, \
             patch("httpx.AsyncClient") as mock_client:

            mock_run.return_value = Mock(returncode=0)

            mock_response = Mock()
            mock_response.json.return_value = {
                "html_url": "https://github.com/owner/repo/pull/1",
                "number": 1,
            }
            mock_response.raise_for_status = Mock()

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            pr_data = await pr_creator._create_github_pr(
                mock_evaluation, mock_test_results, "feat/test-branch"
            )

            assert pr_data is not None
            assert pr_data["html_url"] == "https://github.com/owner/repo/pull/1"
            assert pr_data["number"] == 1

    @pytest.mark.asyncio
    async def test_create_github_pr_no_token(self, mock_evaluation, mock_test_results):
        """GitHub PR作成テスト（トークンなし）"""
        pr_creator = PRCreator(project_root="/tmp/test")

        pr_data = await pr_creator._create_github_pr(
            mock_evaluation, mock_test_results, "feat/test-branch"
        )

        assert pr_data is None

    def test_generate_pr_body(self, mock_evaluation, mock_test_results):
        """PR本文生成テスト"""
        pr_creator = PRCreator()

        body = pr_creator._generate_pr_body(mock_evaluation, mock_test_results)

        assert "🚀 Tech Auto-Adopter: test-package 導入提案" in body
        assert "総合" in body and "89" in body  # 計算値のため概算チェック
        assert "✅ インストール・インポート: Installation successful" in body
        assert "GitHub: https://github.com/test/package" in body

    def test_get_stats_no_prs(self):
        """統計情報取得（PR作成なし）"""
        pr_creator = PRCreator()

        stats = pr_creator.get_stats()

        assert stats["prs_created"] == 0
        assert stats["prs_failed"] == 0
        assert stats["success_rate"] == 0.0

    def test_get_stats_with_prs(self):
        """統計情報取得（PR作成あり）"""
        pr_creator = PRCreator()
        pr_creator.stats["prs_created"] = 8
        pr_creator.stats["prs_failed"] = 2

        stats = pr_creator.get_stats()

        assert stats["prs_created"] == 8
        assert stats["prs_failed"] == 2
        assert stats["success_rate"] == 0.8  # 8/(8+2) = 0.8
