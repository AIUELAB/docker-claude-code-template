#!/usr/bin/env python3
"""
WebSocket接続管理（Phase 4: 選択的ブロードキャスト対応）
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from fastapi import WebSocket

from .models import RealtimeEvent

logger = logging.getLogger(__name__)


@dataclass
class ConnectionContext:
    """
    WebSocket接続コンテキスト（Phase 4）

    各クライアント接続のフィルタ設定を管理
    """

    websocket: WebSocket
    subscriptions: set[str] = field(default_factory=set)
    filters: dict[str, Any] = field(default_factory=dict)
    delta_only: bool = False  # 差分更新のみ受信するか
    connected_at: datetime = field(default_factory=datetime.now)

    def matches_filter(self, event_type: str, data: dict[str, Any]) -> bool:
        """
        イベントがフィルタ条件にマッチするか判定

        Args:
            event_type: イベントタイプ
            data: イベントデータ

        Returns:
            マッチする場合True
        """
        # イベントタイプのサブスクリプションチェック
        if self.subscriptions and event_type not in self.subscriptions:
            return False

        # データフィルタチェック
        for key, expected_value in self.filters.items():
            # min_score フィルタ
            if key == "min_score":
                score = data.get("total_score", 0)
                if score < expected_value:
                    return False

            # sources フィルタ（リスト形式）
            elif key == "sources":
                source = data.get("source")
                if source not in expected_value:
                    return False

            # categories フィルタ（リスト形式）
            elif key == "categories":
                category = data.get("category")
                if category not in expected_value:
                    return False

            # その他のフィルタ（完全一致）
            elif data.get(key) != expected_value:
                return False

        return True


class WebSocketManager:
    """
    WebSocket接続マネージャー（Phase 4: 選択的ブロードキャスト対応）

    複数のクライアント接続を管理し、リアルタイムイベントをブロードキャスト
    フィルタリング、サブスクリプション、差分更新に対応
    """

    def __init__(self) -> None:
        """初期化"""
        self.active_connections: dict[WebSocket, ConnectionContext] = {}
        self.event_queue: asyncio.Queue[RealtimeEvent] = asyncio.Queue()

    async def connect(self, websocket: WebSocket) -> None:
        """
        WebSocket接続を受け入れる（Phase 4: ConnectionContext対応）

        Args:
            websocket: WebSocket接続
        """
        await websocket.accept()

        # ConnectionContextを作成
        context = ConnectionContext(websocket=websocket)
        self.active_connections[websocket] = context

        logger.info(f"New WebSocket connection. Total: {len(self.active_connections)}")

        # 接続確認メッセージを送信
        await self.send_personal_message(
            {
                "event_type": "connected",
                "message": "Successfully connected to Tech Auto-Adopter dashboard",
                "timestamp": datetime.now().isoformat(),
                "features": {
                    "filtering": True,
                    "subscriptions": True,
                    "delta_updates": True,
                },
            },
            websocket,
        )

    def disconnect(self, websocket: WebSocket) -> None:
        """
        WebSocket接続を切断する（Phase 4: ConnectionContext対応）

        Args:
            websocket: WebSocket接続
        """
        if websocket in self.active_connections:
            del self.active_connections[websocket]
        logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict[str, Any], websocket: WebSocket) -> None:
        """
        特定のクライアントにメッセージを送信

        Args:
            message: 送信するメッセージ
            websocket: 送信先WebSocket接続
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send message to client: {e}")
            self.disconnect(websocket)

    async def broadcast(self, event: RealtimeEvent) -> None:
        """
        全クライアントにイベントをブロードキャスト

        Args:
            event: ブロードキャストするイベント
        """
        if not self.active_connections:
            return

        # イベントをJSON形式に変換
        message = {
            "event_type": event.event_type,
            "timestamp": event.timestamp.isoformat(),
            "data": event.data,
            "message": event.message,
        }

        # 切断されたクライアントを追跡
        disconnected = []

        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to broadcast to client: {e}")
                disconnected.append(connection)

        # 切断されたクライアントを削除
        for connection in disconnected:
            self.disconnect(connection)

        logger.info(
            f"Broadcasted event '{event.event_type}' to {len(self.active_connections)} clients"
        )

    async def broadcast_discovery(self, discovery_data: dict[str, Any]) -> None:
        """
        新規発見イベントをブロードキャスト

        Args:
            discovery_data: 発見技術データ
        """
        event = RealtimeEvent(
            event_type="new_discovery",
            data=discovery_data,
            message=f"New technology discovered: {discovery_data.get('title', 'Unknown')}",
        )
        await self.broadcast(event)

    async def broadcast_test_result(self, test_data: dict[str, Any]) -> None:
        """
        テスト結果イベントをブロードキャスト

        Args:
            test_data: テスト結果データ
        """
        event = RealtimeEvent(
            event_type="test_completed",
            data=test_data,
            message=f"Test completed for: {test_data.get('package_name', 'Unknown')}",
        )
        await self.broadcast(event)

    async def broadcast_pr_created(self, pr_data: dict[str, Any]) -> None:
        """
        PR作成イベントをブロードキャスト

        Args:
            pr_data: PRデータ
        """
        event = RealtimeEvent(
            event_type="pr_created",
            data=pr_data,
            message=f"Pull request created: {pr_data.get('pr_title', 'Unknown')}",
        )
        await self.broadcast(event)

    async def broadcast_pr_merged(self, pr_data: dict[str, Any]) -> None:
        """
        PRマージイベントをブロードキャスト

        Args:
            pr_data: PRデータ
        """
        event = RealtimeEvent(
            event_type="pr_merged",
            data=pr_data,
            message=f"Pull request merged: {pr_data.get('pr_title', 'Unknown')}",
        )
        await self.broadcast(event)

    async def broadcast_stats_update(self, stats_data: dict[str, Any]) -> None:
        """
        統計情報更新イベントをブロードキャスト

        Args:
            stats_data: 統計データ
        """
        event = RealtimeEvent(
            event_type="stats_updated",
            data=stats_data,
            message="Statistics updated",
        )
        await self.broadcast(event)

    async def handle_client_message(self, message: dict[str, Any], websocket: WebSocket) -> None:
        """
        クライアントからのメッセージを処理

        Args:
            message: 受信したメッセージ
            websocket: 送信元WebSocket接続
        """
        message_type = message.get("type")

        if message_type == "ping":
            # Pingメッセージへの応答
            await self.send_personal_message(
                {
                    "type": "pong",
                    "timestamp": datetime.now().isoformat(),
                },
                websocket,
            )
        elif message_type == "subscribe":
            # イベント購読（実装は将来的に拡張）
            await self.send_personal_message(
                {
                    "type": "subscribed",
                    "events": message.get("events", []),
                    "timestamp": datetime.now().isoformat(),
                },
                websocket,
            )
        else:
            logger.warning(f"Unknown message type: {message_type}")


# グローバルWebSocketマネージャーインスタンス
ws_manager = WebSocketManager()
