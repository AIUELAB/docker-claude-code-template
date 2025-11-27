#!/usr/bin/env python3
"""
YouTube API Quota Manager

YouTube API Quotaの使用量を追跡・管理するシステム
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class QuotaOperation(Enum):
    """YouTube API操作とそのクオータコスト"""

    # 検索操作
    SEARCH = 100  # search.list
    CHANNEL_SEARCH = 100  # search.list (channelId指定)

    # 動画詳細取得
    VIDEO_DETAILS = 1  # videos.list
    VIDEO_STATISTICS = 1  # videos.list (statistics)
    VIDEO_SNIPPET = 1  # videos.list (snippet)

    # チャンネル操作
    CHANNEL_DETAILS = 1  # channels.list
    CHANNEL_STATISTICS = 1  # channels.list (statistics)

    # プレイリスト操作
    PLAYLIST_ITEMS = 1  # playlistItems.list
    PLAYLIST_DETAILS = 1  # playlists.list

    # コメント操作
    COMMENT_THREADS = 1  # commentThreads.list
    COMMENTS = 1  # comments.list


class QuotaLevel(Enum):
    """クオータ使用レベル"""

    SAFE = "safe"  # 0-69%
    CAUTION = "caution"  # 70-84%
    WARNING = "warning"  # 85-94%
    CRITICAL = "critical"  # 95-100%


class QuotaManager:
    """YouTube API Quotaマネージャー"""

    # YouTube APIのデイリークオータ上限
    DAILY_QUOTA_LIMIT = 10000

    # クオータリセット時刻（PST 0:00 = UTC 8:00 = JST 17:00）
    QUOTA_RESET_HOUR_UTC = 8

    # アラート閾値
    ALERT_THRESHOLDS = {
        QuotaLevel.SAFE: 0.0,
        QuotaLevel.CAUTION: 0.70,
        QuotaLevel.WARNING: 0.85,
        QuotaLevel.CRITICAL: 0.95,
    }

    def __init__(self, cache_dir: Path | str, notification_manager=None):
        """
        初期化

        Args:
            cache_dir: キャッシュディレクトリパス
            notification_manager: 通知マネージャー（オプション）
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.quota_file = self.cache_dir / "youtube_quota.json"
        self.notification_manager = notification_manager

        # クオータデータを読み込み
        self._load_quota_data()

        # レベル遷移追跡用
        self.previous_level = self.get_quota_level()

    def _load_quota_data(self) -> None:
        """クオータデータをファイルから読み込み"""
        if not self.quota_file.exists():
            self._reset_quota_data()
            return

        try:
            with open(self.quota_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            self.quota_used = data.get("quota_used", 0)
            self.last_reset = datetime.fromisoformat(data.get("last_reset"))
            self.last_updated = datetime.fromisoformat(data.get("last_updated"))
            self.operation_history = data.get("operation_history", [])

            # 日付が変わっていればリセット
            if self._should_reset():
                logger.info("🔄 Quota reset time reached, resetting quota")
                self._reset_quota_data()

        except Exception as e:
            logger.error(f"Failed to load quota data: {e}")
            self._reset_quota_data()

    def _save_quota_data(self) -> None:
        """クオータデータをファイルに保存"""
        try:
            data = {
                "quota_used": self.quota_used,
                "last_reset": self.last_reset.isoformat(),
                "last_updated": self.last_updated.isoformat(),
                "operation_history": self.operation_history[-100:],  # 最新100件のみ保持
            }

            with open(self.quota_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Failed to save quota data: {e}")

    def _reset_quota_data(self) -> None:
        """クオータデータをリセット"""
        # リセット前の情報を保存（通知用）
        previous_usage = getattr(self, "quota_used", 0)
        previous_operations = len(getattr(self, "operation_history", []))

        now = datetime.now(timezone.utc)
        self.quota_used = 0
        self.last_reset = now
        self.last_updated = now
        self.operation_history = []
        self._save_quota_data()
        logger.info("✅ Quota data reset successfully")

        # レベルをリセット
        self.previous_level = QuotaLevel.SAFE

        # リセット通知を送信（前回使用量がある場合のみ）
        if self.notification_manager and previous_usage > 0:
            import asyncio

            try:
                # asyncio.run()の二重呼び出しを避けるため、既存のイベントループを確認
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # 既に実行中の場合は create_task を使う
                        asyncio.create_task(
                            self.notification_manager.notify_quota_reset(
                                previous_usage=previous_usage,
                                operations_count=previous_operations,
                            )
                        )
                    else:
                        loop.run_until_complete(
                            self.notification_manager.notify_quota_reset(
                                previous_usage=previous_usage,
                                operations_count=previous_operations,
                            )
                        )
                except RuntimeError:
                    # イベントループが存在しない場合は新規作成
                    asyncio.run(
                        self.notification_manager.notify_quota_reset(
                            previous_usage=previous_usage,
                            operations_count=previous_operations,
                        )
                    )
                logger.info("📧 Quota reset notification sent")
            except Exception as e:
                logger.warning(f"⚠️ Failed to send quota reset notification: {e}")

    def _should_reset(self) -> bool:
        """
        クオータをリセットすべきか判定

        Returns:
            リセットすべき場合True
        """
        now = datetime.now(timezone.utc)

        # 前回リセットから24時間以上経過していない場合はリセット不要
        if now - self.last_reset < timedelta(hours=24):
            return False

        # リセット時刻（UTC 8:00）を過ぎているか確認
        last_reset_date = self.last_reset.date()
        today = now.date()

        if today > last_reset_date:
            # 日付が変わっていて、かつ現在時刻がリセット時刻を過ぎている
            return now.hour >= self.QUOTA_RESET_HOUR_UTC

        return False

    def record_operation(
        self, operation: QuotaOperation, count: int = 1, metadata: Optional[dict] = None
    ) -> bool:
        """
        API操作を記録してクオータを消費

        Args:
            operation: 実行した操作
            count: 操作回数（デフォルト: 1）
            metadata: 追加メタデータ（オプション）

        Returns:
            記録成功の場合True
        """
        # リセットが必要か確認
        if self._should_reset():
            self._reset_quota_data()

        cost = operation.value * count
        self.quota_used += cost
        self.last_updated = datetime.now(timezone.utc)

        # 操作履歴に記録
        history_entry = {
            "timestamp": self.last_updated.isoformat(),
            "operation": operation.name,
            "cost": cost,
            "count": count,
            "total_used": self.quota_used,
        }

        if metadata:
            history_entry["metadata"] = metadata

        self.operation_history.append(history_entry)

        # 保存
        self._save_quota_data()

        # ログ出力
        usage_percent = self.get_usage_percentage()
        logger.info(
            f"📊 Quota used: {cost} units ({operation.name} x{count}) | "
            f"Total: {self.quota_used}/{self.DAILY_QUOTA_LIMIT} ({usage_percent:.1f}%)"
        )

        # レベル遷移チェックと通知送信
        current_level = self.get_quota_level()
        if self.notification_manager and current_level != self.previous_level:
            self._send_quota_alert(current_level)
            self.previous_level = current_level

        return True

    def can_perform_operation(self, operation: QuotaOperation, count: int = 1) -> bool:
        """
        指定した操作を実行可能か判定

        Args:
            operation: 実行予定の操作
            count: 操作回数（デフォルト: 1）

        Returns:
            実行可能な場合True
        """
        # リセットが必要か確認
        if self._should_reset():
            self._reset_quota_data()

        cost = operation.value * count
        return (self.quota_used + cost) <= self.DAILY_QUOTA_LIMIT

    def get_remaining_quota(self) -> int:
        """
        残りクオータを取得

        Returns:
            残りクオータ（ユニット）
        """
        return max(0, self.DAILY_QUOTA_LIMIT - self.quota_used)

    def get_usage_percentage(self) -> float:
        """
        クオータ使用率を取得

        Returns:
            使用率（%）
        """
        return (self.quota_used / self.DAILY_QUOTA_LIMIT) * 100.0

    def get_quota_level(self) -> QuotaLevel:
        """
        現在のクオータレベルを取得

        Returns:
            クオータレベル
        """
        usage_ratio = self.quota_used / self.DAILY_QUOTA_LIMIT

        if usage_ratio >= self.ALERT_THRESHOLDS[QuotaLevel.CRITICAL]:
            return QuotaLevel.CRITICAL
        elif usage_ratio >= self.ALERT_THRESHOLDS[QuotaLevel.WARNING]:
            return QuotaLevel.WARNING
        elif usage_ratio >= self.ALERT_THRESHOLDS[QuotaLevel.CAUTION]:
            return QuotaLevel.CAUTION
        else:
            return QuotaLevel.SAFE

    def should_alert(self, previous_level: Optional[QuotaLevel] = None) -> bool:
        """
        アラートを送信すべきか判定

        Args:
            previous_level: 前回のクオータレベル

        Returns:
            アラートを送信すべき場合True
        """
        current_level = self.get_quota_level()

        # 前回レベルが指定されていない場合は常にFalse
        if previous_level is None:
            return False

        # レベルが上がった場合のみアラート
        level_order = [QuotaLevel.SAFE, QuotaLevel.CAUTION, QuotaLevel.WARNING, QuotaLevel.CRITICAL]

        return level_order.index(current_level) > level_order.index(previous_level)

    def get_time_until_reset(self) -> timedelta:
        """
        次回リセットまでの時間を取得

        Returns:
            リセットまでの時間
        """
        now = datetime.now(timezone.utc)
        today = now.date()

        # 今日のリセット時刻
        today_reset = datetime(
            today.year, today.month, today.day, self.QUOTA_RESET_HOUR_UTC, 0, 0, tzinfo=timezone.utc
        )

        # 今日のリセット時刻を過ぎている場合は明日のリセット時刻
        if now >= today_reset:
            next_reset = today_reset + timedelta(days=1)
        else:
            next_reset = today_reset

        return next_reset - now

    def get_statistics(self) -> dict:
        """
        クオータ統計情報を取得

        Returns:
            統計情報辞書
        """
        return {
            "quota_used": self.quota_used,
            "quota_remaining": self.get_remaining_quota(),
            "quota_limit": self.DAILY_QUOTA_LIMIT,
            "usage_percentage": round(self.get_usage_percentage(), 2),
            "quota_level": self.get_quota_level().value,
            "last_reset": self.last_reset.isoformat(),
            "last_updated": self.last_updated.isoformat(),
            "time_until_reset": str(self.get_time_until_reset()),
            "operations_today": len(self.operation_history),
        }

    def get_operation_summary(self) -> dict:
        """
        操作別の使用量サマリーを取得

        Returns:
            操作別サマリー辞書
        """
        summary = {}

        for entry in self.operation_history:
            op_name = entry["operation"]
            cost = entry["cost"]

            if op_name not in summary:
                summary[op_name] = {"count": 0, "total_cost": 0}

            summary[op_name]["count"] += entry.get("count", 1)
            summary[op_name]["total_cost"] += cost

        return summary

    def _send_quota_alert(self, current_level: QuotaLevel) -> None:
        """
        クオータレベルに応じた通知を送信

        Args:
            current_level: 現在のクオータレベル
        """
        if not self.notification_manager:
            return

        import asyncio

        usage_percentage = self.get_usage_percentage()

        try:
            # CRITICAL レベル（95%以上）
            if current_level == QuotaLevel.CRITICAL:
                logger.warning(f"🚨 CRITICAL quota level reached: {usage_percentage:.1f}%")
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        asyncio.create_task(
                            self.notification_manager.notify_quota_critical(
                                usage_percentage=usage_percentage,
                                quota_used=self.quota_used,
                                quota_limit=self.DAILY_QUOTA_LIMIT,
                            )
                        )
                    else:
                        loop.run_until_complete(
                            self.notification_manager.notify_quota_critical(
                                usage_percentage=usage_percentage,
                                quota_used=self.quota_used,
                                quota_limit=self.DAILY_QUOTA_LIMIT,
                            )
                        )
                except RuntimeError:
                    asyncio.run(
                        self.notification_manager.notify_quota_critical(
                            usage_percentage=usage_percentage,
                            quota_used=self.quota_used,
                            quota_limit=self.DAILY_QUOTA_LIMIT,
                        )
                    )

            # WARNING/CAUTION レベル（70-94%）
            elif current_level in (QuotaLevel.WARNING, QuotaLevel.CAUTION):
                logger.warning(f"⚠️ {current_level.value.upper()} quota level reached: {usage_percentage:.1f}%")
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        asyncio.create_task(
                            self.notification_manager.notify_quota_warning(
                                usage_percentage=usage_percentage,
                                quota_used=self.quota_used,
                                quota_limit=self.DAILY_QUOTA_LIMIT,
                                quota_level=current_level.value,
                            )
                        )
                    else:
                        loop.run_until_complete(
                            self.notification_manager.notify_quota_warning(
                                usage_percentage=usage_percentage,
                                quota_used=self.quota_used,
                                quota_limit=self.DAILY_QUOTA_LIMIT,
                                quota_level=current_level.value,
                            )
                        )
                except RuntimeError:
                    asyncio.run(
                        self.notification_manager.notify_quota_warning(
                            usage_percentage=usage_percentage,
                            quota_used=self.quota_used,
                            quota_limit=self.DAILY_QUOTA_LIMIT,
                            quota_level=current_level.value,
                        )
                    )

            logger.info("📧 Quota alert notification sent")

        except Exception as e:
            logger.warning(f"⚠️ Failed to send quota alert: {e}")
