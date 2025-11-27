#!/usr/bin/env python3
"""
OpenAI Webhook Manager のテスト

Webhook管理システムのテスト
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from src.openai_webhook_manager import Webhook, WebhookDelivery, WebhookEvent, WebhookManager


@pytest.fixture
def temp_manager():
    """テスト用Webhook管理"""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = WebhookManager(project_root=Path(tmpdir))
        yield manager


def test_create_webhook(temp_manager):
    """Webhook作成のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED, WebhookEvent.BUDGET_WARNING],
        secret="test-secret",
        description="テストWebhook",
        headers={"X-Custom-Header": "value"},
        retry_count=5,
        timeout=15
    )

    assert webhook.id > 0
    assert webhook.url == "https://example.com/webhook"
    assert len(webhook.events) == 2
    assert WebhookEvent.USAGE_CREATED in webhook.events
    assert webhook.secret == "test-secret"
    assert webhook.description == "テストWebhook"
    assert webhook.headers["X-Custom-Header"] == "value"
    assert webhook.retry_count == 5
    assert webhook.timeout == 15
    assert webhook.is_active is True


def test_list_webhooks(temp_manager):
    """Webhook一覧取得のテスト"""
    # 複数のWebhookを作成
    temp_manager.create_webhook(
        url="https://example1.com/webhook",
        events=[WebhookEvent.USAGE_CREATED]
    )
    temp_manager.create_webhook(
        url="https://example2.com/webhook",
        events=[WebhookEvent.BUDGET_WARNING]
    )

    webhooks = temp_manager.list_webhooks()
    assert len(webhooks) == 2
    assert all(w.is_active for w in webhooks)


def test_get_webhook(temp_manager):
    """Webhook取得のテスト"""
    created = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.DAILY_SUMMARY]
    )

    webhook = temp_manager.get_webhook(created.id)
    assert webhook is not None
    assert webhook.id == created.id
    assert webhook.url == created.url

    # 存在しないID
    not_found = temp_manager.get_webhook(9999)
    assert not_found is None


def test_update_webhook(temp_manager):
    """Webhook更新のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED]
    )

    # URL更新
    success = temp_manager.update_webhook(
        webhook_id=webhook.id,
        url="https://newurl.com/webhook"
    )
    assert success is True

    updated = temp_manager.get_webhook(webhook.id)
    assert updated.url == "https://newurl.com/webhook"

    # イベント更新
    temp_manager.update_webhook(
        webhook_id=webhook.id,
        events=[WebhookEvent.BUDGET_CRITICAL, WebhookEvent.WEEKLY_SUMMARY]
    )
    updated = temp_manager.get_webhook(webhook.id)
    assert len(updated.events) == 2
    assert WebhookEvent.BUDGET_CRITICAL in updated.events

    # 非アクティブ化
    temp_manager.update_webhook(webhook_id=webhook.id, is_active=False)
    updated = temp_manager.get_webhook(webhook.id)
    assert updated.is_active is False


def test_delete_webhook(temp_manager):
    """Webhook削除のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED]
    )

    success = temp_manager.delete_webhook(webhook.id)
    assert success is True

    # 削除後は取得できない
    deleted = temp_manager.get_webhook(webhook.id)
    assert deleted is None

    # 存在しないIDの削除
    success = temp_manager.delete_webhook(9999)
    assert success is False


def test_generate_signature(temp_manager):
    """署名生成のテスト"""
    payload = '{"test": "data"}'
    secret = "my-secret-key"

    signature = temp_manager._generate_signature(payload, secret)

    # 署名が生成されることを確認
    assert isinstance(signature, str)
    assert len(signature) == 64  # SHA256のhex長

    # 同じペイロードとシークレットで同じ署名
    signature2 = temp_manager._generate_signature(payload, secret)
    assert signature == signature2

    # 異なるペイロードで異なる署名
    signature3 = temp_manager._generate_signature('{"other": "data"}', secret)
    assert signature != signature3


def test_trigger_event_sync(temp_manager):
    """イベントトリガー（同期配信）のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED]
    )

    payload = {
        "model": "gpt-4o",
        "cost": 0.025,
        "tokens": 1500
    }

    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "OK"
        mock_post.return_value = mock_response

        deliveries = temp_manager.trigger_event(
            event_type=WebhookEvent.USAGE_CREATED,
            payload=payload,
            async_delivery=False
        )

        assert len(deliveries) == 1
        delivery = deliveries[0]
        assert delivery.webhook_id == webhook.id
        assert delivery.event_type == WebhookEvent.USAGE_CREATED
        assert delivery.status_code == 200
        assert mock_post.called


def test_trigger_event_no_matching_webhook(temp_manager):
    """マッチするWebhookがない場合のテスト"""
    # USAGE_CREATEDのみ購読
    temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED]
    )

    # BUDGET_WARNINGイベントをトリガー
    deliveries = temp_manager.trigger_event(
        event_type=WebhookEvent.BUDGET_WARNING,
        payload={},
        async_delivery=False
    )

    # マッチしないのでdeliveriesは空
    assert len(deliveries) == 0


def test_deliver_webhook_with_signature(temp_manager):
    """署名付きWebhook配信のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED],
        secret="test-secret"
    )

    payload = {"test": "data"}

    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "OK"
        mock_post.return_value = mock_response

        delivery = temp_manager._deliver_webhook(
            webhook=webhook,
            event_type=WebhookEvent.USAGE_CREATED,
            payload=payload
        )

        # 署名ヘッダーが含まれているか確認
        call_args = mock_post.call_args
        headers = call_args[1]["headers"]
        assert "X-Webhook-Signature" in headers
        assert delivery.status_code == 200


def test_deliver_webhook_with_retry(temp_manager):
    """リトライ付きWebhook配信のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED],
        retry_count=3
    )

    payload = {"test": "data"}

    with patch('requests.post') as mock_post:
        # 最初2回は失敗、3回目で成功
        mock_post.side_effect = [
            Mock(status_code=500, text="Server Error"),
            Mock(status_code=500, text="Server Error"),
            Mock(status_code=200, text="OK")
        ]

        delivery = temp_manager._deliver_webhook(
            webhook=webhook,
            event_type=WebhookEvent.USAGE_CREATED,
            payload=payload
        )

        # 3回呼ばれる
        assert mock_post.call_count == 3
        # 最終的に成功
        assert delivery.status_code == 200
        assert delivery.retry_attempt == 2


def test_deliver_webhook_timeout(temp_manager):
    """タイムアウトのテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED],
        timeout=5
    )

    payload = {"test": "data"}

    with patch('requests.post') as mock_post:
        import requests
        mock_post.side_effect = requests.Timeout("Connection timeout")

        delivery = temp_manager._deliver_webhook(
            webhook=webhook,
            event_type=WebhookEvent.USAGE_CREATED,
            payload=payload
        )

        assert delivery.error_message is not None
        assert "timeout" in delivery.error_message.lower()


def test_get_delivery_history(temp_manager):
    """配信履歴取得のテスト"""
    webhook = temp_manager.create_webhook(
        url="https://example.com/webhook",
        events=[WebhookEvent.USAGE_CREATED]
    )

    # 複数回配信
    with patch('requests.post') as mock_post:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "OK"
        mock_post.return_value = mock_response

        for i in range(5):
            temp_manager._deliver_webhook(
                webhook=webhook,
                event_type=WebhookEvent.USAGE_CREATED,
                payload={"index": i}
            )

    # 履歴取得
    history = temp_manager.get_delivery_history(webhook_id=webhook.id, limit=10)
    assert len(history) == 5

    # 新しい順
    assert history[0].payload["data"]["index"] == 4
    assert history[4].payload["data"]["index"] == 0

    # 全体履歴
    all_history = temp_manager.get_delivery_history(limit=100)
    assert len(all_history) >= 5


def test_webhook_event_enum():
    """WebhookEventEnumのテスト"""
    assert WebhookEvent.USAGE_CREATED.value == "usage.created"
    assert WebhookEvent.BUDGET_WARNING.value == "budget.warning"
    assert WebhookEvent.DAILY_SUMMARY.value == "daily.summary"

    # 文字列から変換
    event = WebhookEvent("usage.created")
    assert event == WebhookEvent.USAGE_CREATED
