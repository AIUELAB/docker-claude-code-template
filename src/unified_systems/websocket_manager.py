#!/usr/bin/env python3
"""
WebSocket Manager for UnifiedFailureDatabase

リアルタイム更新機能:
- 新規失敗通知
- ダッシュボード自動更新
- 接続管理
- ブロードキャスト機能
"""

import asyncio
import logging
from datetime import datetime
from typing import Any

from fastapi import WebSocket

from .failure_database import (
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    WebSocket接続マネージャー

    複数のクライアント接続を管理し、ブロードキャスト機能を提供
    """

    def __init__(self) -> None:
        """初期化"""
        self.active_connections: list[WebSocket] = []
        self.connection_info: dict[WebSocket, dict[str, Any]] = {}
        logger.info("ConnectionManager initialized")

    async def connect(self, websocket: WebSocket, client_id: str | None = None) -> None:
        """
        クライアント接続を確立

        Args:
            websocket: WebSocketインスタンス
            client_id: クライアント識別子
        """
        await websocket.accept()
        self.active_connections.append(websocket)

        self.connection_info[websocket] = {
            "client_id": client_id or f"client_{len(self.active_connections)}",
            "connected_at": datetime.now().isoformat(),
            "messages_sent": 0,
        }

        logger.info(
            f"Client connected: {self.connection_info[websocket]['client_id']} "
            f"(Total: {len(self.active_connections)})"
        )

        # 接続確認メッセージ送信
        await self.send_personal_message(
            {
                "type": "connection_established",
                "client_id": self.connection_info[websocket]["client_id"],
                "timestamp": datetime.now().isoformat(),
                "message": "WebSocket接続が確立されました",
            },
            websocket,
        )

    def disconnect(self, websocket: WebSocket) -> None:
        """
        クライアント接続を切断

        Args:
            websocket: WebSocketインスタンス
        """
        if websocket in self.active_connections:
            client_info = self.connection_info.get(websocket, {})
            client_id = client_info.get("client_id", "unknown")

            self.active_connections.remove(websocket)
            self.connection_info.pop(websocket, None)

            logger.info(
                f"Client disconnected: {client_id} " f"(Remaining: {len(self.active_connections)})"
            )

    async def send_personal_message(self, message: dict[str, Any], websocket: WebSocket) -> None:
        """
        特定のクライアントにメッセージ送信

        Args:
            message: 送信するメッセージ（辞書）
            websocket: 送信先WebSocket
        """
        try:
            await websocket.send_json(message)
            if websocket in self.connection_info:
                self.connection_info[websocket]["messages_sent"] += 1
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: dict[str, Any], exclude: WebSocket | None = None) -> None:
        """
        全クライアントにメッセージをブロードキャスト

        Args:
            message: ブロードキャストするメッセージ
            exclude: 除外するWebSocket（オプション）
        """
        disconnected = []

        for connection in self.active_connections:
            if connection == exclude:
                continue

            try:
                await connection.send_json(message)
                if connection in self.connection_info:
                    self.connection_info[connection]["messages_sent"] += 1
            except Exception as e:
                logger.error(f"Failed to broadcast to client: {e}")
                disconnected.append(connection)

        # 切断されたクライアントを削除
        for connection in disconnected:
            self.disconnect(connection)

        if message.get("type") not in ["heartbeat", "statistics_update"]:
            logger.debug(
                f"Broadcasted message type '{message.get('type')}' "
                f"to {len(self.active_connections)} clients"
            )

    def get_connection_count(self) -> int:
        """アクティブな接続数を取得"""
        return len(self.active_connections)

    def get_connection_stats(self) -> dict[str, Any]:
        """接続統計を取得"""
        return {
            "active_connections": len(self.active_connections),
            "clients": [
                {
                    "client_id": info["client_id"],
                    "connected_at": info["connected_at"],
                    "messages_sent": info["messages_sent"],
                }
                for info in self.connection_info.values()
            ],
        }


class WebSocketManager:
    """
    WebSocketマネージャー

    失敗データベースと統合し、リアルタイム更新を提供
    """

    def __init__(
        self,
        database: UnifiedFailureDatabase,
        connection_manager: ConnectionManager,
    ) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
            connection_manager: ConnectionManager インスタンス
        """
        self.database = database
        self.connection_manager = connection_manager
        self._monitoring_task: asyncio.Task | None = None
        self._last_check = datetime.now()

        logger.info("WebSocketManager initialized")

    async def notify_new_failure(self, failure: UnifiedFailureEntry) -> None:
        """
        新規失敗をクライアントに通知

        Args:
            failure: 失敗エントリー
        """
        message = {
            "type": "new_failure",
            "timestamp": datetime.now().isoformat(),
            "failure": {
                "id": failure.id,
                "source": failure.source.value,
                "failure_type": failure.failure_type,
                "description": failure.description,
                "severity": failure.severity.value,
                "timestamp": failure.timestamp,
                "tags": failure.tags,
            },
        }

        await self.connection_manager.broadcast(message)
        logger.info(f"Notified new failure: {failure.id}")

    async def notify_statistics_update(self) -> None:
        """統計情報更新を通知"""
        stats = self.database.get_statistics()

        message = {
            "type": "statistics_update",
            "timestamp": datetime.now().isoformat(),
            "statistics": stats,
        }

        await self.connection_manager.broadcast(message)

    async def notify_failure_resolved(self, failure_id: str) -> None:
        """
        失敗解決を通知

        Args:
            failure_id: 解決された失敗のID
        """
        failure = self.database.get_failure(failure_id)

        if failure:
            message = {
                "type": "failure_resolved",
                "timestamp": datetime.now().isoformat(),
                "failure_id": failure_id,
                "resolved_at": failure.resolved_at,
            }

            await self.connection_manager.broadcast(message)
            logger.info(f"Notified failure resolved: {failure_id}")

    async def send_heartbeat(self) -> None:
        """ハートビート送信"""
        message = {
            "type": "heartbeat",
            "timestamp": datetime.now().isoformat(),
            "connections": self.connection_manager.get_connection_count(),
        }

        await self.connection_manager.broadcast(message)

    async def start_monitoring(self, interval: int = 30) -> None:
        """
        定期的な統計更新監視を開始

        Args:
            interval: 更新間隔（秒）
        """
        logger.info(f"Starting monitoring with {interval}s interval")

        async def monitor() -> None:
            while True:
                try:
                    await asyncio.sleep(interval)

                    # 統計更新通知
                    if self.connection_manager.get_connection_count() > 0:
                        await self.notify_statistics_update()

                    # ハートビート
                    await self.send_heartbeat()

                except asyncio.CancelledError:
                    logger.info("Monitoring task cancelled")
                    break
                except Exception as e:
                    logger.error(f"Monitoring error: {e}")

        self._monitoring_task = asyncio.create_task(monitor())

    async def stop_monitoring(self) -> None:
        """監視タスクを停止"""
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass

            logger.info("Monitoring stopped")

    async def handle_client_message(self, websocket: WebSocket, data: dict[str, Any]) -> None:
        """
        クライアントからのメッセージを処理

        Args:
            websocket: クライアントのWebSocket
            data: 受信データ
        """
        message_type = data.get("type")

        if message_type == "subscribe":
            # 購読設定
            filters = data.get("filters", {})
            logger.info(f"Client subscribed with filters: {filters}")

            await self.connection_manager.send_personal_message(
                {
                    "type": "subscription_confirmed",
                    "timestamp": datetime.now().isoformat(),
                    "filters": filters,
                },
                websocket,
            )

        elif message_type == "get_statistics":
            # 統計情報リクエスト
            stats = self.database.get_statistics()
            await self.connection_manager.send_personal_message(
                {
                    "type": "statistics",
                    "timestamp": datetime.now().isoformat(),
                    "data": stats,
                },
                websocket,
            )

        elif message_type == "get_recent_failures":
            # 最近の失敗リクエスト
            limit = data.get("limit", 10)
            failures = self.database.query_failures(limit=limit)

            await self.connection_manager.send_personal_message(
                {
                    "type": "recent_failures",
                    "timestamp": datetime.now().isoformat(),
                    "failures": [
                        {
                            "id": f.id,
                            "source": f.source.value,
                            "failure_type": f.failure_type,
                            "description": f.description,
                            "severity": f.severity.value,
                            "timestamp": f.timestamp,
                        }
                        for f in failures
                    ],
                },
                websocket,
            )

        elif message_type == "ping":
            # Ping応答
            await self.connection_manager.send_personal_message(
                {
                    "type": "pong",
                    "timestamp": datetime.now().isoformat(),
                },
                websocket,
            )

        else:
            logger.warning(f"Unknown message type: {message_type}")
