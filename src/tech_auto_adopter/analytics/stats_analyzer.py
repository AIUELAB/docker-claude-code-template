#!/usr/bin/env python3
"""
Quota Statistics Analyzer

YouTube API Quotaの使用統計を分析するモジュール
"""

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class QuotaStatsAnalyzer:
    """Quota使用統計分析エンジン"""

    def __init__(self, quota_file: Path | str):
        """
        初期化

        Args:
            quota_file: youtube_quota.jsonファイルのパス
        """
        self.quota_file = Path(quota_file)
        self.data: dict[str, Any] = {}
        self._load_data()

    def _load_data(self) -> None:
        """Quotaデータを読み込み"""
        if not self.quota_file.exists():
            logger.warning(f"Quota file not found: {self.quota_file}")
            self.data = {}
            return

        try:
            with open(self.quota_file, "r", encoding="utf-8") as f:
                self.data = json.load(f)
            logger.info(f"✅ Loaded quota data from {self.quota_file}")
        except Exception as e:
            logger.error(f"❌ Failed to load quota data: {e}")
            self.data = {}

    def get_current_stats(self) -> dict[str, Any]:
        """
        現在の統計情報を取得

        Returns:
            統計情報辞書
        """
        if not self.data:
            return {
                "quota_used": 0,
                "quota_limit": 10000,
                "usage_percentage": 0.0,
                "operations_today": 0,
                "last_updated": None,
            }

        quota_used = self.data.get("quota_used", 0)
        quota_limit = 10000
        last_updated = self.data.get("last_updated")

        return {
            "quota_used": quota_used,
            "quota_limit": quota_limit,
            "usage_percentage": round((quota_used / quota_limit) * 100, 2),
            "operations_today": len(self.data.get("operation_history", [])),
            "last_updated": last_updated,
            "last_reset": self.data.get("last_reset"),
        }

    def get_operation_breakdown(self) -> dict[str, dict[str, int]]:
        """
        操作別のQuota使用内訳を取得

        Returns:
            操作別統計辞書
        """
        operation_history = self.data.get("operation_history", [])
        breakdown: dict[str, dict[str, int]] = defaultdict(lambda: {"count": 0, "total_cost": 0})

        for entry in operation_history:
            operation = entry.get("operation", "UNKNOWN")
            cost = entry.get("cost", 0)
            count = entry.get("count", 1)

            breakdown[operation]["count"] += count
            breakdown[operation]["total_cost"] += cost

        return dict(breakdown)

    def get_channel_breakdown(self) -> dict[str, dict[str, Any]]:
        """
        チャンネル別のQuota使用内訳を取得

        Returns:
            チャンネル別統計辞書
        """
        operation_history = self.data.get("operation_history", [])
        breakdown: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "count": 0,
                "total_cost": 0,
                "priority": None,
                "max_results_used": [],
            }
        )

        for entry in operation_history:
            metadata = entry.get("metadata", {})
            channel_name = metadata.get("channel_name")

            if not channel_name:
                continue

            cost = entry.get("cost", 0)
            count = entry.get("count", 1)
            priority = metadata.get("priority")
            max_results = metadata.get("max_results")

            breakdown[channel_name]["count"] += count
            breakdown[channel_name]["total_cost"] += cost

            if priority is not None and breakdown[channel_name]["priority"] is None:
                breakdown[channel_name]["priority"] = priority

            if max_results is not None:
                breakdown[channel_name]["max_results_used"].append(max_results)

        # 平均maxResults計算
        for channel_data in breakdown.values():
            max_results_list = channel_data["max_results_used"]
            if max_results_list:
                channel_data["avg_max_results"] = round(
                    sum(max_results_list) / len(max_results_list), 1
                )
            else:
                channel_data["avg_max_results"] = None
            del channel_data["max_results_used"]  # 詳細は不要

        return dict(breakdown)

    def get_hourly_usage(self) -> dict[int, int]:
        """
        時間帯別のQuota使用量を取得

        Returns:
            時間帯別使用量辞書（キー: 0-23時）
        """
        operation_history = self.data.get("operation_history", [])
        hourly_usage: dict[int, int] = defaultdict(int)

        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            if not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                hour = timestamp.hour
                cost = entry.get("cost", 0)
                hourly_usage[hour] += cost
            except Exception as e:
                logger.debug(f"Failed to parse timestamp: {timestamp_str}, error: {e}")
                continue

        return dict(hourly_usage)

    def get_cost_efficiency(self) -> dict[str, float]:
        """
        チャンネルのコスト効率を計算（仮: 発見動画数がないため、操作あたりコストで代用）

        Returns:
            チャンネル別コスト効率辞書
        """
        channel_breakdown = self.get_channel_breakdown()
        efficiency: dict[str, float] = {}

        for channel, data in channel_breakdown.items():
            count = data["count"]
            total_cost = data["total_cost"]
            if count > 0:
                efficiency[channel] = round(total_cost / count, 2)
            else:
                efficiency[channel] = 0.0

        return efficiency

    def get_trend_analysis(self, hours_back: int = 24) -> dict[str, Any]:
        """
        トレンド分析（指定時間内の使用傾向）

        Args:
            hours_back: 過去何時間分を分析するか

        Returns:
            トレンド分析結果
        """
        operation_history = self.data.get("operation_history", [])
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours_back)

        recent_operations = []
        total_cost_recent = 0

        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            if not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp >= cutoff_time:
                    recent_operations.append(entry)
                    total_cost_recent += entry.get("cost", 0)
            except Exception:
                continue

        # 1時間あたりの平均使用量
        avg_per_hour = round(total_cost_recent / hours_back, 2) if hours_back > 0 else 0

        # 24時間での予測使用量
        projected_daily = round(avg_per_hour * 24, 0)

        return {
            "hours_analyzed": hours_back,
            "operations_in_period": len(recent_operations),
            "quota_used_in_period": total_cost_recent,
            "avg_quota_per_hour": avg_per_hour,
            "projected_daily_usage": projected_daily,
            "projected_usage_percentage": round((projected_daily / 10000) * 100, 2),
        }

    def generate_report(self) -> dict[str, Any]:
        """
        包括的な統計レポートを生成

        Returns:
            統計レポート辞書
        """
        return {
            "current_stats": self.get_current_stats(),
            "operation_breakdown": self.get_operation_breakdown(),
            "channel_breakdown": self.get_channel_breakdown(),
            "hourly_usage": self.get_hourly_usage(),
            "cost_efficiency": self.get_cost_efficiency(),
            "trend_analysis": self.get_trend_analysis(),
        }
