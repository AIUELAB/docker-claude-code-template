#!/usr/bin/env python3
"""
Alert Channels for UnifiedFailureDatabase

Implementations of various alert channels:
- SlackChannel: Slack webhook integration
- DiscordChannel: Discord webhook integration
- EmailChannel: SMTP email integration
"""

import asyncio
import logging
import smtplib
from dataclasses import dataclass, field
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

import aiohttp

from .alert_manager import Alert, AlertChannel

logger = logging.getLogger(__name__)


# ============================================
# Slack Channel
# ============================================


@dataclass
class SlackConfig:
    """Slack設定"""

    webhook_url: str
    channel: str = "#alerts"
    username: str = "UnifiedFailureDB Bot"
    icon_emoji: str = ":rotating_light:"
    mention_users: list[str] = field(default_factory=list)


class SlackChannel(AlertChannel):
    """
    Slackチャネル

    Slack Webhook APIを使用してメッセージ送信
    """

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.slack_config = SlackConfig(
            webhook_url=config["webhook_url"],
            channel=config.get("channel", "#alerts"),
            username=config.get("username", "UnifiedFailureDB Bot"),
            icon_emoji=config.get("icon_emoji", ":rotating_light:"),
            mention_users=config.get("mention_users", []),
        )

    async def send(self, alert: Alert) -> bool:
        """
        Slackにアラート送信

        Args:
            alert: 送信するアラート

        Returns:
            bool: 送信成功したらTrue
        """
        try:
            payload = self.format_message(alert)

            # Add mentions if configured
            if self.slack_config.mention_users:
                mentions = " ".join(self.slack_config.mention_users)
                payload["text"] = f"{mentions}\n{payload.get('text', '')}"

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.slack_config.webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    if response.status == 200:
                        logger.info(f"Slack alert sent successfully: {alert.id}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Slack API error {response.status}: {error_text}")
                        return False

        except TimeoutError:
            logger.error("Slack request timed out")
            return False
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False

    async def test_connection(self) -> bool:
        """
        Slack接続テスト

        Returns:
            bool: 接続成功したらTrue
        """
        try:
            test_payload = {
                "username": self.slack_config.username,
                "icon_emoji": self.slack_config.icon_emoji,
                "text": "✅ Slack connection test successful!",
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.slack_config.webhook_url,
                    json=test_payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    return response.status == 200

        except Exception as e:
            logger.error(f"Slack connection test failed: {e}")
            return False

    def format_message(self, alert: Alert) -> dict[str, Any]:
        """
        Slack用メッセージフォーマット

        Args:
            alert: フォーマットするアラート

        Returns:
            Slack webhook payload
        """
        payload = alert.to_slack_format()

        # Override with configured values
        payload["channel"] = self.slack_config.channel
        payload["username"] = self.slack_config.username
        payload["icon_emoji"] = self.slack_config.icon_emoji

        return payload


# ============================================
# Discord Channel
# ============================================


@dataclass
class DiscordConfig:
    """Discord設定"""

    webhook_url: str
    username: str = "UnifiedFailureDB Bot"
    avatar_url: str | None = None
    mention_roles: list[str] = field(default_factory=list)


class DiscordChannel(AlertChannel):
    """
    Discordチャネル

    Discord Webhook APIを使用してメッセージ送信
    """

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.discord_config = DiscordConfig(
            webhook_url=config["webhook_url"],
            username=config.get("username", "UnifiedFailureDB Bot"),
            avatar_url=config.get("avatar_url"),
            mention_roles=config.get("mention_roles", []),
        )

    async def send(self, alert: Alert) -> bool:
        """
        Discordにアラート送信

        Args:
            alert: 送信するアラート

        Returns:
            bool: 送信成功したらTrue
        """
        try:
            payload = self.format_message(alert)

            # Add role mentions if configured
            if self.discord_config.mention_roles:
                mentions = " ".join(self.discord_config.mention_roles)
                payload["content"] = mentions

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.discord_config.webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    if response.status in (200, 204):
                        logger.info(f"Discord alert sent successfully: {alert.id}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Discord API error {response.status}: {error_text}")
                        return False

        except TimeoutError:
            logger.error("Discord request timed out")
            return False
        except Exception as e:
            logger.error(f"Failed to send Discord alert: {e}")
            return False

    async def test_connection(self) -> bool:
        """
        Discord接続テスト

        Returns:
            bool: 接続成功したらTrue
        """
        try:
            test_payload = {
                "username": self.discord_config.username,
                "content": "✅ Discord connection test successful!",
            }

            if self.discord_config.avatar_url:
                test_payload["avatar_url"] = self.discord_config.avatar_url

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.discord_config.webhook_url,
                    json=test_payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    return response.status in (200, 204)

        except Exception as e:
            logger.error(f"Discord connection test failed: {e}")
            return False

    def format_message(self, alert: Alert) -> dict[str, Any]:
        """
        Discord用メッセージフォーマット

        Args:
            alert: フォーマットするアラート

        Returns:
            Discord webhook payload
        """
        payload = alert.to_discord_format()

        # Override with configured values
        payload["username"] = self.discord_config.username

        if self.discord_config.avatar_url:
            payload["avatar_url"] = self.discord_config.avatar_url

        return payload


# ============================================
# Email Channel
# ============================================


@dataclass
class EmailConfig:
    """Email設定"""

    smtp_host: str
    smtp_username: str
    smtp_password: str
    from_address: str
    smtp_port: int = 587
    to_addresses: list[str] = field(default_factory=list)
    cc_addresses: list[str] = field(default_factory=list)
    use_tls: bool = True


class EmailChannel(AlertChannel):
    """
    Emailチャネル

    SMTP経由でメール送信
    """

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.email_config = EmailConfig(
            smtp_host=config["smtp_host"],
            smtp_username=config["smtp_username"],
            smtp_password=config["smtp_password"],
            from_address=config["from_address"],
            smtp_port=config.get("smtp_port", 587),
            to_addresses=config.get("to_addresses", []),
            cc_addresses=config.get("cc_addresses", []),
            use_tls=config.get("use_tls", True),
        )

    async def send(self, alert: Alert) -> bool:
        """
        Emailでアラート送信

        Args:
            alert: 送信するアラート

        Returns:
            bool: 送信成功したらTrue
        """
        try:
            # Run in thread pool (SMTP is blocking)
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self._send_email_sync, alert)
            return result

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False

    def _send_email_sync(self, alert: Alert) -> bool:
        """
        同期的にメール送信（スレッドプールで実行）

        Args:
            alert: 送信するアラート

        Returns:
            bool: 送信成功したらTrue
        """
        try:
            subject, html_body = alert.to_email_format()

            # Create message
            msg = MIMEMultipart("alternative")
            msg["From"] = self.email_config.from_address
            msg["To"] = ", ".join(self.email_config.to_addresses)
            msg["Subject"] = subject

            if self.email_config.cc_addresses:
                msg["Cc"] = ", ".join(self.email_config.cc_addresses)

            # Add HTML body
            html_part = MIMEText(html_body, "html")
            msg.attach(html_part)

            # Connect and send
            if self.email_config.use_tls:
                server = smtplib.SMTP(self.email_config.smtp_host, self.email_config.smtp_port)
                server.starttls()
            else:
                server = smtplib.SMTP(self.email_config.smtp_host, self.email_config.smtp_port)

            server.login(self.email_config.smtp_username, self.email_config.smtp_password)

            # Send to all recipients
            recipients = self.email_config.to_addresses + self.email_config.cc_addresses
            server.sendmail(self.email_config.from_address, recipients, msg.as_string())
            server.quit()

            logger.info(f"Email alert sent successfully: {alert.id}")
            return True

        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return False
        except Exception as e:
            logger.error(f"Email send error: {e}")
            return False

    async def test_connection(self) -> bool:
        """
        Email接続テスト

        Returns:
            bool: 接続成功したらTrue
        """
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self._test_connection_sync)
            return result

        except Exception as e:
            logger.error(f"Email connection test failed: {e}")
            return False

    def _test_connection_sync(self) -> bool:
        """
        同期的に接続テスト

        Returns:
            bool: 接続成功したらTrue
        """
        try:
            if self.email_config.use_tls:
                server = smtplib.SMTP(self.email_config.smtp_host, self.email_config.smtp_port)
                server.starttls()
            else:
                server = smtplib.SMTP(self.email_config.smtp_host, self.email_config.smtp_port)

            server.login(self.email_config.smtp_username, self.email_config.smtp_password)
            server.quit()

            return True

        except Exception:
            return False

    def format_message(self, alert: Alert) -> tuple[str, str]:
        """
        Email用メッセージフォーマット

        Args:
            alert: フォーマットするアラート

        Returns:
            (subject, html_body)
        """
        return alert.to_email_format()
