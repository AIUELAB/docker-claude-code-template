#!/usr/bin/env python3
"""
Notification Service - 通知システム

Phase 15: Continuous Update System
"""

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin

import requests

logger = logging.getLogger(__name__)


@dataclass
class NotificationRecord:
    """通知記録"""

    timestamp: str
    notification_type: str  # "change", "discovery", "error"
    severity: str  # "high", "medium", "low"
    message: str
    details: Dict
    sent_to_slack: bool = False
    sent_to_email: bool = False


class NotificationService:
    """
    通知サービス

    Features:
    - Slack Webhook通知
    - メール通知（オプション）
    - 通知頻度制御（spam防止）
    - 通知履歴管理
    """

    def __init__(
        self,
        slack_webhook_url: Optional[str] = None,
        notification_history_file: Optional[Path] = None,
    ):
        """
        Args:
            slack_webhook_url: Slack Webhook URL
            notification_history_file: 通知履歴ファイル (.jsonl)
        """
        self.slack_webhook_url = slack_webhook_url
        self.notification_history_file = (
            notification_history_file or Path(".tech_cache/notification_history.jsonl")
        )
        self.notification_history_file.parent.mkdir(parents=True, exist_ok=True)

        # スパム防止設定
        self.max_notifications_per_hour = 10
        self.min_interval_seconds = 300  # 5分

    def format_change_notification(self, repo_changes: List[Dict]) -> str:
        """
        変化通知メッセージをフォーマット

        Args:
            repo_changes: リポジトリ変化リスト

        Returns:
            str: フォーマットされたメッセージ
        """
        # 重要度別に分類
        high_severity = [c for c in repo_changes if c.get("total_severity") == "high"]
        medium_severity = [c for c in repo_changes if c.get("total_severity") == "medium"]

        message_lines = [
            "🔔 *Tech Auto-Adopter 更新通知*",
            "",
            f"📊 *変化検出サマリー*",
            f"   • 🔴 重要: {len(high_severity)}件",
            f"   • 🟡 中程度: {len(medium_severity)}件",
            f"   • 合計: {len(repo_changes)}件",
            "",
        ]

        # 重要な変化を詳細表示
        if high_severity:
            message_lines.append("🔴 *重要な変化*")
            for change in high_severity[:5]:  # 最大5件
                repo_name = change.get("repository", "Unknown")
                changes = change.get("changes", [])

                message_lines.append(f"• *{repo_name}*")
                for c in changes[:3]:  # 最大3変化
                    field = c.get("field", "")
                    reason = c.get("reason", "")
                    if reason:
                        message_lines.append(f"  - {reason}")
                message_lines.append("")

        # 中程度の変化をサマリー表示
        if medium_severity:
            message_lines.append("🟡 *中程度の変化*")
            for change in medium_severity[:3]:
                repo_name = change.get("repository", "Unknown")
                num_changes = len(change.get("changes", []))
                message_lines.append(f"• {repo_name}: {num_changes}件の変化")
            if len(medium_severity) > 3:
                message_lines.append(f"• ...他{len(medium_severity) - 3}件")
            message_lines.append("")

        return "\n".join(message_lines)

    def format_discovery_notification(
        self, auto_approved: List[Dict], review_needed: List[Dict]
    ) -> str:
        """
        発見通知メッセージをフォーマット

        Args:
            auto_approved: 自動承認リスト
            review_needed: レビュー待ちリスト

        Returns:
            str: フォーマットされたメッセージ
        """
        message_lines = [
            "✨ *Tech Auto-Adopter 新規発見通知*",
            "",
            f"📊 *発見サマリー*",
            f"   • ✅ 自動承認: {len(auto_approved)}件",
            f"   • 👀 レビュー待ち: {len(review_needed)}件",
            "",
        ]

        # 自動承認リポジトリ
        if auto_approved:
            message_lines.append("✅ *自動承認リポジトリ*")
            for candidate in auto_approved[:5]:
                repo = candidate.get("repository", "Unknown")
                score = candidate.get("score", 0.0)
                reason = candidate.get("reason", "")
                message_lines.append(f"• *{repo}* (スコア: {score:.1f})")
                if reason:
                    message_lines.append(f"  - 発見クエリ: {reason}")
            if len(auto_approved) > 5:
                message_lines.append(f"• ...他{len(auto_approved) - 5}件")
            message_lines.append("")

        # レビュー待ちリポジトリ
        if review_needed:
            message_lines.append("👀 *レビュー待ちリポジトリ*")
            for candidate in review_needed[:5]:
                repo = candidate.get("repository", "Unknown")
                score = candidate.get("score", 0.0)
                message_lines.append(f"• {repo} (スコア: {score:.1f})")
            if len(review_needed) > 5:
                message_lines.append(f"• ...他{len(review_needed) - 5}件")
            message_lines.append("")

        return "\n".join(message_lines)

    def can_send_notification(self) -> bool:
        """
        通知送信可能かチェック（スパム防止）

        Returns:
            bool: 送信可能ならTrue
        """
        if not self.notification_history_file.exists():
            return True

        # 過去1時間の通知数をカウント
        cutoff_time = datetime.now() - timedelta(hours=1)
        recent_count = 0

        # 最終通知からの経過時間チェック
        last_notification_time = None

        with open(self.notification_history_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    timestamp = datetime.fromisoformat(record["timestamp"])

                    if timestamp >= cutoff_time:
                        recent_count += 1

                    if (
                        last_notification_time is None
                        or timestamp > last_notification_time
                    ):
                        last_notification_time = timestamp

                except Exception:
                    continue

        # 1時間あたりの上限チェック
        if recent_count >= self.max_notifications_per_hour:
            logger.warning(
                f"⚠️  Notification limit reached: {recent_count}/{self.max_notifications_per_hour} per hour"
            )
            return False

        # 最小間隔チェック
        if last_notification_time:
            elapsed = (datetime.now() - last_notification_time).total_seconds()
            if elapsed < self.min_interval_seconds:
                logger.warning(
                    f"⚠️  Notification too soon: {elapsed:.0f}s < {self.min_interval_seconds}s"
                )
                return False

        return True

    def send_slack_notification(self, message: str) -> bool:
        """
        Slack通知を送信

        Args:
            message: 送信メッセージ

        Returns:
            bool: 送信成功ならTrue
        """
        if not self.slack_webhook_url:
            logger.warning("⚠️  Slack Webhook URL not configured")
            return False

        if not self.can_send_notification():
            logger.warning("⚠️  Notification blocked by spam prevention")
            return False

        payload = {"text": message}

        try:
            response = requests.post(
                self.slack_webhook_url,
                json=payload,
                timeout=10,
            )

            if response.status_code == 200:
                logger.info("✅ Slack notification sent successfully")
                return True
            else:
                logger.error(
                    f"❌ Slack notification failed: {response.status_code} {response.text}"
                )
                return False

        except Exception as e:
            logger.error(f"❌ Error sending Slack notification: {e}")
            return False

    def notify_changes(self, repo_changes: List[Dict]) -> None:
        """
        変化を通知

        Args:
            repo_changes: リポジトリ変化リスト
        """
        if not repo_changes:
            logger.info("ℹ️  No changes to notify")
            return

        # 重要度フィルタ（high/mediumのみ通知）
        important_changes = [
            c
            for c in repo_changes
            if c.get("total_severity") in ["high", "medium"]
        ]

        if not important_changes:
            logger.info("ℹ️  No important changes to notify")
            return

        # メッセージ作成
        message = self.format_change_notification(important_changes)

        # Slack送信
        sent_to_slack = self.send_slack_notification(message)

        # 通知記録
        record = NotificationRecord(
            timestamp=datetime.now().isoformat(),
            notification_type="change",
            severity="high"
            if any(c.get("total_severity") == "high" for c in important_changes)
            else "medium",
            message=message,
            details={"changes": important_changes},
            sent_to_slack=sent_to_slack,
        )

        self._save_notification(record)

    def notify_discoveries(
        self, auto_approved: List[Dict], review_needed: List[Dict]
    ) -> None:
        """
        新規発見を通知

        Args:
            auto_approved: 自動承認リスト
            review_needed: レビュー待ちリスト
        """
        if not auto_approved and not review_needed:
            logger.info("ℹ️  No discoveries to notify")
            return

        # メッセージ作成
        message = self.format_discovery_notification(auto_approved, review_needed)

        # Slack送信
        sent_to_slack = self.send_slack_notification(message)

        # 通知記録
        record = NotificationRecord(
            timestamp=datetime.now().isoformat(),
            notification_type="discovery",
            severity="medium" if auto_approved else "low",
            message=message,
            details={
                "auto_approved": auto_approved,
                "review_needed": review_needed,
            },
            sent_to_slack=sent_to_slack,
        )

        self._save_notification(record)

    def notify_error(self, error_message: str, details: Optional[Dict] = None) -> None:
        """
        エラーを通知

        Args:
            error_message: エラーメッセージ
            details: 詳細情報
        """
        message = f"🚨 *Tech Auto-Adopter エラー通知*\n\n{error_message}"

        # Slack送信
        sent_to_slack = self.send_slack_notification(message)

        # 通知記録
        record = NotificationRecord(
            timestamp=datetime.now().isoformat(),
            notification_type="error",
            severity="high",
            message=message,
            details=details or {},
            sent_to_slack=sent_to_slack,
        )

        self._save_notification(record)

    def _save_notification(self, record: NotificationRecord) -> None:
        """
        通知を記録

        Args:
            record: 通知レコード
        """
        with open(self.notification_history_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")

        logger.info(f"💾 Notification recorded: {record.notification_type}")

    def get_recent_notifications(
        self, days: int = 7, notification_type: Optional[str] = None
    ) -> List[Dict]:
        """
        最近の通知を取得

        Args:
            days: 過去何日分
            notification_type: フィルタする通知タイプ

        Returns:
            List[Dict]: 通知レコードリスト
        """
        if not self.notification_history_file.exists():
            return []

        cutoff = datetime.now() - timedelta(days=days)
        recent = []

        with open(self.notification_history_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    timestamp = datetime.fromisoformat(record["timestamp"])

                    if timestamp >= cutoff:
                        if (
                            notification_type is None
                            or record["notification_type"] == notification_type
                        ):
                            recent.append(record)
                except Exception:
                    continue

        return recent


def main():
    """デモ実行"""
    import os

    # Slack Webhook URL（環境変数から取得）
    slack_webhook_url = os.getenv("SLACK_WEBHOOK_URL")

    # Notification Service初期化
    service = NotificationService(
        slack_webhook_url=slack_webhook_url,
        notification_history_file=Path(".tech_cache/notification_history.jsonl"),
    )

    # テスト通知（変化）
    test_changes = [
        {
            "repository": "anthropics/anthropic-sdk-python",
            "total_severity": "high",
            "changes": [
                {
                    "field": "stars",
                    "old_value": 1000,
                    "new_value": 1200,
                    "diff": 200,
                    "severity": "high",
                    "reason": "スター急増: 200増加（週あたり約100）",
                }
            ],
        }
    ]

    service.notify_changes(test_changes)

    # テスト通知（発見）
    test_auto_approved = [
        {
            "repository": "awesome-claude-tools",
            "score": 45.0,
            "reason": "claude anthropic in:name,description",
        }
    ]

    test_review_needed = [
        {
            "repository": "claude-mcp-server",
            "score": 38.5,
            "reason": "mcp server in:name,description",
        }
    ]

    service.notify_discoveries(test_auto_approved, test_review_needed)

    print("\n✅ Test notifications sent")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    main()
