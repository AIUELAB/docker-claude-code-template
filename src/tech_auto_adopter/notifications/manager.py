#!/usr/bin/env python3
"""
Notification Manager

通知システムの統合マネージャー
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .email_client import EmailClient
from .models import (
    EmailNotificationConfig,
    Notification,
    NotificationConfig,
    NotificationLevel,
    NotificationType,
    SlackNotificationConfig,
)
from .slack_client import SlackClient

logger = logging.getLogger(__name__)


class NotificationManager:
    """通知マネージャー"""

    def __init__(self, config: NotificationConfig | None = None, project_root: str | Path | None = None):
        """
        初期化

        Args:
            config: 通知設定（Noneの場合は環境変数から読み込み）
            project_root: プロジェクトルート（履歴記録用）
        """
        self.config = config or self._load_config_from_env()
        self.slack_client = SlackClient(self.config.slack)
        self.email_client = EmailClient(self.config.email)

        # 履歴記録用ディレクトリ
        if project_root:
            self.project_root = Path(project_root)
        else:
            # デフォルトはカレントディレクトリから推測
            self.project_root = Path.cwd()

        self.history_dir = self.project_root / ".tech_cache"
        self.history_dir.mkdir(exist_ok=True)
        self.history_file = self.history_dir / "notification_history.jsonl"

    def _load_config_from_env(self) -> NotificationConfig:
        """
        環境変数から設定を読み込み

        Returns:
            通知設定
        """
        # Slack設定
        slack_webhook = os.getenv("SLACK_WEBHOOK_URL")
        slack_config = SlackNotificationConfig(
            enabled=bool(slack_webhook),
            webhook_url=slack_webhook,
            channel=os.getenv("SLACK_CHANNEL"),
            username=os.getenv("SLACK_USERNAME", "Tech Auto-Adopter"),
            icon_emoji=os.getenv("SLACK_ICON_EMOJI", ":robot_face:"),
        )

        # Email設定
        smtp_host = os.getenv("SMTP_HOST")
        smtp_user = os.getenv("SMTP_USER")
        to_emails_str = os.getenv("NOTIFICATION_EMAILS", "")
        to_emails = [e.strip() for e in to_emails_str.split(",") if e.strip()]

        email_config = EmailNotificationConfig(
            enabled=bool(smtp_host and smtp_user and to_emails),
            smtp_host=smtp_host,
            smtp_port=int(os.getenv("SMTP_PORT", "587")),
            smtp_user=smtp_user,
            smtp_password=os.getenv("SMTP_PASSWORD"),
            from_email=os.getenv("NOTIFICATION_FROM_EMAIL"),
            to_emails=to_emails,
            use_tls=os.getenv("SMTP_USE_TLS", "true").lower() == "true",
        )

        # 通知設定
        min_level_str = os.getenv("NOTIFICATION_MIN_LEVEL", "info").lower()
        try:
            min_level = NotificationLevel(min_level_str)
        except ValueError:
            logger.warning(
                f"Invalid notification level '{min_level_str}', using INFO"
            )
            min_level = NotificationLevel.INFO

        return NotificationConfig(
            slack=slack_config,
            email=email_config,
            min_level=min_level,
            high_score_threshold=float(
                os.getenv("HIGH_SCORE_THRESHOLD", "70.0")
            ),
            daily_summary_enabled=os.getenv("DAILY_SUMMARY_ENABLED", "true").lower()
            == "true",
        )

    async def send_notification(self, notification: Notification) -> dict[str, bool]:
        """
        通知を送信

        Args:
            notification: 通知データ

        Returns:
            送信結果（slack, emailのbool）
        """
        # レベルチェック
        if not self._should_send(notification):
            logger.debug(
                f"Notification level {notification.level} is below minimum {self.config.min_level}, skipping"
            )
            return {"slack": False, "email": False}

        results = {"slack": False, "email": False}

        # Slack送信
        if self.config.slack.enabled:
            results["slack"] = await self.slack_client.send_notification(notification)

        # Email送信
        if self.config.email.enabled:
            results["email"] = await self.email_client.send_notification(notification)

        # 履歴に記録
        await self._save_to_history(notification, results)

        return results

    def _should_send(self, notification: Notification) -> bool:
        """
        通知を送信すべきかチェック

        Args:
            notification: 通知データ

        Returns:
            送信すべき場合True
        """
        # レベル優先度マッピング
        level_priority = {
            NotificationLevel.INFO: 0,
            NotificationLevel.SUCCESS: 1,
            NotificationLevel.WARNING: 2,
            NotificationLevel.ERROR: 3,
            NotificationLevel.CRITICAL: 4,
        }

        return level_priority[notification.level] >= level_priority[self.config.min_level]

    async def notify_high_score_candidate(
        self,
        title: str,
        url: str,
        score: float,
        category: str,
        source: str = "YouTube",
    ) -> dict[str, bool]:
        """
        高スコア候補の通知

        Args:
            title: タイトル
            url: URL
            score: スコア
            category: カテゴリ
            source: ソース

        Returns:
            送信結果
        """
        notification = Notification(
            title=f"🌟 高スコア候補検出: {title}",
            message=f"{source}から高スコアの候補が見つかりました。\n\n"
            f"タイトル: {title}\n"
            f"スコア: {score:.1f}点\n"
            f"カテゴリ: {category}\n"
            f"URL: {url}",
            level=NotificationLevel.SUCCESS,
            notification_type=NotificationType.HIGH_SCORE_CANDIDATE,
            metadata={
                "url": url,
                "score": score,
                "category": category,
                "source": source,
            },
        )

        return await self.send_notification(notification)

    async def notify_auto_adopted(
        self,
        title: str,
        url: str,
        score: float,
        reason: str = "高スコア（自動採用基準を満たす）",
    ) -> dict[str, bool]:
        """
        自動採用完了の通知

        Args:
            title: タイトル
            url: URL
            score: スコア
            reason: 採用理由

        Returns:
            送信結果
        """
        notification = Notification(
            title=f"✅ 自動採用完了: {title}",
            message=f"技術が自動的に採用されました。\n\n"
            f"タイトル: {title}\n"
            f"スコア: {score:.1f}点\n"
            f"採用理由: {reason}\n"
            f"URL: {url}",
            level=NotificationLevel.SUCCESS,
            notification_type=NotificationType.AUTO_ADOPTED,
            metadata={
                "url": url,
                "score": score,
                "reason": reason,
            },
        )

        return await self.send_notification(notification)

    async def notify_error(
        self,
        title: str,
        error_message: str,
        component: str = "Tech Auto-Adopter",
    ) -> dict[str, bool]:
        """
        エラーアラート通知

        Args:
            title: エラータイトル
            error_message: エラーメッセージ
            component: コンポーネント名

        Returns:
            送信結果
        """
        notification = Notification(
            title=f"❌ エラー発生: {title}",
            message=f"{component}でエラーが発生しました。\n\n"
            f"エラー: {error_message}",
            level=NotificationLevel.ERROR,
            notification_type=NotificationType.ERROR_ALERT,
            metadata={
                "component": component,
                "error": error_message,
            },
        )

        return await self.send_notification(notification)

    async def notify_daily_summary(
        self,
        total_evaluations: int,
        high_score_count: int,
        auto_adopted_count: int,
        average_score: float,
    ) -> dict[str, bool]:
        """
        デイリーサマリー通知

        Args:
            total_evaluations: 総評価数
            high_score_count: 高スコア候補数
            auto_adopted_count: 自動採用数
            average_score: 平均スコア

        Returns:
            送信結果
        """
        if not self.config.daily_summary_enabled:
            logger.debug("Daily summary is disabled")
            return {"slack": False, "email": False}

        notification = Notification(
            title="📊 Tech Auto-Adopter デイリーサマリー",
            message=f"本日の活動サマリーです。\n\n"
            f"📈 総評価数: {total_evaluations}件\n"
            f"⭐ 高スコア候補: {high_score_count}件\n"
            f"✅ 自動採用: {auto_adopted_count}件\n"
            f"📊 平均スコア: {average_score:.1f}点",
            level=NotificationLevel.INFO,
            notification_type=NotificationType.DAILY_SUMMARY,
            metadata={
                "total_evaluations": total_evaluations,
                "high_score_count": high_score_count,
                "auto_adopted_count": auto_adopted_count,
                "average_score": average_score,
            },
        )

        return await self.send_notification(notification)

    async def notify_quota_warning(
        self,
        usage_percentage: float,
        quota_used: int,
        quota_limit: int,
        quota_level: str,
    ) -> dict[str, bool]:
        """
        YouTube API Quota警告通知

        Args:
            usage_percentage: 使用率（%）
            quota_used: 使用量（units）
            quota_limit: 上限（units）
            quota_level: クオータレベル（caution/warning）

        Returns:
            送信結果
        """
        # レベルに応じた絵文字とメッセージ
        if usage_percentage >= 85:
            emoji = "🚨"
            level = NotificationLevel.WARNING
            message_prefix = "⚠️ 重要警告"
        else:
            emoji = "⚠️"
            level = NotificationLevel.WARNING
            message_prefix = "注意"

        notification = Notification(
            title=f"{emoji} YouTube API Quota警告 ({usage_percentage:.1f}%)",
            message=f"{message_prefix}: YouTube APIのクオータ使用量が増加しています。\n\n"
            f"📊 使用量: {quota_used}/{quota_limit} units ({usage_percentage:.1f}%)\n"
            f"🎚️ レベル: {quota_level.upper()}\n"
            f"⏰ リセット: 毎日17:00 (JST)\n\n"
            f"💡 推奨アクション:\n"
            f"- 不要なAPI呼び出しを削減\n"
            f"- 監視間隔を調整\n"
            f"- リセット時刻まで待機",
            level=level,
            notification_type=NotificationType.QUOTA_ALERT,
            metadata={
                "usage_percentage": usage_percentage,
                "quota_used": quota_used,
                "quota_limit": quota_limit,
                "quota_level": quota_level,
            },
        )

        return await self.send_notification(notification)

    async def notify_quota_critical(
        self,
        usage_percentage: float,
        quota_used: int,
        quota_limit: int,
    ) -> dict[str, bool]:
        """
        YouTube API Quota緊急警告通知（95%以上）

        Args:
            usage_percentage: 使用率（%）
            quota_used: 使用量（units）
            quota_limit: 上限（units）

        Returns:
            送信結果
        """
        notification = Notification(
            title=f"🚨 YouTube API Quota緊急警告 ({usage_percentage:.1f}%)",
            message=f"🚨 **緊急**: YouTube APIクオータが残りわずかです！\n\n"
            f"📊 使用量: {quota_used}/{quota_limit} units ({usage_percentage:.1f}%)\n"
            f"⚠️ 残量: {quota_limit - quota_used} units\n"
            f"⏰ リセット: 毎日17:00 (JST)\n\n"
            f"❗ 自動スキップ有効:\n"
            f"- 新規API呼び出しは自動的にスキップされます\n"
            f"- 監視システムは一時停止中\n"
            f"- 次回リセット後に自動再開",
            level=NotificationLevel.CRITICAL,
            notification_type=NotificationType.QUOTA_ALERT,
            metadata={
                "usage_percentage": usage_percentage,
                "quota_used": quota_used,
                "quota_limit": quota_limit,
                "quota_level": "critical",
            },
        )

        return await self.send_notification(notification)

    async def notify_quota_reset(
        self,
        previous_usage: int,
        operations_count: int,
    ) -> dict[str, bool]:
        """
        YouTube API Quotaリセット通知

        Args:
            previous_usage: 前回の使用量（units）
            operations_count: 前回の操作回数

        Returns:
            送信結果
        """
        notification = Notification(
            title="🔄 YouTube API Quotaリセット完了",
            message=f"YouTube APIクオータが正常にリセットされました。\n\n"
            f"📊 前日の使用量: {previous_usage} units\n"
            f"🔄 操作回数: {operations_count}回\n"
            f"✅ 新しいクオータ: 10,000 units\n\n"
            f"システムは通常動作を再開します。",
            level=NotificationLevel.INFO,
            notification_type=NotificationType.QUOTA_ALERT,
            metadata={
                "previous_usage": previous_usage,
                "operations_count": operations_count,
                "new_quota": 10000,
            },
        )

        return await self.send_notification(notification)

    async def _save_to_history(self, notification: Notification, results: dict[str, bool]):
        """
        通知を履歴ファイルに保存

        Args:
            notification: 通知データ
            results: 送信結果
        """
        try:
            history_entry = {
                "timestamp": notification.timestamp.isoformat(),
                "title": notification.title,
                "message": notification.message,
                "level": notification.level.value,
                "type": notification.notification_type.value,
                "metadata": notification.metadata,
                "sent_to_slack": results.get("slack", False),
                "sent_to_email": results.get("email", False),
            }

            with open(self.history_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(history_entry, ensure_ascii=False) + "\n")

            logger.debug(f"Saved notification to history: {notification.title}")

        except Exception as e:
            logger.warning(f"Failed to save notification to history: {e}")

    async def close(self):
        """リソースをクローズ"""
        await self.slack_client.close()
