#!/usr/bin/env python3
"""
Notification Data Models

通知システムのデータモデル定義
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class NotificationLevel(str, Enum):
    """通知レベル"""

    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class NotificationType(str, Enum):
    """通知タイプ"""

    HIGH_SCORE_CANDIDATE = "high_score_candidate"
    AUTO_ADOPTED = "auto_adopted"
    DAILY_SUMMARY = "daily_summary"
    ERROR_ALERT = "error_alert"
    SYSTEM_STATUS = "system_status"
    QUOTA_ALERT = "quota_alert"  # YouTube API Quota警告


class Notification(BaseModel):
    """通知データモデル"""

    title: str = Field(..., description="通知タイトル")
    message: str = Field(..., description="通知メッセージ")
    level: NotificationLevel = Field(
        default=NotificationLevel.INFO, description="通知レベル"
    )
    notification_type: NotificationType = Field(..., description="通知タイプ")
    metadata: dict[str, Any] = Field(default_factory=dict, description="メタデータ")
    timestamp: datetime = Field(default_factory=datetime.now, description="タイムスタンプ")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class SlackNotificationConfig(BaseModel):
    """Slack通知設定"""

    enabled: bool = Field(default=False, description="Slack通知有効化")
    webhook_url: str | None = Field(None, description="Webhook URL")
    channel: str | None = Field(None, description="デフォルトチャンネル")
    username: str = Field(default="Tech Auto-Adopter", description="ボット名")
    icon_emoji: str = Field(default=":robot_face:", description="アイコン絵文字")


class EmailNotificationConfig(BaseModel):
    """Email通知設定"""

    enabled: bool = Field(default=False, description="Email通知有効化")
    smtp_host: str | None = Field(None, description="SMTPホスト")
    smtp_port: int = Field(default=587, description="SMTPポート")
    smtp_user: str | None = Field(None, description="SMTPユーザー")
    smtp_password: str | None = Field(None, description="SMTPパスワード")
    from_email: str | None = Field(None, description="送信元メールアドレス")
    to_emails: list[str] = Field(default_factory=list, description="送信先メールアドレス")
    use_tls: bool = Field(default=True, description="TLS使用")


class NotificationConfig(BaseModel):
    """通知システム設定"""

    slack: SlackNotificationConfig = Field(
        default_factory=SlackNotificationConfig, description="Slack設定"
    )
    email: EmailNotificationConfig = Field(
        default_factory=EmailNotificationConfig, description="Email設定"
    )
    min_level: NotificationLevel = Field(
        default=NotificationLevel.INFO, description="最小通知レベル"
    )
    high_score_threshold: float = Field(
        default=70.0, description="高スコア候補の閾値"
    )
    daily_summary_enabled: bool = Field(
        default=True, description="デイリーサマリー有効化"
    )
