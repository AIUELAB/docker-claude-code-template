#!/usr/bin/env python3
"""
ML Monitoring Alert System

ML監視システムのアラート通知機能

Features:
- 複数のアラートチャネル（Email, Slack, Webhook）
- アラートルール設定・管理
- アラート集約・重複防止
- エスカレーション機能
- アラート履歴管理
"""

import json
import logging
import os
import smtplib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from enum import Enum
from pathlib import Path
from typing import Any
from urllib import request as url_request

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AlertChannel(Enum):
    """アラートチャネル"""

    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    LOG = "log"


class AlertSeverity(Enum):
    """アラート深刻度"""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AlertRule:
    """アラートルール"""

    name: str
    metric_name: str
    threshold: float
    comparison: str  # ">", "<", ">=", "<=", "==", "!="
    severity: AlertSeverity
    channels: list[AlertChannel]
    cooldown_minutes: int = 60  # 同じアラートの最小間隔
    enabled: bool = True


@dataclass
class Alert:
    """アラート"""

    rule_name: str
    severity: AlertSeverity
    message: str
    predictor_name: str
    timestamp: datetime
    metric_name: str
    metric_value: float
    threshold: float
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """辞書に変換"""
        return {
            "rule_name": self.rule_name,
            "severity": self.severity.value,
            "message": self.message,
            "predictor_name": self.predictor_name,
            "timestamp": self.timestamp.isoformat(),
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "threshold": self.threshold,
            "details": self.details,
        }


class AlertChannelHandler(ABC):
    """アラートチャネルハンドラー基底クラス"""

    @abstractmethod
    def send(self, alert: Alert) -> bool:
        """アラート送信"""
        pass


class EmailAlertHandler(AlertChannelHandler):
    """Emailアラートハンドラー"""

    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        from_email: str,
        to_emails: list[str],
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        """
        初期化

        Args:
            smtp_server: SMTPサーバー
            smtp_port: SMTPポート
            from_email: 送信元メール
            to_emails: 送信先メール（リスト）
            username: SMTP認証ユーザー名
            password: SMTP認証パスワード
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.from_email = from_email
        self.to_emails = to_emails
        self.username = username or from_email
        self.password = password

    def send(self, alert: Alert) -> bool:
        """Emailでアラート送信"""
        try:
            # メッセージ作成
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[{alert.severity.value.upper()}] ML Alert: {alert.rule_name}"
            msg["From"] = self.from_email
            msg["To"] = ", ".join(self.to_emails)

            # HTML本文
            html_body = f"""
            <html>
            <body>
                <h2 style="color: {'red' if alert.severity in [AlertSeverity.ERROR, AlertSeverity.CRITICAL] else 'orange'};">
                    ML Monitoring Alert
                </h2>
                <table border="1" cellpadding="5" style="border-collapse: collapse;">
                    <tr><th>Severity</th><td>{alert.severity.value.upper()}</td></tr>
                    <tr><th>Rule</th><td>{alert.rule_name}</td></tr>
                    <tr><th>Predictor</th><td>{alert.predictor_name}</td></tr>
                    <tr><th>Message</th><td>{alert.message}</td></tr>
                    <tr><th>Metric</th><td>{alert.metric_name}</td></tr>
                    <tr><th>Value</th><td>{alert.metric_value:.4f}</td></tr>
                    <tr><th>Threshold</th><td>{alert.threshold:.4f}</td></tr>
                    <tr><th>Timestamp</th><td>{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</td></tr>
                </table>
                <h3>Details</h3>
                <pre>{json.dumps(alert.details, indent=2)}</pre>
            </body>
            </html>
            """

            msg.attach(MIMEText(html_body, "html"))

            # SMTP送信
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.password:
                    server.starttls()
                    server.login(self.username, self.password)
                server.send_message(msg)

            logger.info(f"Email alert sent: {alert.rule_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False


class SlackAlertHandler(AlertChannelHandler):
    """Slackアラートハンドラー"""

    def __init__(self, webhook_url: str) -> None:
        """
        初期化

        Args:
            webhook_url: Slack Webhook URL
        """
        self.webhook_url = webhook_url

    def send(self, alert: Alert) -> bool:
        """Slackにアラート送信"""
        try:
            # 色設定
            color_map = {
                AlertSeverity.INFO: "#36a64f",
                AlertSeverity.WARNING: "#ff9900",
                AlertSeverity.ERROR: "#ff0000",
                AlertSeverity.CRITICAL: "#8b0000",
            }

            # Slack payload
            payload = {
                "attachments": [
                    {
                        "color": color_map.get(alert.severity, "#808080"),
                        "title": f"[{alert.severity.value.upper()}] ML Alert: {alert.rule_name}",
                        "text": alert.message,
                        "fields": [
                            {"title": "Predictor", "value": alert.predictor_name, "short": True},
                            {"title": "Metric", "value": alert.metric_name, "short": True},
                            {"title": "Value", "value": f"{alert.metric_value:.4f}", "short": True},
                            {
                                "title": "Threshold",
                                "value": f"{alert.threshold:.4f}",
                                "short": True,
                            },
                        ],
                        "footer": "ML Monitoring System",
                        "ts": int(alert.timestamp.timestamp()),
                    }
                ]
            }

            # HTTP POST
            req = url_request.Request(
                self.webhook_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )

            with url_request.urlopen(req) as response:
                if response.status == 200:
                    logger.info(f"Slack alert sent: {alert.rule_name}")
                    return True
                else:
                    logger.error(f"Slack alert failed with status {response.status}")
                    return False

        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False


class WebhookAlertHandler(AlertChannelHandler):
    """Webhookアラートハンドラー"""

    def __init__(self, webhook_url: str, headers: dict[str, str] | None = None) -> None:
        """
        初期化

        Args:
            webhook_url: Webhook URL
            headers: HTTPヘッダー
        """
        self.webhook_url = webhook_url
        self.headers = headers or {"Content-Type": "application/json"}

    def send(self, alert: Alert) -> bool:
        """Webhookでアラート送信"""
        try:
            # HTTP POST
            req = url_request.Request(
                self.webhook_url,
                data=json.dumps(alert.to_dict()).encode("utf-8"),
                headers=self.headers,
            )

            with url_request.urlopen(req) as response:
                if response.status == 200:
                    logger.info(f"Webhook alert sent: {alert.rule_name}")
                    return True
                else:
                    logger.error(f"Webhook alert failed with status {response.status}")
                    return False

        except Exception as e:
            logger.error(f"Failed to send Webhook alert: {e}")
            return False


class LogAlertHandler(AlertChannelHandler):
    """ログアラートハンドラー"""

    def send(self, alert: Alert) -> bool:
        """ログにアラート出力"""
        level_map = {
            AlertSeverity.INFO: logging.INFO,
            AlertSeverity.WARNING: logging.WARNING,
            AlertSeverity.ERROR: logging.ERROR,
            AlertSeverity.CRITICAL: logging.CRITICAL,
        }

        logger.log(
            level_map.get(alert.severity, logging.INFO),
            f"[{alert.severity.value.upper()}] {alert.rule_name}: {alert.message} "
            f"(predictor={alert.predictor_name}, metric={alert.metric_name}, "
            f"value={alert.metric_value:.4f}, threshold={alert.threshold:.4f})",
        )
        return True


class MLAlertManager:
    """MLアラートマネージャー"""

    def __init__(self, project_root: str = ".") -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.rules: list[AlertRule] = []
        self.handlers: dict[AlertChannel, AlertChannelHandler] = {}
        self.alert_history: list[Alert] = []
        self._last_alert_times: dict[str, datetime] = {}

        # デフォルトハンドラー追加（ログ）
        self.add_handler(AlertChannel.LOG, LogAlertHandler())

    def add_rule(self, rule: AlertRule) -> None:
        """アラートルール追加"""
        self.rules.append(rule)
        logger.info(f"Added alert rule: {rule.name}")

    def add_handler(self, channel: AlertChannel, handler: AlertChannelHandler) -> None:
        """アラートハンドラー追加"""
        self.handlers[channel] = handler
        logger.info(f"Added alert handler: {channel.value}")

    def evaluate_rules(self, predictor_name: str, metrics: dict[str, float]) -> list[Alert]:
        """ルール評価とアラート生成"""
        alerts = []

        for rule in self.rules:
            if not rule.enabled:
                continue

            if rule.metric_name not in metrics:
                continue

            metric_value = metrics[rule.metric_name]

            # 条件評価
            triggered = self._evaluate_condition(metric_value, rule.threshold, rule.comparison)

            if triggered:
                # クールダウンチェック
                if self._is_in_cooldown(rule.name, rule.cooldown_minutes):
                    logger.debug(f"Alert in cooldown: {rule.name}")
                    continue

                # アラート作成
                alert = Alert(
                    rule_name=rule.name,
                    severity=rule.severity,
                    message=f"{rule.name}: {rule.metric_name} {rule.comparison} {rule.threshold}",
                    predictor_name=predictor_name,
                    timestamp=datetime.now(),
                    metric_name=rule.metric_name,
                    metric_value=metric_value,
                    threshold=rule.threshold,
                    details={"metrics": metrics},
                )

                # アラート送信
                self._send_alert(alert, rule.channels)
                alerts.append(alert)

                # 履歴に追加
                self.alert_history.append(alert)
                self._last_alert_times[rule.name] = datetime.now()

        return alerts

    def _evaluate_condition(self, value: float, threshold: float, comparison: str) -> bool:
        """条件評価"""
        if comparison == ">":
            return value > threshold
        elif comparison == "<":
            return value < threshold
        elif comparison == ">=":
            return value >= threshold
        elif comparison == "<=":
            return value <= threshold
        elif comparison == "==":
            return abs(value - threshold) < 1e-6
        elif comparison == "!=":
            return abs(value - threshold) >= 1e-6
        else:
            logger.warning(f"Unknown comparison operator: {comparison}")
            return False

    def _is_in_cooldown(self, rule_name: str, cooldown_minutes: int) -> bool:
        """クールダウン中かチェック"""
        if rule_name not in self._last_alert_times:
            return False

        last_time = self._last_alert_times[rule_name]
        elapsed_minutes = (datetime.now() - last_time).total_seconds() / 60
        return elapsed_minutes < cooldown_minutes

    def _send_alert(self, alert: Alert, channels: list[AlertChannel]) -> None:
        """アラート送信"""
        for channel in channels:
            handler = self.handlers.get(channel)
            if handler:
                try:
                    handler.send(alert)
                except Exception as e:
                    logger.error(f"Failed to send alert via {channel.value}: {e}")
            else:
                logger.warning(f"No handler for channel: {channel.value}")

    def get_alert_summary(self, hours: int = 24) -> dict[str, Any]:
        """アラートサマリー取得"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_alerts = [a for a in self.alert_history if a.timestamp >= cutoff_time]

        severity_counts = {}
        for severity in AlertSeverity:
            severity_counts[severity.value] = sum(
                1 for a in recent_alerts if a.severity == severity
            )

        return {
            "total_alerts": len(recent_alerts),
            "by_severity": severity_counts,
            "recent_alerts": [a.to_dict() for a in recent_alerts[-10:]],
        }


def create_default_alert_manager(project_root: str = ".") -> MLAlertManager:
    """デフォルトアラートマネージャー作成"""
    manager = MLAlertManager(project_root=project_root)

    # デフォルトルール追加
    manager.add_rule(
        AlertRule(
            name="high_error_rate",
            metric_name="error_rate",
            threshold=0.2,
            comparison=">",
            severity=AlertSeverity.WARNING,
            channels=[AlertChannel.LOG],
            cooldown_minutes=60,
        )
    )

    manager.add_rule(
        AlertRule(
            name="model_degradation",
            metric_name="mae",
            threshold=10.0,
            comparison=">",
            severity=AlertSeverity.ERROR,
            channels=[AlertChannel.LOG],
            cooldown_minutes=120,
        )
    )

    # 環境変数からSlack Webhook URL取得
    slack_webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if slack_webhook_url:
        manager.add_handler(AlertChannel.SLACK, SlackAlertHandler(slack_webhook_url))
        # Slackチャネルを既存ルールに追加
        for rule in manager.rules:
            if AlertChannel.SLACK not in rule.channels:
                rule.channels.append(AlertChannel.SLACK)

    return manager


# 使用例
if __name__ == "__main__":
    manager = create_default_alert_manager()

    # テストメトリクス
    test_metrics = {
        "error_rate": 0.25,  # 閾値超過
        "mae": 5.0,
        "rmse": 7.0,
    }

    # ルール評価
    alerts = manager.evaluate_rules("test_predictor", test_metrics)
    print(f"Generated {len(alerts)} alerts")

    # サマリー表示
    summary = manager.get_alert_summary()
    print(json.dumps(summary, indent=2))
