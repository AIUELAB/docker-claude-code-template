#!/usr/bin/env python3
"""
OpenAI Slack Notifierのテスト

Slack通知機能をモックでテスト
"""

import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.openai_cost_tracker import BudgetAlertLevel, OpenAICostTracker
from src.openai_slack_notifier import OpenAISlackNotifier, SlackNotifier


@pytest.fixture
def mock_webhook_url():
    """テスト用Webhook URL"""
    return "https://hooks.slack.com/services/TEST/TEST/TEST"


@pytest.fixture
def temp_tracker():
    """テスト用トラッカー"""
    import sqlite3

    with tempfile.TemporaryDirectory() as tmpdir:
        tracker = OpenAICostTracker(
            project_root=Path(tmpdir),
            project_id="test-project"
        )

        # テストデータ投入
        base_time = datetime.now()
        test_records = [
            {
                "timestamp": (base_time - timedelta(days=1)).isoformat(),
                "model": "gpt-4o",
                "input_tokens": 1000,
                "output_tokens": 500,
                "total_tokens": 1500,
                "input_cost_usd": 0.01,
                "output_cost_usd": 0.015,
                "total_cost_usd": 0.025,
                "request_id": "req_001",
                "purpose": "テスト1",
                "project_id": "test-project"
            },
            {
                "timestamp": base_time.isoformat(),
                "model": "gpt-5-pro",
                "input_tokens": 2000,
                "output_tokens": 1500,
                "total_tokens": 3500,
                "input_cost_usd": 0.12,
                "output_cost_usd": 0.12,
                "total_cost_usd": 0.24,
                "request_id": "req_002",
                "purpose": "テスト2",
                "project_id": "test-project"
            }
        ]

        with sqlite3.connect(str(tracker.db_path)) as conn:
            for record in test_records:
                conn.execute("""
                    INSERT INTO usage (
                        timestamp, model, input_tokens, output_tokens, total_tokens,
                        input_cost_usd, output_cost_usd, total_cost_usd,
                        request_id, purpose, project_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    record["timestamp"], record["model"], record["input_tokens"],
                    record["output_tokens"], record["total_tokens"],
                    record["input_cost_usd"], record["output_cost_usd"],
                    record["total_cost_usd"], record["request_id"],
                    record["purpose"], record["project_id"]
                ))
            conn.commit()

        yield tracker


def test_slack_notifier_send_message(mock_webhook_url):
    """基本的なメッセージ送信テスト"""
    notifier = SlackNotifier(mock_webhook_url)

    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": "Test Message"}
        }
    ]

    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "ok"
        mock_post.return_value = mock_response

        result = notifier.send_message(blocks, text="Test")

        assert result is True
        assert mock_post.called
        call_args = mock_post.call_args

        # Webhook URLが正しいことを確認
        assert call_args[0][0] == mock_webhook_url

        # Payloadが正しいことを確認
        payload = call_args[1]['json']
        assert payload['text'] == "Test"
        assert payload['blocks'] == blocks


def test_slack_notifier_send_failure(mock_webhook_url):
    """送信失敗のテスト"""
    notifier = SlackNotifier(mock_webhook_url)

    blocks = [{"type": "section", "text": {"type": "plain_text", "text": "Test"}}]

    with patch('requests.post') as mock_post:
        # 例外を発生させる
        import requests
        mock_post.side_effect = requests.HTTPError("HTTP 500")

        result = notifier.send_message(blocks)

        # 例外がキャッチされてFalseが返る
        assert result is False


def test_openai_slack_notifier_budget_alert(mock_webhook_url, temp_tracker):
    """予算アラート送信のテスト"""
    notifier = OpenAISlackNotifier(
        tracker=temp_tracker,
        webhook_url=mock_webhook_url
    )

    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        result = notifier.send_budget_alert(
            level=BudgetAlertLevel.WARNING,
            current_cost=75.0,
            budget_limit=100.0,
            percentage=75.0
        )

        assert result is True
        assert mock_post.called

        # Payloadの内容確認
        payload = mock_post.call_args[1]['json']
        assert "blocks" in payload

        # Blocksの内容確認
        blocks = payload["blocks"]
        assert len(blocks) > 0

        # ヘッダーに警告が含まれることを確認
        header = blocks[0]
        assert header["type"] == "header"
        assert "⚠️" in header["text"]["text"]




def test_budget_alert_levels(mock_webhook_url, temp_tracker):
    """各予算アラートレベルのテスト"""
    notifier = OpenAISlackNotifier(
        tracker=temp_tracker,
        webhook_url=mock_webhook_url
    )

    levels = [
        (BudgetAlertLevel.WARNING, "⚠️"),
        (BudgetAlertLevel.DANGER, "🚨"),
        (BudgetAlertLevel.CRITICAL, "🔴")
    ]

    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        for level, expected_emoji in levels:
            notifier.send_budget_alert(
                level=level,
                current_cost=85.0,
                budget_limit=100.0,
                percentage=85.0
            )

            # 最新の呼び出しを確認
            payload = mock_post.call_args[1]['json']
            blocks = payload["blocks"]
            header = blocks[0]

            # 適切な絵文字が使われているか確認
            assert expected_emoji in header["text"]["text"]




def test_slack_notifier_timeout(mock_webhook_url):
    """タイムアウトのテスト"""
    notifier = SlackNotifier(mock_webhook_url)

    blocks = [{"type": "section", "text": {"type": "plain_text", "text": "Test"}}]

    with patch('requests.post') as mock_post:
        # TimeoutExceptionをシミュレート
        import requests
        mock_post.side_effect = requests.Timeout("Connection timeout")

        result = notifier.send_message(blocks)

        assert result is False


def test_slack_notifier_connection_error(mock_webhook_url):
    """接続エラーのテスト"""
    notifier = SlackNotifier(mock_webhook_url)

    blocks = [{"type": "section", "text": {"type": "plain_text", "text": "Test"}}]

    with patch('requests.post') as mock_post:
        # ConnectionErrorをシミュレート
        import requests
        mock_post.side_effect = requests.ConnectionError("Network error")

        result = notifier.send_message(blocks)

        assert result is False
