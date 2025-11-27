#!/usr/bin/env python3
"""
Email Notification Client

SMTP経由でEmail通知を送信
"""

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from .models import Notification, NotificationLevel, EmailNotificationConfig

logger = logging.getLogger(__name__)


class EmailClient:
    """Email通知クライアント"""

    # レベル別の色コード（HTML用）
    LEVEL_COLORS = {
        NotificationLevel.INFO: "#3498db",  # 青
        NotificationLevel.SUCCESS: "#2ecc71",  # 緑
        NotificationLevel.WARNING: "#f39c12",  # オレンジ
        NotificationLevel.ERROR: "#e74c3c",  # 赤
        NotificationLevel.CRITICAL: "#c0392b",  # 濃い赤
    }

    # レベル別のラベル
    LEVEL_LABELS = {
        NotificationLevel.INFO: "情報",
        NotificationLevel.SUCCESS: "成功",
        NotificationLevel.WARNING: "警告",
        NotificationLevel.ERROR: "エラー",
        NotificationLevel.CRITICAL: "重大",
    }

    def __init__(self, config: EmailNotificationConfig):
        """
        初期化

        Args:
            config: Email設定
        """
        self.config = config

    async def send_notification(self, notification: Notification) -> bool:
        """
        通知を送信

        Args:
            notification: 通知データ

        Returns:
            成功した場合True
        """
        if not self.config.enabled or not self.config.to_emails:
            logger.warning("Email notification is disabled or no recipients configured")
            return False

        if not all([
            self.config.smtp_host,
            self.config.smtp_user,
            self.config.smtp_password,
            self.config.from_email,
        ]):
            logger.error("Email configuration is incomplete")
            return False

        try:
            msg = self._build_message(notification)

            # SMTP接続
            with smtplib.SMTP(
                self.config.smtp_host, self.config.smtp_port
            ) as server:
                if self.config.use_tls:
                    server.starttls()

                server.login(self.config.smtp_user, self.config.smtp_password)

                # 送信
                server.send_message(msg)

            logger.info(f"Sent email notification: {notification.title}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False

    def _build_message(self, notification: Notification) -> MIMEMultipart:
        """
        メールメッセージを構築

        Args:
            notification: 通知データ

        Returns:
            メールメッセージ
        """
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[Tech Auto-Adopter] {notification.title}"
        msg["From"] = self.config.from_email
        msg["To"] = ", ".join(self.config.to_emails)

        # プレーンテキスト
        text_content = self._build_text_content(notification)
        text_part = MIMEText(text_content, "plain", "utf-8")

        # HTML
        html_content = self._build_html_content(notification)
        html_part = MIMEText(html_content, "html", "utf-8")

        msg.attach(text_part)
        msg.attach(html_part)

        return msg

    def _build_text_content(self, notification: Notification) -> str:
        """プレーンテキスト本文を構築"""
        level_label = self.LEVEL_LABELS.get(notification.level, "情報")

        content = f"""
Tech Auto-Adopter 通知

レベル: {level_label}
タイトル: {notification.title}
タイムスタンプ: {notification.timestamp.isoformat()}

メッセージ:
{notification.message}
"""

        if notification.metadata:
            content += "\n\n詳細情報:\n"
            for key, value in notification.metadata.items():
                content += f"- {key.replace('_', ' ').title()}: {value}\n"

        return content

    def _build_html_content(self, notification: Notification) -> str:
        """HTML本文を構築"""
        level_label = self.LEVEL_LABELS.get(notification.level, "情報")
        color = self.LEVEL_COLORS.get(notification.level, "#3498db")

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            background: {color};
            color: white;
            padding: 15px;
            border-radius: 5px 5px 0 0;
        }}
        .content {{
            background: #f9f9f9;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 0 0 5px 5px;
        }}
        .badge {{
            display: inline-block;
            padding: 3px 8px;
            background: {color};
            color: white;
            border-radius: 3px;
            font-size: 12px;
            font-weight: bold;
        }}
        .metadata {{
            margin-top: 15px;
            padding: 10px;
            background: white;
            border-left: 3px solid {color};
        }}
        .metadata-item {{
            margin: 5px 0;
        }}
        .footer {{
            margin-top: 20px;
            padding-top: 10px;
            border-top: 1px solid #ddd;
            font-size: 12px;
            color: #666;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h2 style="margin: 0;">{notification.title}</h2>
        <span class="badge">{level_label}</span>
    </div>
    <div class="content">
        <p style="white-space: pre-wrap;">{notification.message}</p>
"""

        if notification.metadata:
            html += '<div class="metadata"><strong>詳細情報:</strong>'
            for key, value in notification.metadata.items():
                html += f'''
                <div class="metadata-item">
                    <strong>{key.replace("_", " ").title()}:</strong> {value}
                </div>
                '''
            html += "</div>"

        html += f"""
    </div>
    <div class="footer">
        <p>Tech Auto-Adopter | {notification.timestamp.strftime("%Y-%m-%d %H:%M:%S")}</p>
    </div>
</body>
</html>
"""

        return html
