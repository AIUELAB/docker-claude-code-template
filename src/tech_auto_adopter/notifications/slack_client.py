#!/usr/bin/env python3
"""
Slack Notification Client

Slack Webhook経由で通知を送信
"""

import httpx
import logging
from typing import Any

from .models import Notification, NotificationLevel, SlackNotificationConfig

logger = logging.getLogger(__name__)


class SlackClient:
    """Slack通知クライアント"""

    # レベル別の色コード
    LEVEL_COLORS = {
        NotificationLevel.INFO: "#36a64f",  # 緑
        NotificationLevel.SUCCESS: "#2eb886",  # 濃い緑
        NotificationLevel.WARNING: "#ff9900",  # オレンジ
        NotificationLevel.ERROR: "#ff0000",  # 赤
        NotificationLevel.CRITICAL: "#8b0000",  # 濃い赤
    }

    # レベル別の絵文字
    LEVEL_EMOJIS = {
        NotificationLevel.INFO: ":information_source:",
        NotificationLevel.SUCCESS: ":white_check_mark:",
        NotificationLevel.WARNING: ":warning:",
        NotificationLevel.ERROR: ":x:",
        NotificationLevel.CRITICAL: ":rotating_light:",
    }

    def __init__(self, config: SlackNotificationConfig):
        """
        初期化

        Args:
            config: Slack設定
        """
        self.config = config
        self.client = httpx.AsyncClient(timeout=10.0)

    async def send_notification(self, notification: Notification) -> bool:
        """
        通知を送信

        Args:
            notification: 通知データ

        Returns:
            成功した場合True
        """
        if not self.config.enabled or not self.config.webhook_url:
            logger.warning("Slack notification is disabled or webhook URL is not set")
            return False

        try:
            payload = self._build_payload(notification)
            response = await self.client.post(
                self.config.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()

            logger.info(f"Sent Slack notification: {notification.title}")
            return True

        except httpx.HTTPError as e:
            logger.error(f"Failed to send Slack notification: {e}")
            return False

    def _build_payload(self, notification: Notification) -> dict[str, Any]:
        """
        Slack Webhookペイロードを構築

        Args:
            notification: 通知データ

        Returns:
            ペイロード
        """
        emoji = self.LEVEL_EMOJIS.get(
            notification.level, ":information_source:"
        )
        color = self.LEVEL_COLORS.get(notification.level, "#36a64f")

        # 基本的なattachment
        attachment: dict[str, Any] = {
            "color": color,
            "title": f"{emoji} {notification.title}",
            "text": notification.message,
            "ts": int(notification.timestamp.timestamp()),
            "footer": "Tech Auto-Adopter",
        }

        # メタデータがある場合はfieldsに追加
        if notification.metadata:
            fields = []
            for key, value in notification.metadata.items():
                fields.append(
                    {
                        "title": key.replace("_", " ").title(),
                        "value": str(value),
                        "short": len(str(value)) < 40,
                    }
                )
            attachment["fields"] = fields

        payload = {
            "username": self.config.username,
            "icon_emoji": self.config.icon_emoji,
            "attachments": [attachment],
        }

        # チャンネル指定がある場合
        if self.config.channel:
            payload["channel"] = self.config.channel

        return payload

    async def close(self):
        """クライアントをクローズ"""
        await self.client.aclose()
