#!/usr/bin/env python3
"""
Alert Manager for UnifiedFailureDatabase

Real-time alert system with multiple channel support:
- Slack notifications
- Discord notifications
- Email notifications
- Rule-based filtering
- Alert history tracking
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from .failure_database import (
    FailureSeverity,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


# ============================================
# Enums and Constants
# ============================================


class AlertStatus(Enum):
    """アラート送信ステータス"""

    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    PENDING = "pending"


class AlertChannelType(Enum):
    """アラートチャネルタイプ"""

    SLACK = "slack"
    DISCORD = "discord"
    EMAIL = "email"


# ============================================
# Data Models
# ============================================


@dataclass
class TimeRange:
    """時間範囲"""

    start: str  # HH:MM format
    end: str  # HH:MM format

    def is_in_range(self, dt: datetime) -> bool:
        """指定時刻が範囲内か判定"""
        time_str = dt.strftime("%H:%M")
        return self.start <= time_str <= self.end


@dataclass
class AlertRule:
    """
    アラートルール

    失敗がこのルールにマッチする場合、指定されたチャネルにアラート送信
    """

    id: str
    name: str
    description: str

    # フィルタ条件
    sources: list[SourceSystem] | None = None
    severities: list[FailureSeverity] | None = None
    failure_types: list[str] | None = None
    tag_patterns: list[str] | None = None

    # 時間条件
    time_ranges: list[TimeRange] | None = None

    # アクション
    channels: list[str] = field(default_factory=list)
    priority: int = 0
    enabled: bool = True

    # オプション
    cooldown_seconds: int | None = None
    custom_message_template: str | None = None

    def matches(self, failure: UnifiedFailureEntry) -> bool:
        """失敗がこのルールにマッチするか判定"""
        if not self.enabled:
            return False

        # ソースフィルタ
        if self.sources and failure.source not in self.sources:
            return False

        # 重要度フィルタ
        if self.severities and failure.severity not in self.severities:
            return False

        # 失敗タイプフィルタ
        if self.failure_types and failure.failure_type not in self.failure_types:
            return False

        # タグパターンフィルタ
        if self.tag_patterns:
            failure_tags = set(failure.tags)
            if not any(pattern in failure_tags for pattern in self.tag_patterns):
                return False

        # 時間範囲フィルタ
        if self.time_ranges:
            now = datetime.now()
            if not any(tr.is_in_range(now) for tr in self.time_ranges):
                return False

        return True


@dataclass
class Alert:
    """
    アラートメッセージ

    送信されるアラートの情報を保持
    """

    id: str
    failure: UnifiedFailureEntry
    rule: AlertRule
    severity: FailureSeverity
    title: str
    message: str
    timestamp: datetime
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_slack_format(self) -> dict[str, Any]:
        """Slack用にフォーマット"""
        color_map = {
            FailureSeverity.CRITICAL: "danger",
            FailureSeverity.HIGH: "#f97316",
            FailureSeverity.MEDIUM: "warning",
            FailureSeverity.LOW: "good",
        }

        return {
            "username": "UnifiedFailureDB Bot",
            "icon_emoji": ":rotating_light:",
            "attachments": [
                {
                    "color": color_map.get(self.severity, "warning"),
                    "title": self.title,
                    "fields": [
                        {
                            "title": "Source",
                            "value": self.failure.source.value.upper(),
                            "short": True,
                        },
                        {"title": "Type", "value": self.failure.failure_type, "short": True},
                        {"title": "Severity", "value": self.severity.value.upper(), "short": True},
                        {
                            "title": "Timestamp",
                            "value": self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                            "short": True,
                        },
                        {"title": "Description", "value": self.message, "short": False},
                    ],
                    "footer": "UnifiedFailureDatabase",
                    "ts": int(self.timestamp.timestamp()),
                }
            ],
        }

    def to_discord_format(self) -> dict[str, Any]:
        """Discord用にフォーマット"""
        color_map = {
            FailureSeverity.CRITICAL: 15158332,  # Red
            FailureSeverity.HIGH: 16737280,  # Orange
            FailureSeverity.MEDIUM: 15258880,  # Yellow
            FailureSeverity.LOW: 2263842,  # Green
        }

        return {
            "username": "UnifiedFailureDB Bot",
            "embeds": [
                {
                    "title": self.title,
                    "color": color_map.get(self.severity, 15258880),
                    "fields": [
                        {
                            "name": "Source",
                            "value": self.failure.source.value.upper(),
                            "inline": True,
                        },
                        {"name": "Type", "value": self.failure.failure_type, "inline": True},
                        {"name": "Severity", "value": self.severity.value.upper(), "inline": True},
                        {"name": "Description", "value": self.message, "inline": False},
                    ],
                    "timestamp": self.timestamp.isoformat(),
                    "footer": {"text": "UnifiedFailureDatabase"},
                }
            ],
        }

    def to_email_format(self) -> tuple[str, str]:
        """Email用にフォーマット (subject, html_body)"""
        severity_colors = {
            FailureSeverity.CRITICAL: "#ef4444",
            FailureSeverity.HIGH: "#f97316",
            FailureSeverity.MEDIUM: "#eab308",
            FailureSeverity.LOW: "#22c55e",
        }

        severity_bg = {
            FailureSeverity.CRITICAL: "#fef2f2",
            FailureSeverity.HIGH: "#fff7ed",
            FailureSeverity.MEDIUM: "#fefce8",
            FailureSeverity.LOW: "#f0fdf4",
        }

        subject = f"[{self.severity.value.upper()}] {self.title}"

        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
        }}
        .alert {{
            border-left: 4px solid {severity_colors.get(self.severity, "#999")};
            background: {severity_bg.get(self.severity, "#f9f9f9")};
            padding: 20px;
            margin: 20px 0;
        }}
        .alert h2 {{
            margin-top: 0;
            color: {severity_colors.get(self.severity, "#999")};
        }}
        .field {{
            margin: 10px 0;
        }}
        .label {{
            font-weight: bold;
            display: inline-block;
            width: 120px;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            font-size: 0.9em;
            color: #666;
        }}
    </style>
</head>
<body>
    <div class="alert">
        <h2>🚨 {self.title}</h2>
        <div class="field">
            <span class="label">Source:</span>
            <span>{self.failure.source.value.upper()}</span>
        </div>
        <div class="field">
            <span class="label">Type:</span>
            <span>{self.failure.failure_type}</span>
        </div>
        <div class="field">
            <span class="label">Severity:</span>
            <span>{self.severity.value.upper()}</span>
        </div>
        <div class="field">
            <span class="label">Timestamp:</span>
            <span>{self.timestamp.strftime("%Y-%m-%d %H:%M:%S")}</span>
        </div>
        <div class="field">
            <span class="label">Description:</span>
            <span>{self.message}</span>
        </div>
        {self._format_tags()}
    </div>
    <div class="footer">
        <p>This alert was sent by UnifiedFailureDatabase</p>
        <p>Alert ID: {self.id}</p>
    </div>
</body>
</html>
"""
        return subject, html_body

    def _format_tags(self) -> str:
        """タグをHTMLフォーマット"""
        if not self.failure.tags:
            return ""

        tags_html = ", ".join(f"<code>{tag}</code>" for tag in self.failure.tags)
        return f"""
        <div class="field">
            <span class="label">Tags:</span>
            <span>{tags_html}</span>
        </div>
"""


@dataclass
class AlertHistoryEntry:
    """アラート履歴エントリー"""

    id: str
    failure_id: str
    rule_id: str
    channel: str
    status: AlertStatus
    sent_at: datetime
    error_message: str | None = None
    retry_count: int = 0


@dataclass
class AlertResult:
    """アラート送信結果"""

    channel: str
    success: bool
    error_message: str | None = None
    retry_count: int = 0


# ============================================
# Alert Channel Base Class
# ============================================


class AlertChannel(ABC):
    """
    アラートチャネル抽象基底クラス

    各チャネル（Slack、Discord、Email）の共通インターフェース
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.enabled = config.get("enabled", True)

    @abstractmethod
    async def send(self, alert: Alert) -> bool:
        """
        アラート送信

        Args:
            alert: 送信するアラート

        Returns:
            bool: 送信成功したらTrue
        """
        pass

    @abstractmethod
    async def test_connection(self) -> bool:
        """
        接続テスト

        Returns:
            bool: 接続成功したらTrue
        """
        pass

    @abstractmethod
    def format_message(self, alert: Alert) -> Any:
        """
        チャネル固有のメッセージフォーマット

        Args:
            alert: フォーマットするアラート

        Returns:
            チャネル固有のメッセージ形式
        """
        pass


# ============================================
# Alert Manager Configuration
# ============================================


@dataclass
class AlertConfig:
    """アラートマネージャー設定"""

    enabled: bool = True
    cooldown_seconds: int = 300
    max_retries: int = 3
    retry_delay_seconds: int = 5
    default_channels: list[str] = field(default_factory=list)
    rate_limit_per_minute: int = 10


# ============================================
# Alert Manager
# ============================================


class AlertManager:
    """
    アラートマネージャー

    失敗検出時にルールに基づいてアラートを送信
    """

    def __init__(
        self, database: UnifiedFailureDatabase, config: AlertConfig = AlertConfig()
    ) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
            config: アラート設定
        """
        self.database = database
        self.config = config
        self.rules: list[AlertRule] = []
        self.channels: dict[str, AlertChannel] = {}
        self.history: list[AlertHistoryEntry] = []

        # クールダウン管理（失敗ID → 最終送信時刻）
        self._cooldown_cache: dict[str, datetime] = {}

        # レート制限
        self._sent_count_per_minute: int = 0
        self._last_minute_reset: datetime = datetime.now()

        logger.info("AlertManager initialized")

    def register_channel(self, name: str, channel: AlertChannel) -> None:
        """
        アラートチャネルを登録

        Args:
            name: チャネル名 ("slack", "discord", "email")
            channel: AlertChannelインスタンス
        """
        self.channels[name] = channel
        logger.info(f"Registered alert channel: {name}")

    def add_rule(self, rule: AlertRule) -> None:
        """
        アラートルールを追加

        Args:
            rule: AlertRuleインスタンス
        """
        self.rules.append(rule)
        # 優先度でソート（高い方が先）
        self.rules.sort(key=lambda r: r.priority, reverse=True)
        logger.info(f"Added alert rule: {rule.name} (priority: {rule.priority})")

    def remove_rule(self, rule_id: str) -> bool:
        """
        アラートルールを削除

        Args:
            rule_id: ルールID

        Returns:
            bool: 削除成功したらTrue
        """
        original_count = len(self.rules)
        self.rules = [r for r in self.rules if r.id != rule_id]
        removed = len(self.rules) < original_count

        if removed:
            logger.info(f"Removed alert rule: {rule_id}")

        return removed

    def get_rules(self) -> list[AlertRule]:
        """全ルールを取得"""
        return self.rules.copy()

    def get_history(self, limit: int = 100) -> list[AlertHistoryEntry]:
        """
        アラート履歴を取得

        Args:
            limit: 取得件数

        Returns:
            アラート履歴リスト
        """
        return self.history[-limit:]

    async def process_failure(self, failure: UnifiedFailureEntry) -> list[AlertResult]:
        """
        失敗を処理し、必要に応じてアラート送信

        Args:
            failure: 処理する失敗エントリー

        Returns:
            各チャネルへの送信結果リスト
        """
        if not self.config.enabled:
            logger.debug("Alert system is disabled")
            return []

        # クールダウンチェック
        if self._is_in_cooldown(failure.id):
            logger.debug(f"Failure {failure.id} is in cooldown period")
            return []

        # レート制限チェック
        if not self._check_rate_limit():
            logger.warning("Alert rate limit exceeded")
            return []

        # マッチするルールを検索
        matched_rules = [rule for rule in self.rules if rule.matches(failure)]

        if not matched_rules:
            logger.debug(f"No rules matched for failure {failure.id}")
            return []

        logger.info(f"Processing failure {failure.id} with {len(matched_rules)} rules")

        # アラート送信
        results = []
        for rule in matched_rules:
            alert = self._create_alert(failure, rule)
            result = await self.send_alert(alert, rule.channels)
            results.extend(result)

        # クールダウン記録
        self._record_cooldown(failure.id)

        return results

    async def send_alert(self, alert: Alert, channels: list[str]) -> list[AlertResult]:
        """
        指定されたチャネルにアラート送信

        Args:
            alert: 送信するアラート
            channels: チャネル名リスト

        Returns:
            各チャネルへの送信結果
        """
        results = []

        for channel_name in channels:
            channel = self.channels.get(channel_name)

            if not channel:
                logger.warning(f"Channel not found: {channel_name}")
                results.append(
                    AlertResult(
                        channel=channel_name, success=False, error_message="Channel not registered"
                    )
                )
                continue

            if not channel.enabled:
                logger.debug(f"Channel {channel_name} is disabled")
                continue

            # リトライ付き送信
            success, error_msg, retry_count = await self._send_with_retry(channel, alert)

            result = AlertResult(
                channel=channel_name,
                success=success,
                error_message=error_msg,
                retry_count=retry_count,
            )
            results.append(result)

            # 履歴記録
            self._record_history(alert, channel_name, success, error_msg, retry_count)

        return results

    async def _send_with_retry(
        self, channel: AlertChannel, alert: Alert
    ) -> tuple[bool, str | None, int]:
        """
        リトライ付きアラート送信

        Returns:
            (success, error_message, retry_count)
        """
        retry_count = 0

        for attempt in range(self.config.max_retries):
            try:
                success = await channel.send(alert)

                if success:
                    return True, None, retry_count

                retry_count += 1

                if attempt < self.config.max_retries - 1:
                    await asyncio.sleep(self.config.retry_delay_seconds)

            except Exception as e:
                logger.error(f"Alert send failed (attempt {attempt + 1}): {e}")
                retry_count += 1

                if attempt < self.config.max_retries - 1:
                    await asyncio.sleep(self.config.retry_delay_seconds)
                else:
                    return False, str(e), retry_count

        return False, "Max retries exceeded", retry_count

    def _create_alert(self, failure: UnifiedFailureEntry, rule: AlertRule) -> Alert:
        """アラートオブジェクトを作成"""
        severity_emoji = {
            FailureSeverity.CRITICAL: "🚨",
            FailureSeverity.HIGH: "⚠️",
            FailureSeverity.MEDIUM: "⚡",
            FailureSeverity.LOW: "ℹ️",
        }

        emoji = severity_emoji.get(failure.severity, "❗")
        title = f"{emoji} {failure.severity.value.upper()} Failure Detected"

        # カスタムメッセージテンプレートがあれば使用
        if rule.custom_message_template:
            message = rule.custom_message_template.format(
                source=failure.source.value,
                type=failure.failure_type,
                description=failure.description,
            )
        else:
            message = failure.description

        return Alert(
            id=str(uuid.uuid4()),
            failure=failure,
            rule=rule,
            severity=failure.severity,
            title=title,
            message=message,
            timestamp=datetime.now(),
            metadata={"rule_name": rule.name},
        )

    def _is_in_cooldown(self, failure_id: str) -> bool:
        """クールダウン期間中か判定"""
        if failure_id not in self._cooldown_cache:
            return False

        last_sent = self._cooldown_cache[failure_id]
        cooldown_period = timedelta(seconds=self.config.cooldown_seconds)

        return datetime.now() - last_sent < cooldown_period

    def _record_cooldown(self, failure_id: str) -> None:
        """クールダウン記録"""
        self._cooldown_cache[failure_id] = datetime.now()

        # 古いエントリーをクリーンアップ（1時間以上前）
        cutoff = datetime.now() - timedelta(hours=1)
        self._cooldown_cache = {fid: ts for fid, ts in self._cooldown_cache.items() if ts > cutoff}

    def _check_rate_limit(self) -> bool:
        """レート制限チェック"""
        now = datetime.now()

        # 1分毎にカウンターリセット
        if (now - self._last_minute_reset).total_seconds() >= 60:
            self._sent_count_per_minute = 0
            self._last_minute_reset = now

        if self._sent_count_per_minute >= self.config.rate_limit_per_minute:
            return False

        self._sent_count_per_minute += 1
        return True

    def _record_history(
        self, alert: Alert, channel: str, success: bool, error_message: str | None, retry_count: int
    ) -> None:
        """アラート履歴を記録"""
        entry = AlertHistoryEntry(
            id=str(uuid.uuid4()),
            failure_id=alert.failure.id,
            rule_id=alert.rule.id,
            channel=channel,
            status=AlertStatus.SUCCESS if success else AlertStatus.FAILED,
            sent_at=datetime.now(),
            error_message=error_message,
            retry_count=retry_count,
        )

        self.history.append(entry)

        # 履歴は最大1000件まで保持
        if len(self.history) > 1000:
            self.history = self.history[-1000:]

        logger.info(
            f"Alert sent to {channel}: "
            f"{'SUCCESS' if success else 'FAILED'} "
            f"(retries: {retry_count})"
        )
