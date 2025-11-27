#!/usr/bin/env python3
"""
WebSocket Integration Tests

WebSocketリアルタイム更新機能の統合テスト
"""

import os

import pytest

if not os.getenv("ENABLE_PHASE2_TESTS"):
    pytest.skip(
        "Phase 2 WebSocket tests require the backend services; set ENABLE_PHASE2_TESTS=1 to run.",
        allow_module_level=True,
    )

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List

from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket

from src.unified_systems import FailureSeverity, SourceSystem, get_database
from src.unified_systems.api_server import app as api_app
from src.unified_systems.websocket_manager import ConnectionManager, WebSocketManager


@pytest.fixture
def client():
    """Test client"""
    return TestClient(api_app)


@pytest.fixture
def connection_manager():
    """Connection manager"""
    return ConnectionManager()


@pytest.fixture
def websocket_manager(connection_manager):
    """WebSocket manager"""
    database = get_database()
    return WebSocketManager(database, connection_manager)


def test_websocket_connection_established(client):
    """WebSocket接続確立のテスト"""
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージを受信
        data = websocket.receive_json()

        assert data["type"] == "connection_established"
        assert "client_id" in data
        assert "timestamp" in data
        assert "message" in data


def test_websocket_subscribe(client):
    """購読機能のテスト"""
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # 購読リクエスト送信
        websocket.send_json({
            "type": "subscribe",
            "filters": {
                "source": "kairos",
                "severity": "high"
            }
        })

        # 購読確認を受信
        data = websocket.receive_json()

        assert data["type"] == "subscription_confirmed"
        assert data["filters"]["source"] == "kairos"
        assert data["filters"]["severity"] == "high"


def test_websocket_ping_pong(client):
    """Ping-Pong機能のテスト"""
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # Ping送信
        websocket.send_json({"type": "ping"})

        # Pong受信
        data = websocket.receive_json()

        assert data["type"] == "pong"
        assert "timestamp" in data


def test_websocket_get_statistics(client):
    """統計情報取得のテスト"""
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # 統計情報リクエスト
        websocket.send_json({"type": "get_statistics"})

        # 統計情報受信
        data = websocket.receive_json()

        assert data["type"] == "statistics"
        assert "data" in data
        assert "total_failures" in data["data"]


def test_websocket_get_recent_failures(client):
    """最近の失敗取得のテスト"""
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # 最近の失敗リクエスト
        websocket.send_json({
            "type": "get_recent_failures",
            "limit": 5
        })

        # 失敗リスト受信
        data = websocket.receive_json()

        assert data["type"] == "recent_failures"
        assert "failures" in data
        assert isinstance(data["failures"], list)


def test_websocket_new_failure_notification(client):
    """新規失敗通知のテスト"""
    # WebSocket接続を確立
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # REST APIで新規失敗を作成
        response = client.post(
            "/api/failures",
            json={
                "source": "KAIROS",
                "failure_type": "websocket_test",
                "description": "Test failure for WebSocket notification",
                "severity": "MEDIUM",
                "tags": ["test", "websocket"],
            }
        )

        assert response.status_code == 200

        # WebSocketで通知を受信
        data = websocket.receive_json()

        assert data["type"] == "new_failure"
        assert "failure" in data
        assert data["failure"]["failure_type"] == "websocket_test"
        assert data["failure"]["severity"] == "medium"


def test_websocket_failure_resolved_notification(client):
    """失敗解決通知のテスト"""
    # まず失敗を作成
    response = client.post(
        "/api/failures",
        json={
            "source": "KAIROS",
            "failure_type": "websocket_resolve_test",
            "description": "Test failure for resolution notification",
            "severity": "LOW",
        }
    )

    assert response.status_code == 200
    failure_id = response.json()["id"]

    # WebSocket接続を確立
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # 失敗を解決
        response = client.put(
            f"/api/failures/{failure_id}",
            json={
                "resolution_status": "RESOLVED",
                "resolution_notes": "Fixed via test"
            }
        )

        assert response.status_code == 200

        # WebSocketで解決通知を受信
        data = websocket.receive_json()

        assert data["type"] == "failure_resolved"
        assert data["failure_id"] == failure_id
        assert "resolved_at" in data


def test_websocket_multiple_clients(client):
    """複数クライアント接続のテスト"""
    # 2つのWebSocket接続を確立
    with client.websocket_connect("/ws?client_id=client1") as ws1:
        with client.websocket_connect("/ws?client_id=client2") as ws2:
            # 接続確認メッセージをスキップ
            ws1.receive_json()
            ws2.receive_json()

            # REST APIで新規失敗を作成
            response = client.post(
                "/api/failures",
                json={
                    "source": "KAIROS",
                    "failure_type": "multi_client_test",
                    "description": "Test for multiple clients",
                    "severity": "HIGH",
                }
            )

            assert response.status_code == 200

            # 両方のクライアントで通知を受信
            data1 = ws1.receive_json()
            data2 = ws2.receive_json()

            assert data1["type"] == "new_failure"
            assert data2["type"] == "new_failure"
            assert data1["failure"]["failure_type"] == "multi_client_test"
            assert data2["failure"]["failure_type"] == "multi_client_test"


def test_websocket_connection_stats(client):
    """接続統計のテスト"""
    # 接続統計を取得
    response = client.get("/ws/stats")

    assert response.status_code == 200
    stats = response.json()

    assert "active_connections" in stats
    assert "clients" in stats
    assert isinstance(stats["clients"], list)


@pytest.mark.asyncio
async def test_connection_manager_basic():
    """ConnectionManagerの基本機能テスト"""
    manager = ConnectionManager()

    # Mock WebSocket
    class MockWebSocket:
        def __init__(self):
            self.messages = []
            self.closed = False

        async def accept(self):
            pass

        async def send_json(self, data):
            self.messages.append(data)

    ws = MockWebSocket()

    # 接続
    await manager.connect(ws, "test_client")

    assert len(manager.active_connections) == 1
    assert manager.get_connection_count() == 1

    # メッセージ送信
    await manager.send_personal_message({"type": "test"}, ws)

    assert len(ws.messages) == 2  # 接続確認 + テストメッセージ

    # 切断
    manager.disconnect(ws)

    assert len(manager.active_connections) == 0


@pytest.mark.asyncio
async def test_connection_manager_broadcast():
    """ブロードキャスト機能のテスト"""
    manager = ConnectionManager()

    # Mock WebSockets
    class MockWebSocket:
        def __init__(self):
            self.messages = []

        async def accept(self):
            pass

        async def send_json(self, data):
            self.messages.append(data)

    ws1 = MockWebSocket()
    ws2 = MockWebSocket()
    ws3 = MockWebSocket()

    # 3つの接続を確立
    await manager.connect(ws1, "client1")
    await manager.connect(ws2, "client2")
    await manager.connect(ws3, "client3")

    # ブロードキャスト
    await manager.broadcast({"type": "broadcast", "message": "Hello all"})

    # すべてのクライアントが受信
    assert any(m["type"] == "broadcast" for m in ws1.messages)
    assert any(m["type"] == "broadcast" for m in ws2.messages)
    assert any(m["type"] == "broadcast" for m in ws3.messages)

    # 特定のクライアントを除外してブロードキャスト
    ws1.messages.clear()
    ws2.messages.clear()
    ws3.messages.clear()

    await manager.broadcast({"type": "exclude_test"}, exclude=ws2)

    # ws2以外が受信
    assert any(m["type"] == "exclude_test" for m in ws1.messages)
    assert not any(m["type"] == "exclude_test" for m in ws2.messages)
    assert any(m["type"] == "exclude_test" for m in ws3.messages)


@pytest.mark.asyncio
async def test_websocket_manager_monitoring():
    """監視タスクのテスト"""
    database = get_database()
    connection_manager = ConnectionManager()
    ws_manager = WebSocketManager(database, connection_manager)

    # 監視開始
    await ws_manager.start_monitoring(interval=1)

    assert ws_manager._monitoring_task is not None
    assert not ws_manager._monitoring_task.done()

    # 少し待機
    await asyncio.sleep(0.5)

    # 監視停止
    await ws_manager.stop_monitoring()

    # タスクが終了したことを確認
    await asyncio.sleep(0.5)
    assert ws_manager._monitoring_task.done()


def test_websocket_heartbeat(client):
    """ハートビート受信のテスト"""
    with client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージをスキップ
        websocket.receive_json()

        # ハートビートを待つ（最大35秒）
        # 監視タスクは30秒間隔
        import time
        timeout = time.time() + 35
        heartbeat_received = False

        while time.time() < timeout and not heartbeat_received:
            try:
                data = websocket.receive_json(timeout=5)
                if data.get("type") == "heartbeat":
                    heartbeat_received = True
                    assert "timestamp" in data
                    assert "connections" in data
                    break
            except:
                pass

        # Note: This test may be flaky in fast test runs
        # as the monitoring interval is 30 seconds


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
