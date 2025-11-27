#!/usr/bin/env python3
"""
OpenAI GitHub Integration のテスト

GitHub Issues自動作成・PRコメント機能のテスト
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.openai_cost_tracker import get_cost_tracker
from src.openai_github_integration import (
    CostBudgetIssueManager,
    GitHubConfig,
    GitHubIntegration,
    PRCostReporter,
    get_github_integration,
)


@pytest.fixture
def github_config():
    """テスト用GitHub設定"""
    return GitHubConfig(
        token="test-token-12345",
        owner="test-owner",
        repo="test-repo"
    )


@pytest.fixture
def github_integration(github_config):
    """テスト用GitHub統合"""
    return GitHubIntegration(github_config)


@pytest.fixture
def temp_tracker():
    """テスト用コストトラッカー"""
    import sqlite3
    from datetime import datetime, timedelta

    from src.openai_cost_tracker import OpenAICostTracker

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create tracker directly to avoid singleton issues
        tracker = OpenAICostTracker(
            project_root=Path(tmpdir),
            project_id="test-project"
        )

        # テストデータを直接DBに投入
        base_time = datetime.now()
        test_record = {
            "timestamp": (base_time - timedelta(hours=1)).isoformat(),
            "model": "gpt-4o",
            "input_tokens": 1000,
            "output_tokens": 500,
            "total_tokens": 1500,
            "input_cost_usd": 0.01,
            "output_cost_usd": 0.015,
            "total_cost_usd": 0.025,
            "request_id": "req_test_001",
            "purpose": "テスト",
            "project_id": "test-project"
        }

        # SQLで直接挿入（テーブルは_init_database()で作成済み）
        with sqlite3.connect(str(tracker.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO usage (
                    timestamp, model, input_tokens, output_tokens, total_tokens,
                    input_cost_usd, output_cost_usd, total_cost_usd,
                    request_id, purpose, project_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                test_record["timestamp"], test_record["model"],
                test_record["input_tokens"], test_record["output_tokens"], test_record["total_tokens"],
                test_record["input_cost_usd"], test_record["output_cost_usd"], test_record["total_cost_usd"],
                test_record["request_id"], test_record["purpose"], test_record["project_id"]
            ))
            conn.commit()

        yield tracker


def test_github_config_creation(github_config):
    """GitHub設定作成のテスト"""
    assert github_config.token == "test-token-12345"
    assert github_config.owner == "test-owner"
    assert github_config.repo == "test-repo"
    assert github_config.base_url == "https://api.github.com"


def test_github_integration_headers(github_integration):
    """GitHub統合のヘッダー設定テスト"""
    headers = github_integration.headers

    assert "Authorization" in headers
    assert headers["Authorization"] == "token test-token-12345"
    assert headers["Accept"] == "application/vnd.github.v3+json"
    assert "OpenAI-Cost-Tracker" in headers["User-Agent"]


def test_create_issue(github_integration):
    """Issue作成のテスト"""
    with patch('requests.post') as mock_post:
        # モックレスポンス
        mock_response = Mock()
        mock_response.json.return_value = {
            "id": 12345,
            "number": 42,
            "title": "Test Issue",
            "html_url": "https://github.com/test-owner/test-repo/issues/42",
            "state": "open"
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        # Issue作成
        issue = github_integration.create_issue(
            title="Test Issue",
            body="This is a test issue",
            labels=["bug", "urgent"],
            assignees=["developer1"]
        )

        # 検証
        assert issue["number"] == 42
        assert issue["title"] == "Test Issue"
        assert "html_url" in issue

        # APIコールの確認
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert "issues" in call_args[0][0]
        assert call_args[1]["json"]["title"] == "Test Issue"
        assert call_args[1]["json"]["labels"] == ["bug", "urgent"]


def test_create_pr_comment(github_integration):
    """PRコメント作成のテスト"""
    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.json.return_value = {
            "id": 67890,
            "body": "Test comment",
            "html_url": "https://github.com/test-owner/test-repo/issues/42#issuecomment-67890"
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        comment = github_integration.create_pr_comment(
            pr_number=42,
            body="Test comment"
        )

        assert comment["id"] == 67890
        assert comment["body"] == "Test comment"

        call_args = mock_post.call_args
        assert "issues/42/comments" in call_args[0][0]


def test_update_pr_comment(github_integration):
    """PRコメント更新のテスト"""
    with patch('requests.patch') as mock_patch:
        mock_response = Mock()
        mock_response.json.return_value = {
            "id": 67890,
            "body": "Updated comment"
        }
        mock_response.raise_for_status = Mock()
        mock_patch.return_value = mock_response

        comment = github_integration.update_pr_comment(
            comment_id=67890,
            body="Updated comment"
        )

        assert comment["body"] == "Updated comment"

        call_args = mock_patch.call_args
        assert "comments/67890" in call_args[0][0]


def test_find_issue_by_title(github_integration):
    """タイトルでIssue検索のテスト"""
    with patch('requests.get') as mock_get:
        mock_response = Mock()
        mock_response.json.return_value = {
            "total_count": 1,
            "items": [
                {
                    "number": 42,
                    "title": "Budget Exceeded",
                    "state": "open"
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        issue = github_integration.find_issue_by_title("Budget Exceeded")

        assert issue is not None
        assert issue["number"] == 42
        assert issue["state"] == "open"


def test_find_issue_by_title_not_found(github_integration):
    """Issue検索（見つからない）のテスト"""
    with patch('requests.get') as mock_get:
        mock_response = Mock()
        mock_response.json.return_value = {
            "total_count": 0,
            "items": []
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        issue = github_integration.find_issue_by_title("Non-existent Issue")

        assert issue is None


def test_close_issue(github_integration):
    """Issueクローズのテスト"""
    with patch('requests.patch') as mock_patch:
        mock_response = Mock()
        mock_response.json.return_value = {
            "number": 42,
            "state": "closed"
        }
        mock_response.raise_for_status = Mock()
        mock_patch.return_value = mock_response

        issue = github_integration.close_issue(42)

        assert issue["state"] == "closed"


def test_create_budget_exceeded_issue(github_integration, temp_tracker):
    """予算超過Issue作成のテスト"""
    manager = CostBudgetIssueManager(github_integration, temp_tracker)

    with patch.object(github_integration, 'find_issue_by_title', return_value=None), \
         patch.object(github_integration, 'create_issue') as mock_create:

        mock_create.return_value = {
            "number": 42,
            "title": "🚨 Budget Exceeded Alert: test-project (120.0%)",
            "html_url": "https://github.com/test-owner/test-repo/issues/42"
        }

        issue = manager.create_budget_exceeded_issue(
            project_id="test-project",
            current_cost=120.0,
            budget_limit=100.0,
            percentage=120.0
        )

        assert issue["number"] == 42
        assert "Budget Exceeded" in issue["title"]

        # create_issueが呼ばれたことを確認
        mock_create.assert_called_once()
        call_args = mock_create.call_args
        assert "🚨" in call_args[1]["title"]
        assert "cost-alert" in call_args[1]["labels"]


def test_create_budget_exceeded_issue_duplicate(github_integration, temp_tracker):
    """予算超過Issue作成（重複チェック）のテスト"""
    manager = CostBudgetIssueManager(github_integration, temp_tracker)

    # 既存のIssueが開いている状態
    existing_issue = {
        "number": 42,
        "state": "open",
        "title": "🚨 Budget Exceeded Alert: test-project (120.0%)"
    }

    with patch.object(github_integration, 'find_issue_by_title', return_value=existing_issue), \
         patch.object(github_integration, 'create_issue') as mock_create:

        issue = manager.create_budget_exceeded_issue(
            project_id="test-project",
            current_cost=120.0,
            budget_limit=100.0,
            percentage=120.0
        )

        # 既存のIssueが返される
        assert issue["number"] == 42
        # 新しいIssueは作成されない
        mock_create.assert_not_called()


def test_create_cost_anomaly_issue(github_integration, temp_tracker):
    """コスト異常Issue作成のテスト"""
    manager = CostBudgetIssueManager(github_integration, temp_tracker)

    with patch.object(github_integration, 'create_issue') as mock_create:
        mock_create.return_value = {
            "number": 43,
            "title": "⚠️ Cost Anomaly Detected: test-project",
            "html_url": "https://github.com/test-owner/test-repo/issues/43"
        }

        issue = manager.create_cost_anomaly_issue(
            project_id="test-project",
            anomaly_description="Unexpected spike in API calls",
            detected_cost=500.0,
            expected_cost=100.0
        )

        assert issue["number"] == 43
        assert "Anomaly" in issue["title"]

        call_args = mock_create.call_args
        assert "⚠️" in call_args[1]["title"]
        assert "anomaly" in call_args[1]["labels"]


def test_post_pr_cost_report(github_integration, temp_tracker):
    """PRコストレポート投稿のテスト"""
    reporter = PRCostReporter(github_integration, temp_tracker)

    with patch.object(github_integration, 'create_pr_comment') as mock_comment:
        mock_comment.return_value = {
            "id": 67890,
            "html_url": "https://github.com/test-owner/test-repo/issues/42#issuecomment-67890"
        }

        comment = reporter.post_cost_report(
            pr_number=42,
            project_id="test-project"
        )

        assert comment["id"] == 67890

        # コメント内容の検証
        call_args = mock_comment.call_args
        body = call_args[1]["body"]
        assert "💰 OpenAI API Cost Report" in body
        assert "test-project" in body
        assert "総リクエスト数" in body


def test_post_pr_cost_report_no_data(github_integration, temp_tracker):
    """PRコストレポート投稿（データなし）のテスト"""
    reporter = PRCostReporter(github_integration, temp_tracker)

    with patch.object(github_integration, 'create_pr_comment') as mock_comment:
        mock_comment.return_value = {
            "id": 67891,
            "html_url": "https://github.com/test-owner/test-repo/issues/42#issuecomment-67891"
        }

        comment = reporter.post_cost_report(
            pr_number=42,
            project_id="non-existent-project"
        )

        # データが見つからない旨のコメント
        call_args = mock_comment.call_args
        body = call_args[1]["body"]
        assert "見つかりませんでした" in body


def test_get_github_integration_from_env():
    """環境変数からGitHub統合を取得のテスト"""
    with patch.dict('os.environ', {
        'GITHUB_TOKEN': 'env-token',
        'GITHUB_REPOSITORY': 'owner/repo'
    }):
        integration = get_github_integration()

        assert integration.config.token == 'env-token'
        assert integration.config.owner == 'owner'
        assert integration.config.repo == 'repo'


def test_get_github_integration_missing_token():
    """GitHub統合取得（トークンなし）のテスト"""
    with patch.dict('os.environ', {}, clear=True):
        with pytest.raises(ValueError, match="GitHub token not found"):
            get_github_integration()


def test_get_github_integration_missing_repo():
    """GitHub統合取得（リポジトリ情報なし）のテスト"""
    with patch.dict('os.environ', {'GITHUB_TOKEN': 'test-token'}, clear=True):
        with pytest.raises(ValueError, match="owner/repo not specified"):
            get_github_integration()


def test_budget_issue_body_format(github_integration, temp_tracker):
    """予算超過Issue本文のフォーマットテスト"""
    manager = CostBudgetIssueManager(github_integration, temp_tracker)

    with patch.object(github_integration, 'find_issue_by_title', return_value=None), \
         patch.object(github_integration, 'create_issue') as mock_create:

        mock_create.return_value = {"number": 42}

        manager.create_budget_exceeded_issue(
            project_id="test-project",
            current_cost=150.0,
            budget_limit=100.0,
            percentage=150.0
        )

        call_args = mock_create.call_args
        body = call_args[1]["body"]

        # 必須セクションの確認
        assert "## 🚨 予算超過アラート" in body
        assert "**プロジェクト**:" in body
        assert "**現在のコスト**:" in body
        assert "**予算上限**:" in body
        assert "**超過率**:" in body
        assert "### 📊 コストサマリー" in body
        assert "### 🔍 推奨アクション" in body

        # チェックボックスの確認
        assert "- [ ]" in body


def test_cost_report_markdown_format(github_integration, temp_tracker):
    """コストレポートのMarkdownフォーマットテスト"""
    reporter = PRCostReporter(github_integration, temp_tracker)

    with patch.object(github_integration, 'create_pr_comment') as mock_comment:
        mock_comment.return_value = {"id": 67890}

        reporter.post_cost_report(
            pr_number=42,
            project_id="test-project"
        )

        call_args = mock_comment.call_args
        body = call_args[1]["body"]

        # Markdownフォーマットの確認
        assert "## 💰 OpenAI API Cost Report" in body
        assert "**プロジェクト**:" in body
        assert "### 📊 コストサマリー" in body
        assert "| 項目 | 値 |" in body
        assert "|------|-----|" in body
        assert "<details>" in body
        assert "</details>" in body
