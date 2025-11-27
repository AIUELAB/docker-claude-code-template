"""
OpenAI API 予算アラートシステム

予算超過時の通知とアラート管理
"""

import json
import logging
import os
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

from .openai_cost_tracker import BudgetAlertLevel, OpenAICostTracker, get_cost_tracker


class AlertLevel(str, Enum):
    """アラートレベル"""

    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlertChannel(str, Enum):
    """通知チャネル"""

    DESKTOP = "desktop"
    LOG = "log"
    EMAIL = "email"
    SLACK = "slack"


@dataclass
class BudgetAlert:
    """予算アラート"""

    timestamp: str
    level: AlertLevel
    message: str
    current_cost_usd: float
    budget_usd: float
    usage_percentage: float
    channel: AlertChannel
    acknowledged: bool = False

    def to_dict(self) -> dict:
        """辞書に変換"""
        return asdict(self)


class BudgetAlertManager:
    """予算アラート管理"""

    def __init__(
        self,
        tracker: OpenAICostTracker,
        monthly_budget_usd: float,
        alert_thresholds: dict[str, float] | None = None,
    ) -> None:
        """
        初期化

        Args:
            tracker: コストトラッカー
            monthly_budget_usd: 月間予算（USD）
            alert_thresholds: アラート閾値（デフォルト: 75%, 90%, 100%）
        """
        self.tracker = tracker
        self.monthly_budget_usd = monthly_budget_usd

        # デフォルト閾値
        self.alert_thresholds = alert_thresholds or {
            "info": 75.0,  # 75%でINFO
            "warning": 90.0,  # 90%でWARNING
            "critical": 100.0,  # 100%でCRITICAL
        }

        # アラート履歴保存先
        self.alerts_dir = tracker.db_path.parent / "alerts"
        self.alerts_dir.mkdir(parents=True, exist_ok=True)
        self.alerts_file = self.alerts_dir / "alerts.jsonl"

        # ロガー設定
        self.logger = logging.getLogger("openai_budget_alerts")
        self._setup_logger()

        # 通知ハンドラー
        self.handlers: dict[AlertChannel, Callable] = {
            AlertChannel.LOG: self._handle_log_alert,
            AlertChannel.DESKTOP: self._handle_desktop_alert,
        }

        # Slack通知（オプション）
        self.slack_notifier = None
        self._init_slack_notifier()

    def _setup_logger(self) -> None:
        """ロガー設定"""
        if not self.logger.handlers:
            handler = logging.FileHandler(self.alerts_dir / "alerts.log")
            handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    def check_and_alert(self, hours: int = 24 * 30) -> BudgetAlert | None:
        """
        予算チェックとアラート発行

        Args:
            hours: 集計期間（デフォルト30日）

        Returns:
            発行されたアラート（なければNone）
        """
        # 予算状況取得
        status = self.tracker.get_budget_status(self.monthly_budget_usd, hours=hours)

        usage_percentage = status["used_percentage"]
        current_cost = status["used_usd"]

        # アラートレベル判定
        alert_level = None
        if usage_percentage >= self.alert_thresholds["critical"]:
            alert_level = AlertLevel.CRITICAL
        elif usage_percentage >= self.alert_thresholds["warning"]:
            alert_level = AlertLevel.WARNING
        elif usage_percentage >= self.alert_thresholds["info"]:
            alert_level = AlertLevel.INFO

        # アラート不要
        if alert_level is None:
            return None

        # アラート作成
        alert = BudgetAlert(
            timestamp=datetime.now().isoformat(),
            level=alert_level,
            message=self._create_alert_message(usage_percentage, current_cost),
            current_cost_usd=current_cost,
            budget_usd=self.monthly_budget_usd,
            usage_percentage=usage_percentage,
            channel=AlertChannel.LOG,  # デフォルトチャネル
        )

        # アラート発行
        self._send_alert(alert)

        return alert

    def _create_alert_message(self, usage_percentage: float, current_cost: float) -> str:
        """
        アラートメッセージ作成

        Args:
            usage_percentage: 使用率
            current_cost: 現在コスト

        Returns:
            メッセージ
        """
        if usage_percentage >= 100:
            return (
                f"🚨 予算超過！ "
                f"現在の使用率: {usage_percentage:.1f}% "
                f"（${current_cost:.4f} / ${self.monthly_budget_usd:.2f}）"
            )
        elif usage_percentage >= 90:
            return (
                f"⚠️ 予算の90%以上を使用しています "
                f"使用率: {usage_percentage:.1f}% "
                f"（${current_cost:.4f} / ${self.monthly_budget_usd:.2f}）"
            )
        else:
            return (
                f"⚡ 予算の75%以上を使用しています "
                f"使用率: {usage_percentage:.1f}% "
                f"（${current_cost:.4f} / ${self.monthly_budget_usd:.2f}）"
            )

    def _send_alert(self, alert: BudgetAlert) -> None:
        """
        アラート送信

        Args:
            alert: アラート
        """
        # ハンドラー実行
        handler = self.handlers.get(alert.channel)
        if handler:
            handler(alert)

        # 履歴保存
        self._save_alert(alert)

    def _handle_log_alert(self, alert: BudgetAlert) -> None:
        """
        ログアラート処理

        Args:
            alert: アラート
        """
        if alert.level == AlertLevel.CRITICAL:
            self.logger.critical(alert.message)
        elif alert.level == AlertLevel.WARNING:
            self.logger.warning(alert.message)
        else:
            self.logger.info(alert.message)

    def _handle_desktop_alert(self, alert: BudgetAlert) -> None:
        """
        デスクトップ通知処理

        Args:
            alert: アラート
        """
        try:
            # macOS用
            import subprocess

            subprocess.run(
                [
                    "osascript",
                    "-e",
                    f'display notification "{alert.message}" '
                    f'with title "OpenAI API 予算アラート" '
                    f'sound name "Glass"',
                ],
                check=False,
            )
        except Exception as e:
            self.logger.error(f"デスクトップ通知に失敗: {e}")

    def _save_alert(self, alert: BudgetAlert) -> None:
        """
        アラート履歴保存

        Args:
            alert: アラート
        """
        with open(self.alerts_file, "a") as f:
            f.write(json.dumps(alert.to_dict(), ensure_ascii=False) + "\n")

    def get_recent_alerts(
        self, hours: int = 24, level: AlertLevel | None = None
    ) -> list[BudgetAlert]:
        """
        最近のアラート取得

        Args:
            hours: 期間（時間）
            level: フィルタするレベル

        Returns:
            アラートリスト
        """
        if not self.alerts_file.exists():
            return []

        cutoff = datetime.now() - timedelta(hours=hours)
        alerts = []

        with open(self.alerts_file) as f:
            for line in f:
                try:
                    alert_data = json.loads(line.strip())
                    alert_time = datetime.fromisoformat(alert_data["timestamp"])

                    # 期間フィルタ
                    if alert_time < cutoff:
                        continue

                    # レベルフィルタ
                    if level and alert_data["level"] != level.value:
                        continue

                    alerts.append(BudgetAlert(**alert_data))

                except (json.JSONDecodeError, KeyError, ValueError):
                    continue

        return sorted(alerts, key=lambda a: a.timestamp, reverse=True)

    def acknowledge_alert(self, timestamp: str) -> None:
        """
        アラート確認済みにする

        Args:
            timestamp: アラートのタイムスタンプ
        """
        if not self.alerts_file.exists():
            return

        # 全アラート読み込み
        alerts = []
        with open(self.alerts_file) as f:
            for line in f:
                try:
                    alert_data = json.loads(line.strip())
                    if alert_data["timestamp"] == timestamp:
                        alert_data["acknowledged"] = True
                    alerts.append(alert_data)
                except (json.JSONDecodeError, KeyError):
                    continue

        # 再保存
        with open(self.alerts_file, "w") as f:
            for alert_data in alerts:
                f.write(json.dumps(alert_data, ensure_ascii=False) + "\n")

    def enable_desktop_notifications(self) -> None:
        """デスクトップ通知を有効化"""
        self.handlers[AlertChannel.DESKTOP] = self._handle_desktop_alert

    def disable_desktop_notifications(self) -> None:
        """デスクトップ通知を無効化"""
        if AlertChannel.DESKTOP in self.handlers:
            del self.handlers[AlertChannel.DESKTOP]

    def set_custom_handler(self, channel: AlertChannel, handler: Callable) -> None:
        """
        カスタムハンドラー設定

        Args:
            channel: チャネル
            handler: ハンドラー関数（引数: BudgetAlert）
        """
        self.handlers[channel] = handler

    def _init_slack_notifier(self) -> None:
        """Slack通知の初期化"""
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")
        if webhook_url:
            try:
                from .openai_slack_notifier import OpenAISlackNotifier

                self.slack_notifier = OpenAISlackNotifier(
                    tracker=self.tracker, webhook_url=webhook_url
                )
                self.handlers[AlertChannel.SLACK] = self._handle_slack_alert
                self.logger.info("Slack通知が有効化されました")
            except Exception as e:
                self.logger.warning(f"Slack通知の初期化に失敗: {e}")

    def _handle_slack_alert(self, alert: BudgetAlert) -> None:
        """
        Slackアラート処理

        Args:
            alert: アラート
        """
        if self.slack_notifier is None:
            return

        try:
            # AlertLevelをBudgetAlertLevelに変換
            level_map = {
                AlertLevel.INFO: BudgetAlertLevel.WARNING,
                AlertLevel.WARNING: BudgetAlertLevel.DANGER,
                AlertLevel.CRITICAL: BudgetAlertLevel.CRITICAL,
            }

            budget_level = level_map.get(alert.level, BudgetAlertLevel.WARNING)

            # Slack通知送信
            self.slack_notifier.send_budget_alert(
                level=budget_level,
                current_cost=alert.current_cost_usd,
                budget_limit=alert.budget_usd,
                percentage=alert.usage_percentage,
            )
        except Exception as e:
            self.logger.error(f"Slack通知送信に失敗: {e}")

    def enable_slack_notifications(self, webhook_url: str | None = None) -> None:
        """
        Slack通知を有効化

        Args:
            webhook_url: Slack Webhook URL（未指定の場合は環境変数）
        """
        if webhook_url:
            os.environ["SLACK_WEBHOOK_URL"] = webhook_url

        self._init_slack_notifier()

    def disable_slack_notifications(self) -> None:
        """Slack通知を無効化"""
        if AlertChannel.SLACK in self.handlers:
            del self.handlers[AlertChannel.SLACK]
        self.slack_notifier = None


# グローバルインスタンス
_alert_manager: BudgetAlertManager | None = None


def get_alert_manager(
    monthly_budget_usd: float, project_root: Path | None = None
) -> BudgetAlertManager:
    """
    アラートマネージャーのシングルトン取得

    Args:
        monthly_budget_usd: 月間予算（USD）
        project_root: プロジェクトルート

    Returns:
        BudgetAlertManager
    """
    global _alert_manager
    if _alert_manager is None:
        tracker = get_cost_tracker(project_root)
        _alert_manager = BudgetAlertManager(tracker, monthly_budget_usd)
    return _alert_manager


def monitor_budget(
    monthly_budget_usd: float, project_root: Path | None = None, enable_desktop: bool = False
) -> BudgetAlert | None:
    """
    予算監視（便利関数）

    Args:
        monthly_budget_usd: 月間予算（USD）
        project_root: プロジェクトルート
        enable_desktop: デスクトップ通知を有効化

    Returns:
        発行されたアラート（なければNone）
    """
    manager = get_alert_manager(monthly_budget_usd, project_root)

    if enable_desktop:
        manager.enable_desktop_notifications()

    return manager.check_and_alert()
