"""
OpenAI APIコストSlack通知機能

予算アラート、日次/週次サマリーをSlackに自動通知
"""

import os
from datetime import datetime, timedelta
from typing import Any, Literal

import requests

from .openai_cost_tracker import BudgetAlertLevel, OpenAICostTracker, get_cost_tracker

AlertType = Literal["budget_alert", "daily_summary", "weekly_summary", "custom"]


class SlackNotifier:
    """
    Slack通知クライアント

    Webhook URLを使用してSlackにメッセージを送信
    """

    def __init__(self, webhook_url: str | None = None) -> None:
        """
        初期化

        Args:
            webhook_url: Slack Webhook URL（未指定の場合は環境変数から取得）
        """
        self.webhook_url = webhook_url or os.getenv("SLACK_WEBHOOK_URL")

        if not self.webhook_url:
            raise ValueError(
                "Slack Webhook URLが設定されていません。\n"
                "環境変数SLACK_WEBHOOK_URLを設定するか、引数で渡してください。"
            )

    def send_message(
        self, blocks: list[dict[str, Any]], text: str = "OpenAI Cost Notification"
    ) -> bool:
        """
        Slackにメッセージを送信

        Args:
            blocks: Slack Block Kit形式のブロック
            text: フォールバック用テキスト

        Returns:
            送信成功時True
        """
        payload = {"text": text, "blocks": blocks}

        try:
            response = requests.post(self.webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            return True
        except requests.RequestException as e:
            print(f"❌ Slack通知送信失敗: {e}")
            return False


class OpenAISlackNotifier:
    """
    OpenAI APIコストSlack通知システム

    予算アラート、日次/週次サマリーをSlackに送信
    """

    def __init__(
        self, tracker: OpenAICostTracker | None = None, webhook_url: str | None = None
    ) -> None:
        """
        初期化

        Args:
            tracker: コストトラッカー（未指定の場合はデフォルト）
            webhook_url: Slack Webhook URL（未指定の場合は環境変数）
        """
        self.tracker = tracker or get_cost_tracker()
        self.slack = SlackNotifier(webhook_url)

    def send_budget_alert(
        self, level: BudgetAlertLevel, current_cost: float, budget_limit: float, percentage: float
    ) -> bool:
        """
        予算アラートをSlackに送信

        Args:
            level: アラートレベル
            current_cost: 現在のコスト（USD）
            budget_limit: 予算上限（USD）
            percentage: 使用率（%）

        Returns:
            送信成功時True
        """
        # アラートレベルに応じた絵文字と色
        emoji_map = {
            BudgetAlertLevel.WARNING: "⚠️",
            BudgetAlertLevel.DANGER: "🚨",
            BudgetAlertLevel.CRITICAL: "🔴",
        }

        color_map = {
            BudgetAlertLevel.WARNING: "#ff9800",  # オレンジ
            BudgetAlertLevel.DANGER: "#ff5722",  # 深いオレンジ
            BudgetAlertLevel.CRITICAL: "#f44336",  # 赤
        }

        emoji = emoji_map.get(level, "ℹ️")
        color_map.get(level, "#2196f3")

        # Block Kit形式のメッセージ作成
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{emoji} OpenAI API予算アラート - {level.value.upper()}",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*使用率:*\n{percentage:.1f}%"},
                    {"type": "mrkdwn", "text": f"*現在のコスト:*\n${current_cost:.2f}"},
                    {"type": "mrkdwn", "text": f"*予算上限:*\n${budget_limit:.2f}"},
                    {"type": "mrkdwn", "text": f"*残り:*\n${budget_limit - current_cost:.2f}"},
                ],
            },
            {
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": f"🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"}
                ],
            },
        ]

        # 進捗バーの追加
        progress_bar = self._create_progress_bar(percentage)
        blocks.insert(
            1, {"type": "section", "text": {"type": "mrkdwn", "text": f"```{progress_bar}```"}}
        )

        return self.slack.send_message(
            blocks=blocks,
            text=f"{emoji} OpenAI API予算{level.value}アラート: {percentage:.1f}%使用",
        )

    def send_daily_summary(self, date: datetime | None = None) -> bool:
        """
        日次サマリーをSlackに送信

        Args:
            date: 集計対象日（未指定の場合は前日）

        Returns:
            送信成功時True
        """
        if date is None:
            date = datetime.now() - timedelta(days=1)

        start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=1)

        # サマリー取得
        summary = self.tracker.get_summary(
            start_date=start_date.isoformat(), end_date=end_date.isoformat()
        )

        # Block Kit形式のメッセージ作成
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 OpenAI API 日次サマリー - {date.strftime('%Y-%m-%d')}",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*リクエスト数:*\n{summary.total_requests:,}"},
                    {"type": "mrkdwn", "text": f"*トークン数:*\n{summary.total_tokens:,}"},
                    {"type": "mrkdwn", "text": f"*コスト (USD):*\n${summary.total_cost_usd:.2f}"},
                    {"type": "mrkdwn", "text": f"*コスト (JPY):*\n¥{summary.total_cost_jpy:,.0f}"},
                ],
            },
        ]

        # モデル別内訳
        if summary.by_model:
            model_text = "\n".join(
                [
                    f"• *{model}*: {data['requests']}リクエスト, ${data['cost_usd']:.2f}"
                    for model, data in summary.by_model.items()
                ]
            )
            blocks.append(
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*モデル別内訳:*\n{model_text}"},
                }
            )

        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"🕒 生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    }
                ],
            }
        )

        return self.slack.send_message(
            blocks=blocks, text=f"📊 OpenAI API 日次サマリー - {date.strftime('%Y-%m-%d')}"
        )

    def send_weekly_summary(self, end_date: datetime | None = None) -> bool:
        """
        週次サマリーをSlackに送信

        Args:
            end_date: 集計終了日（未指定の場合は昨日）

        Returns:
            送信成功時True
        """
        if end_date is None:
            end_date = datetime.now() - timedelta(days=1)

        start_date = end_date - timedelta(days=6)

        # サマリー取得
        summary = self.tracker.get_summary(
            start_date=start_date.isoformat(), end_date=(end_date + timedelta(days=1)).isoformat()
        )

        # 1日あたりの平均
        avg_cost_per_day = summary.total_cost_usd / 7
        avg_requests_per_day = summary.total_requests / 7

        # Block Kit形式のメッセージ作成
        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "📈 OpenAI API 週次サマリー", "emoji": True},
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*期間:* {start_date.strftime('%Y-%m-%d')} 〜 {end_date.strftime('%Y-%m-%d')}",
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*総リクエスト数:*\n{summary.total_requests:,}"},
                    {"type": "mrkdwn", "text": f"*総トークン数:*\n{summary.total_tokens:,}"},
                    {"type": "mrkdwn", "text": f"*総コスト (USD):*\n${summary.total_cost_usd:.2f}"},
                    {
                        "type": "mrkdwn",
                        "text": f"*総コスト (JPY):*\n¥{summary.total_cost_jpy:,.0f}",
                    },
                    {"type": "mrkdwn", "text": f"*1日平均コスト:*\n${avg_cost_per_day:.2f}"},
                    {"type": "mrkdwn", "text": f"*1日平均リクエスト:*\n{avg_requests_per_day:.1f}"},
                ],
            },
        ]

        # モデル別内訳
        if summary.by_model:
            model_text = "\n".join(
                [
                    f"• *{model}*: {data['requests']}リクエスト, ${data['cost_usd']:.2f}"
                    for model, data in summary.by_model.items()
                ]
            )
            blocks.append(
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*モデル別内訳:*\n{model_text}"},
                }
            )

        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"🕒 生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    }
                ],
            }
        )

        return self.slack.send_message(
            blocks=blocks,
            text=f"📈 OpenAI API 週次サマリー ({start_date.strftime('%Y-%m-%d')} 〜 {end_date.strftime('%Y-%m-%d')})",
        )

    def _create_progress_bar(self, percentage: float, length: int = 20) -> str:
        """
        進捗バーを作成

        Args:
            percentage: 進捗率（0-100）
            length: バーの長さ

        Returns:
            進捗バー文字列
        """
        filled = int((percentage / 100) * length)
        bar = "█" * filled + "░" * (length - filled)
        return f"{bar} {percentage:.1f}%"


def send_budget_alert(
    level: BudgetAlertLevel,
    current_cost: float,
    budget_limit: float,
    percentage: float,
    webhook_url: str | None = None,
) -> bool:
    """
    予算アラートをSlackに送信（簡易インターフェース）

    Args:
        level: アラートレベル
        current_cost: 現在のコスト（USD）
        budget_limit: 予算上限（USD）
        percentage: 使用率（%）
        webhook_url: Slack Webhook URL（未指定の場合は環境変数）

    Returns:
        送信成功時True
    """
    notifier = OpenAISlackNotifier(webhook_url=webhook_url)
    return notifier.send_budget_alert(level, current_cost, budget_limit, percentage)


def send_daily_summary(date: datetime | None = None, webhook_url: str | None = None) -> bool:
    """
    日次サマリーをSlackに送信（簡易インターフェース）

    Args:
        date: 集計対象日（未指定の場合は前日）
        webhook_url: Slack Webhook URL（未指定の場合は環境変数）

    Returns:
        送信成功時True
    """
    notifier = OpenAISlackNotifier(webhook_url=webhook_url)
    return notifier.send_daily_summary(date)


def send_weekly_summary(end_date: datetime | None = None, webhook_url: str | None = None) -> bool:
    """
    週次サマリーをSlackに送信（簡易インターフェース）

    Args:
        end_date: 集計終了日（未指定の場合は昨日）
        webhook_url: Slack Webhook URL（未指定の場合は環境変数）

    Returns:
        送信成功時True
    """
    notifier = OpenAISlackNotifier(webhook_url=webhook_url)
    return notifier.send_weekly_summary(end_date)
