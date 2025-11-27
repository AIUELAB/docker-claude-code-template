#!/usr/bin/env python3
"""
OpenAI Cost Tracking Webhook Manager

Webhook管理システム
イベントベースの通知機能を提供
"""

import hashlib
import hmac
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import requests


class WebhookEvent(str, Enum):
    """Webhookイベントタイプ"""

    USAGE_CREATED = "usage.created"
    BUDGET_WARNING = "budget.warning"
    BUDGET_DANGER = "budget.danger"
    BUDGET_CRITICAL = "budget.critical"
    DAILY_SUMMARY = "daily.summary"
    WEEKLY_SUMMARY = "weekly.summary"
    COST_THRESHOLD = "cost.threshold"
    PROJECT_CREATED = "project.created"


@dataclass
class Webhook:
    """Webhook定義"""

    id: int
    url: str
    events: list[WebhookEvent]
    secret: str | None = None
    is_active: bool = True
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    headers: dict[str, str] = field(default_factory=dict)
    retry_count: int = 3
    timeout: int = 10


@dataclass
class WebhookDelivery:
    """Webhook配信記録"""

    id: int
    webhook_id: int
    event_type: WebhookEvent
    payload: dict[str, Any]
    status_code: int | None = None
    response_body: str | None = None
    error_message: str | None = None
    delivered_at: str = field(default_factory=lambda: datetime.now().isoformat())
    retry_attempt: int = 0


class WebhookManager:
    """Webhook管理クラス"""

    def __init__(self, project_root: Path | None = None) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = project_root or Path.cwd()
        self.db_path = self.project_root / ".openai_cost" / "webhooks.db"
        self._init_database()
        self._executor = ThreadPoolExecutor(max_workers=5)

    def _init_database(self) -> None:
        """データベース初期化"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(str(self.db_path)) as conn:
            # Webhooks テーブル
            conn.execute("""
                CREATE TABLE IF NOT EXISTS webhooks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    events TEXT NOT NULL,
                    secret TEXT,
                    is_active INTEGER DEFAULT 1,
                    description TEXT,
                    created_at TEXT NOT NULL,
                    headers TEXT,
                    retry_count INTEGER DEFAULT 3,
                    timeout INTEGER DEFAULT 10
                )
            """)

            # Webhook配信履歴テーブル
            conn.execute("""
                CREATE TABLE IF NOT EXISTS webhook_deliveries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    webhook_id INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    status_code INTEGER,
                    response_body TEXT,
                    error_message TEXT,
                    delivered_at TEXT NOT NULL,
                    retry_attempt INTEGER DEFAULT 0,
                    FOREIGN KEY (webhook_id) REFERENCES webhooks (id)
                )
            """)

            conn.commit()

    def create_webhook(
        self,
        url: str,
        events: list[WebhookEvent],
        secret: str | None = None,
        description: str = "",
        headers: dict[str, str] | None = None,
        retry_count: int = 3,
        timeout: int = 10,
    ) -> Webhook:
        """
        Webhookを作成

        Args:
            url: Webhook URL
            events: 購読するイベントリスト
            secret: 署名検証用シークレット
            description: 説明
            headers: カスタムヘッダー
            retry_count: リトライ回数
            timeout: タイムアウト秒数

        Returns:
            作成されたWebhook
        """
        with sqlite3.connect(str(self.db_path)) as conn:
            cursor = conn.execute(
                """
                INSERT INTO webhooks (
                    url, events, secret, description, created_at,
                    headers, retry_count, timeout
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    url,
                    json.dumps([e.value for e in events]),
                    secret,
                    description,
                    datetime.now().isoformat(),
                    json.dumps(headers or {}),
                    retry_count,
                    timeout,
                ),
            )
            conn.commit()
            webhook_id = cursor.lastrowid

        return Webhook(
            id=webhook_id,
            url=url,
            events=events,
            secret=secret,
            description=description,
            headers=headers or {},
            retry_count=retry_count,
            timeout=timeout,
        )

    def list_webhooks(self, active_only: bool = True) -> list[Webhook]:
        """
        Webhook一覧を取得

        Args:
            active_only: アクティブなもののみ取得

        Returns:
            Webhookリスト
        """
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            query = "SELECT * FROM webhooks"
            if active_only:
                query += " WHERE is_active = 1"

            cursor = conn.execute(query)
            rows = cursor.fetchall()

        return [
            Webhook(
                id=row["id"],
                url=row["url"],
                events=[WebhookEvent(e) for e in json.loads(row["events"])],
                secret=row["secret"],
                is_active=bool(row["is_active"]),
                description=row["description"],
                created_at=row["created_at"],
                headers=json.loads(row["headers"]),
                retry_count=row["retry_count"],
                timeout=row["timeout"],
            )
            for row in rows
        ]

    def get_webhook(self, webhook_id: int) -> Webhook | None:
        """
        Webhookを取得

        Args:
            webhook_id: Webhook ID

        Returns:
            Webhook（存在しない場合None）
        """
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM webhooks WHERE id = ?", (webhook_id,))
            row = cursor.fetchone()

        if not row:
            return None

        return Webhook(
            id=row["id"],
            url=row["url"],
            events=[WebhookEvent(e) for e in json.loads(row["events"])],
            secret=row["secret"],
            is_active=bool(row["is_active"]),
            description=row["description"],
            created_at=row["created_at"],
            headers=json.loads(row["headers"]),
            retry_count=row["retry_count"],
            timeout=row["timeout"],
        )

    def update_webhook(
        self,
        webhook_id: int,
        url: str | None = None,
        events: list[WebhookEvent] | None = None,
        is_active: bool | None = None,
        description: str | None = None,
    ) -> bool:
        """
        Webhookを更新

        Args:
            webhook_id: Webhook ID
            url: 新しいURL
            events: 新しいイベントリスト
            is_active: アクティブ状態
            description: 新しい説明

        Returns:
            更新成功フラグ
        """
        updates = []
        params = []

        if url is not None:
            updates.append("url = ?")
            params.append(url)

        if events is not None:
            updates.append("events = ?")
            params.append(json.dumps([e.value for e in events]))

        if is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if is_active else 0)

        if description is not None:
            updates.append("description = ?")
            params.append(description)

        if not updates:
            return False

        params.append(webhook_id)
        # SECURITY NOTE: This f-string is safe from SQL injection.
        # updates contains only static strings ("url = ?", "events = ?", etc.)
        # and all user values are passed via the params list with parameterized queries.
        query = f"UPDATE webhooks SET {', '.join(updates)} WHERE id = ?"  # noqa: S608

        with sqlite3.connect(str(self.db_path)) as conn:
            cursor = conn.execute(query, params)
            conn.commit()

        return cursor.rowcount > 0

    def delete_webhook(self, webhook_id: int) -> bool:
        """
        Webhookを削除

        Args:
            webhook_id: Webhook ID

        Returns:
            削除成功フラグ
        """
        with sqlite3.connect(str(self.db_path)) as conn:
            cursor = conn.execute("DELETE FROM webhooks WHERE id = ?", (webhook_id,))
            conn.commit()

        return cursor.rowcount > 0

    def _generate_signature(self, payload: str, secret: str) -> str:
        """
        HMAC-SHA256署名を生成

        Args:
            payload: ペイロード文字列
            secret: シークレットキー

        Returns:
            16進数署名
        """
        return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

    def trigger_event(
        self, event_type: WebhookEvent, payload: dict[str, Any], async_delivery: bool = True
    ) -> list[WebhookDelivery]:
        """
        イベントをトリガーして該当するWebhookに配信

        Args:
            event_type: イベントタイプ
            payload: ペイロード
            async_delivery: 非同期配信

        Returns:
            配信記録リスト
        """
        webhooks = [w for w in self.list_webhooks() if event_type in w.events]

        deliveries = []
        for webhook in webhooks:
            if async_delivery:
                # 非同期配信
                self._executor.submit(self._deliver_webhook, webhook, event_type, payload)
                # 配信記録は非同期では返さない
            else:
                # 同期配信
                delivery = self._deliver_webhook(webhook, event_type, payload)
                deliveries.append(delivery)

        return deliveries

    def _deliver_webhook(
        self, webhook: Webhook, event_type: WebhookEvent, payload: dict[str, Any]
    ) -> WebhookDelivery:
        """
        Webhookを配信

        Args:
            webhook: Webhook定義
            event_type: イベントタイプ
            payload: ペイロード

        Returns:
            配信記録
        """
        # ペイロード準備
        full_payload = {
            "event": event_type.value,
            "timestamp": datetime.now().isoformat(),
            "data": payload,
        }
        payload_str = json.dumps(full_payload)

        # ヘッダー準備
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "OpenAI-Cost-Tracker-Webhook/1.2.0",
            **webhook.headers,
        }

        # 署名追加
        if webhook.secret:
            signature = self._generate_signature(payload_str, webhook.secret)
            headers["X-Webhook-Signature"] = signature

        # 配信試行（リトライ付き）
        delivery = WebhookDelivery(
            id=0, webhook_id=webhook.id, event_type=event_type, payload=full_payload
        )

        for attempt in range(webhook.retry_count):
            try:
                response = requests.post(
                    webhook.url, data=payload_str, headers=headers, timeout=webhook.timeout
                )

                delivery.status_code = response.status_code
                delivery.response_body = response.text[:1000]  # 最初の1000文字のみ
                delivery.retry_attempt = attempt

                if response.status_code < 400:
                    # 成功
                    break

                delivery.error_message = f"HTTP {response.status_code}"

            except requests.RequestException as e:
                delivery.error_message = str(e)
                delivery.retry_attempt = attempt

        # 配信記録をDBに保存
        with sqlite3.connect(str(self.db_path)) as conn:
            cursor = conn.execute(
                """
                INSERT INTO webhook_deliveries (
                    webhook_id, event_type, payload, status_code,
                    response_body, error_message, delivered_at, retry_attempt
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    webhook.id,
                    event_type.value,
                    json.dumps(full_payload),
                    delivery.status_code,
                    delivery.response_body,
                    delivery.error_message,
                    delivery.delivered_at,
                    delivery.retry_attempt,
                ),
            )
            conn.commit()
            delivery.id = cursor.lastrowid

        return delivery

    def get_delivery_history(
        self, webhook_id: int | None = None, limit: int = 100
    ) -> list[WebhookDelivery]:
        """
        配信履歴を取得

        Args:
            webhook_id: Webhook ID（指定しない場合は全て）
            limit: 取得件数

        Returns:
            配信履歴リスト
        """
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            if webhook_id:
                query = "SELECT * FROM webhook_deliveries WHERE webhook_id = ? ORDER BY delivered_at DESC LIMIT ?"
                cursor = conn.execute(query, (webhook_id, limit))
            else:
                query = "SELECT * FROM webhook_deliveries ORDER BY delivered_at DESC LIMIT ?"
                cursor = conn.execute(query, (limit,))

            rows = cursor.fetchall()

        return [
            WebhookDelivery(
                id=row["id"],
                webhook_id=row["webhook_id"],
                event_type=WebhookEvent(row["event_type"]),
                payload=json.loads(row["payload"]),
                status_code=row["status_code"],
                response_body=row["response_body"],
                error_message=row["error_message"],
                delivered_at=row["delivered_at"],
                retry_attempt=row["retry_attempt"],
            )
            for row in rows
        ]


# グローバルインスタンス
_webhook_manager: WebhookManager | None = None


def get_webhook_manager(project_root: Path | None = None) -> WebhookManager:
    """Webhook管理のシングルトン取得"""
    global _webhook_manager
    if _webhook_manager is None:
        _webhook_manager = WebhookManager(project_root)
    return _webhook_manager
