"""
Notifier - クロール結果通知システム
"""

import logging
import json
from typing import Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


class Notifier:
    """通知システムベースクラス"""

    def send(self, message: str, **kwargs):
        """通知を送信"""
        raise NotImplementedError


class SlackNotifier(Notifier):
    """Slack通知"""

    def __init__(self, webhook_url: Optional[str] = None):
        """
        初期化

        Args:
            webhook_url: Slack Webhook URL
        """
        self.webhook_url = webhook_url

    def send(self, message: str, **kwargs):
        """
        Slack通知を送信

        Args:
            message: メッセージ本文
            **kwargs: 追加オプション
        """
        if not self.webhook_url:
            logger.warning("Slack webhook URL not configured, skipping notification")
            return

        try:
            import httpx

            payload = {
                "text": message,
                "username": kwargs.get("username", "News Crawler Bot"),
                "icon_emoji": kwargs.get("icon_emoji", ":robot_face:")
            }

            response = httpx.post(self.webhook_url, json=payload, timeout=10.0)
            response.raise_for_status()

            logger.info(f"✅ Slack notification sent")

        except Exception as e:
            logger.error(f"❌ Failed to send Slack notification: {e}")


class CrawlResultNotifier:
    """クロール結果通知"""

    def __init__(self, notifiers: Optional[List[Notifier]] = None):
        """
        初期化

        Args:
            notifiers: Notifierインスタンスのリスト
        """
        self.notifiers = notifiers or []

    def add_notifier(self, notifier: Notifier):
        """Notifierを追加"""
        self.notifiers.append(notifier)

    def notify_crawl_results(self, results: dict):
        """
        クロール結果を通知

        Args:
            results: クロール結果辞書 {site_id: CrawlResult}
        """
        if not self.notifiers:
            logger.debug("No notifiers configured")
            return

        # メッセージ作成
        message = self._format_results(results)

        # 全通知システムに送信
        for notifier in self.notifiers:
            try:
                notifier.send(message)
            except Exception as e:
                logger.error(f"Failed to send notification: {e}")

    def notify_error(self, site: str, error_message: str):
        """
        エラー通知

        Args:
            site: サイトID
            error_message: エラーメッセージ
        """
        message = f"🚨 *News Crawler Error*\n\n"
        message += f"Site: {site.upper()}\n"
        message += f"Error: {error_message}\n"
        message += f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        for notifier in self.notifiers:
            try:
                notifier.send(message, icon_emoji=":warning:")
            except Exception as e:
                logger.error(f"Failed to send error notification: {e}")

    def _format_results(self, results: dict) -> str:
        """
        クロール結果をフォーマット

        Args:
            results: クロール結果辞書

        Returns:
            フォーマット済みメッセージ
        """
        message = "📰 *News Crawler Report*\n\n"
        message += f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        total_new = 0
        total_updated = 0
        total_errors = 0

        for site_id, result in results.items():
            status_icon = "✅" if result.success else "❌"
            message += f"{status_icon} *{site_id.upper()}*\n"
            message += f"  • New: {result.articles_new}\n"
            message += f"  • Updated: {result.articles_updated}\n"
            message += f"  • Skipped: {result.articles_skipped}\n"
            message += f"  • Duration: {result.duration_seconds:.1f}s\n"

            if result.errors:
                message += f"  • Errors: {len(result.errors)}\n"

            message += "\n"

            total_new += result.articles_new
            total_updated += result.articles_updated
            total_errors += len(result.errors)

        message += f"📊 *Summary*\n"
        message += f"  • Total New: {total_new}\n"
        message += f"  • Total Updated: {total_updated}\n"

        if total_errors > 0:
            message += f"  • Total Errors: {total_errors}\n"

        return message


# グローバル通知インスタンス
_global_notifier: Optional[CrawlResultNotifier] = None


def get_notifier() -> CrawlResultNotifier:
    """
    グローバル通知インスタンスを取得

    Returns:
        CrawlResultNotifierインスタンス
    """
    global _global_notifier

    if _global_notifier is None:
        _global_notifier = CrawlResultNotifier()

        # 環境変数からSlack Webhook URLを読み込み
        import os
        slack_webhook = os.getenv('SLACK_WEBHOOK_URL')

        if slack_webhook:
            slack_notifier = SlackNotifier(webhook_url=slack_webhook)
            _global_notifier.add_notifier(slack_notifier)
            logger.info("✅ Slack notifier configured")
        else:
            logger.info("ℹ️  Slack webhook not configured (set SLACK_WEBHOOK_URL)")

    return _global_notifier
