#!/usr/bin/env python3
"""
Tech Auto-Adopter WebSocket Manager Unit Tests

WebSocket接続管理のユニットテスト
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import WebSocket

from src.tech_auto_adopter.web.models import RealtimeEvent
from src.tech_auto_adopter.web.websocket import WebSocketManager


@pytest.fixture
def ws_manager():
    """WebSocketマネージャーインスタンス"""
    return WebSocketManager()


@pytest.fixture
def mock_websocket():
    """モックWebSocketクライアント"""
    ws = MagicMock(spec=WebSocket)
    ws.accept = AsyncMock()
    ws.send_json = AsyncMock()
    return ws


class TestWebSocketManagerInit:
    """WebSocketManager初期化テスト"""

    def test_init(self, ws_manager):
        """初期化テスト"""
        assert ws_manager.active_connections == []
        assert ws_manager.event_queue is not None


class TestConnect:
    """WebSocket接続テスト"""

    @pytest.mark.asyncio
    async def test_connect_success(self, ws_manager, mock_websocket):
        """WebSocket接続成功"""
        await ws_manager.connect(mock_websocket)

        mock_websocket.accept.assert_called_once()
        assert mock_websocket in ws_manager.active_connections
        mock_websocket.send_json.assert_called_once()

        # 接続確認メッセージの確認
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "connected"
        assert "Successfully connected" in sent_message["message"]

    @pytest.mark.asyncio
    async def test_connect_multiple_clients(self, ws_manager):
        """複数クライアント接続"""
        ws1 = MagicMock(spec=WebSocket)
        ws1.accept = AsyncMock()
        ws1.send_json = AsyncMock()

        ws2 = MagicMock(spec=WebSocket)
        ws2.accept = AsyncMock()
        ws2.send_json = AsyncMock()

        await ws_manager.connect(ws1)
        await ws_manager.connect(ws2)

        assert len(ws_manager.active_connections) == 2
        assert ws1 in ws_manager.active_connections
        assert ws2 in ws_manager.active_connections


class TestDisconnect:
    """WebSocket切断テスト"""

    def test_disconnect_existing_client(self, ws_manager, mock_websocket):
        """既存クライアントの切断"""
        ws_manager.active_connections.append(mock_websocket)

        ws_manager.disconnect(mock_websocket)

        assert mock_websocket not in ws_manager.active_connections

    def test_disconnect_non_existing_client(self, ws_manager, mock_websocket):
        """存在しないクライアントの切断（エラーなし）"""
        # 接続リストに存在しない場合でもエラーにならない
        ws_manager.disconnect(mock_websocket)

        assert len(ws_manager.active_connections) == 0


class TestSendPersonalMessage:
    """個別メッセージ送信テスト"""

    @pytest.mark.asyncio
    async def test_send_personal_message_success(self, ws_manager, mock_websocket):
        """個別メッセージ送信成功"""
        message = {"type": "test", "data": "hello"}

        await ws_manager.send_personal_message(message, mock_websocket)

        mock_websocket.send_json.assert_called_once_with(message)

    @pytest.mark.asyncio
    async def test_send_personal_message_failure(self, ws_manager, mock_websocket):
        """個別メッセージ送信失敗時の切断"""
        ws_manager.active_connections.append(mock_websocket)
        mock_websocket.send_json.side_effect = Exception("Connection error")

        message = {"type": "test"}

        await ws_manager.send_personal_message(message, mock_websocket)

        # 失敗したクライアントは切断される
        assert mock_websocket not in ws_manager.active_connections


class TestBroadcast:
    """ブロードキャストテスト"""

    @pytest.mark.asyncio
    async def test_broadcast_no_connections(self, ws_manager):
        """接続なしでのブロードキャスト（エラーなし）"""
        event = RealtimeEvent(
            event_type="test_event",
            data={"key": "value"},
            message="Test message",
        )

        await ws_manager.broadcast(event)

        # エラーなく完了すること

    @pytest.mark.asyncio
    async def test_broadcast_single_client(self, ws_manager, mock_websocket):
        """単一クライアントへのブロードキャスト"""
        ws_manager.active_connections.append(mock_websocket)

        event = RealtimeEvent(
            event_type="test_event",
            data={"key": "value"},
            message="Test message",
        )

        await ws_manager.broadcast(event)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "test_event"
        assert sent_message["data"] == {"key": "value"}
        assert sent_message["message"] == "Test message"

    @pytest.mark.asyncio
    async def test_broadcast_multiple_clients(self, ws_manager):
        """複数クライアントへのブロードキャスト"""
        ws1 = MagicMock(spec=WebSocket)
        ws1.send_json = AsyncMock()
        ws2 = MagicMock(spec=WebSocket)
        ws2.send_json = AsyncMock()

        ws_manager.active_connections.extend([ws1, ws2])

        event = RealtimeEvent(
            event_type="test_event",
            data={},
            message="Broadcast test",
        )

        await ws_manager.broadcast(event)

        ws1.send_json.assert_called_once()
        ws2.send_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_broadcast_with_failed_client(self, ws_manager):
        """ブロードキャスト時のクライアント切断処理"""
        ws_success = MagicMock(spec=WebSocket)
        ws_success.send_json = AsyncMock()

        ws_fail = MagicMock(spec=WebSocket)
        ws_fail.send_json = AsyncMock(side_effect=Exception("Connection error"))

        ws_manager.active_connections.extend([ws_success, ws_fail])

        event = RealtimeEvent(
            event_type="test_event",
            data={},
            message="Test",
        )

        await ws_manager.broadcast(event)

        # 成功したクライアントは接続維持
        assert ws_success in ws_manager.active_connections
        # 失敗したクライアントは切断
        assert ws_fail not in ws_manager.active_connections


class TestBroadcastDiscovery:
    """発見技術ブロードキャストテスト"""

    @pytest.mark.asyncio
    async def test_broadcast_discovery(self, ws_manager, mock_websocket):
        """発見技術イベントブロードキャスト"""
        ws_manager.active_connections.append(mock_websocket)

        discovery_data = {
            "id": "test-1",
            "title": "Test Package",
            "package_name": "test-package",
        }

        await ws_manager.broadcast_discovery(discovery_data)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "new_discovery"
        assert sent_message["data"] == discovery_data
        assert "Test Package" in sent_message["message"]


class TestBroadcastTestResult:
    """テスト結果ブロードキャストテスト"""

    @pytest.mark.asyncio
    async def test_broadcast_test_result(self, ws_manager, mock_websocket):
        """テスト結果イベントブロードキャスト"""
        ws_manager.active_connections.append(mock_websocket)

        test_data = {
            "id": "test-1",
            "package_name": "test-package",
            "all_tests_passed": True,
        }

        await ws_manager.broadcast_test_result(test_data)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "test_completed"
        assert sent_message["data"] == test_data
        assert "test-package" in sent_message["message"]


class TestBroadcastPRCreated:
    """PR作成ブロードキャストテスト"""

    @pytest.mark.asyncio
    async def test_broadcast_pr_created(self, ws_manager, mock_websocket):
        """PR作成イベントブロードキャスト"""
        ws_manager.active_connections.append(mock_websocket)

        pr_data = {
            "id": "pr-1",
            "pr_number": 123,
            "pr_title": "Add test-package",
            "pr_url": "https://github.com/test/repo/pull/123",
        }

        await ws_manager.broadcast_pr_created(pr_data)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "pr_created"
        assert sent_message["data"] == pr_data
        assert "Add test-package" in sent_message["message"]


class TestBroadcastPRMerged:
    """PRマージブロードキャストテスト"""

    @pytest.mark.asyncio
    async def test_broadcast_pr_merged(self, ws_manager, mock_websocket):
        """PRマージイベントブロードキャスト"""
        ws_manager.active_connections.append(mock_websocket)

        pr_data = {
            "id": "pr-1",
            "pr_number": 123,
            "pr_title": "Add test-package",
        }

        await ws_manager.broadcast_pr_merged(pr_data)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "pr_merged"
        assert sent_message["data"] == pr_data


class TestBroadcastStatsUpdate:
    """統計情報更新ブロードキャストテスト"""

    @pytest.mark.asyncio
    async def test_broadcast_stats_update(self, ws_manager, mock_websocket):
        """統計情報更新イベントブロードキャスト"""
        ws_manager.active_connections.append(mock_websocket)

        stats_data = {
            "total_discoveries": 100,
            "high_score_count": 25,
        }

        await ws_manager.broadcast_stats_update(stats_data)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["event_type"] == "stats_updated"
        assert sent_message["data"] == stats_data


class TestHandleClientMessage:
    """クライアントメッセージ処理テスト"""

    @pytest.mark.asyncio
    async def test_handle_ping_message(self, ws_manager, mock_websocket):
        """Pingメッセージ処理"""
        message = {"type": "ping"}

        await ws_manager.handle_client_message(message, mock_websocket)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["type"] == "pong"
        assert "timestamp" in sent_message

    @pytest.mark.asyncio
    async def test_handle_subscribe_message(self, ws_manager, mock_websocket):
        """購読メッセージ処理"""
        message = {"type": "subscribe", "events": ["new_discovery", "test_completed"]}

        await ws_manager.handle_client_message(message, mock_websocket)

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["type"] == "subscribed"
        assert sent_message["events"] == ["new_discovery", "test_completed"]

    @pytest.mark.asyncio
    async def test_handle_unknown_message(self, ws_manager, mock_websocket):
        """未知のメッセージタイプ（警告ログのみ）"""
        message = {"type": "unknown"}

        await ws_manager.handle_client_message(message, mock_websocket)

        # 特に何もしない（警告ログのみ）
        mock_websocket.send_json.assert_not_called()
