#!/usr/bin/env python3
"""
Quota Predictor

過去のQuota使用データから将来の使用量を予測するモジュール
"""

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class QuotaPredictor:
    """Quota使用量予測エンジン"""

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

    def predict_daily_usage(self, hours_sample: int = 6) -> dict[str, Any]:
        """
        直近数時間のデータから1日のQuota使用量を予測

        Args:
            hours_sample: サンプリング期間（時間）

        Returns:
            予測結果辞書
        """
        operation_history = self.data.get("operation_history", [])
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours_sample)

        recent_cost = 0
        recent_operations = []

        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            if not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp >= cutoff_time:
                    recent_cost += entry.get("cost", 0)
                    recent_operations.append(entry)
            except Exception:
                continue

        # 1時間あたりの平均コスト
        avg_per_hour = recent_cost / hours_sample if hours_sample > 0 else 0

        # 24時間での予測
        predicted_daily = round(avg_per_hour * 24, 0)
        predicted_usage_pct = round((predicted_daily / 10000) * 100, 2)

        # 信頼度（サンプル数が多いほど高い）
        confidence = min(100, (len(recent_operations) / 10) * 100)

        return {
            "predicted_daily_usage": predicted_daily,
            "predicted_usage_percentage": predicted_usage_pct,
            "confidence_score": round(confidence, 1),
            "sample_hours": hours_sample,
            "sample_operations": len(recent_operations),
            "avg_cost_per_hour": round(avg_per_hour, 2),
            "will_exceed_limit": predicted_daily > 10000,
        }

    def predict_time_to_limit(self) -> dict[str, Any]:
        """
        現在のペースでQuota上限に達するまでの時間を予測

        Returns:
            予測結果辞書
        """
        quota_used = self.data.get("quota_used", 0)
        quota_remaining = 10000 - quota_used

        # 直近1時間の使用量
        operation_history = self.data.get("operation_history", [])
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=1)

        recent_cost = 0
        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            if not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp >= cutoff_time:
                    recent_cost += entry.get("cost", 0)
            except Exception:
                continue

        # 時間あたりの使用量が0の場合
        if recent_cost == 0:
            return {
                "time_to_limit_hours": float("inf"),
                "estimated_limit_time": None,
                "current_hourly_rate": 0,
                "quota_remaining": quota_remaining,
                "warning": "No recent activity detected",
            }

        # 上限到達までの時間（時間単位）
        hours_to_limit = quota_remaining / recent_cost

        # 到達予測時刻
        estimated_time = datetime.now(timezone.utc) + timedelta(hours=hours_to_limit)

        return {
            "time_to_limit_hours": round(hours_to_limit, 2),
            "estimated_limit_time": estimated_time.isoformat(),
            "current_hourly_rate": recent_cost,
            "quota_remaining": quota_remaining,
            "warning": "Will exceed limit today" if hours_to_limit < 24 else None,
        }

    def predict_by_channel(self) -> dict[str, dict[str, Any]]:
        """
        チャンネル別の将来使用量を予測

        Returns:
            チャンネル別予測辞書
        """
        operation_history = self.data.get("operation_history", [])
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=6)

        channel_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"recent_cost": 0, "recent_operations": 0}
        )

        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            metadata = entry.get("metadata", {})
            channel_name = metadata.get("channel_name")

            if not channel_name or not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp >= cutoff_time:
                    cost = entry.get("cost", 0)
                    channel_stats[channel_name]["recent_cost"] += cost
                    channel_stats[channel_name]["recent_operations"] += 1
            except Exception:
                continue

        # 各チャンネルの1日あたり予測使用量
        predictions: dict[str, dict[str, Any]] = {}
        for channel, stats in channel_stats.items():
            avg_per_hour = stats["recent_cost"] / 6
            predicted_daily = round(avg_per_hour * 24, 0)

            predictions[channel] = {
                "predicted_daily_cost": predicted_daily,
                "recent_operations": stats["recent_operations"],
                "avg_cost_per_hour": round(avg_per_hour, 2),
                "estimated_percentage": round((predicted_daily / 10000) * 100, 2),
            }

        return predictions

    def get_usage_trend(self, days_back: int = 7) -> dict[str, Any]:
        """
        過去N日間の使用トレンドを分析

        Args:
            days_back: 分析対象日数

        Returns:
            トレンド分析結果
        """
        operation_history = self.data.get("operation_history", [])

        # 日別使用量を集計
        daily_usage: dict[str, int] = defaultdict(int)

        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            if not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                date_key = timestamp.date().isoformat()
                cost = entry.get("cost", 0)
                daily_usage[date_key] += cost
            except Exception:
                continue

        # 最新N日間のデータを取得
        sorted_dates = sorted(daily_usage.keys(), reverse=True)[:days_back]
        recent_usage = [daily_usage[date] for date in sorted_dates]

        if not recent_usage:
            return {
                "trend": "insufficient_data",
                "avg_daily_usage": 0,
                "max_daily_usage": 0,
                "min_daily_usage": 0,
                "days_analyzed": 0,
            }

        avg_usage = sum(recent_usage) / len(recent_usage)
        max_usage = max(recent_usage)
        min_usage = min(recent_usage)

        # トレンド判定（直近3日の平均 vs 過去3日の平均）
        if len(recent_usage) >= 6:
            recent_avg = sum(recent_usage[:3]) / 3
            past_avg = sum(recent_usage[3:6]) / 3

            if recent_avg > past_avg * 1.2:
                trend = "increasing"
            elif recent_avg < past_avg * 0.8:
                trend = "decreasing"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"

        return {
            "trend": trend,
            "avg_daily_usage": round(avg_usage, 0),
            "max_daily_usage": max_usage,
            "min_daily_usage": min_usage,
            "days_analyzed": len(recent_usage),
            "daily_breakdown": dict(zip(sorted_dates, recent_usage)),
        }

    def get_recommendations(self) -> list[dict[str, str]]:
        """
        予測結果に基づいた推奨事項を生成

        Returns:
            推奨事項リスト
        """
        recommendations = []

        # 1日予測
        daily_prediction = self.predict_daily_usage(hours_sample=6)
        if daily_prediction["will_exceed_limit"]:
            recommendations.append({
                "level": "critical",
                "message": f"⚠️ 予測使用量 {daily_prediction['predicted_daily_usage']} units - 上限超過の可能性",
                "action": "低優先度チャンネルの監視を削減するか、スキャン間隔を延長してください",
            })

        # 上限到達時間
        time_prediction = self.predict_time_to_limit()
        if (
            time_prediction["time_to_limit_hours"] != float("inf")
            and time_prediction["time_to_limit_hours"] < 12
        ):
            recommendations.append({
                "level": "warning",
                "message": f"⏰ 約{time_prediction['time_to_limit_hours']:.1f}時間で上限到達予測",
                "action": "今後のスキャンを一時停止するか、最高優先度のみに絞ることを推奨",
            })

        # トレンド分析
        trend = self.get_usage_trend(days_back=7)
        if trend["trend"] == "increasing":
            recommendations.append({
                "level": "info",
                "message": "📈 使用量が増加傾向にあります",
                "action": "スキャン頻度の見直しや優先度設定の調整を検討してください",
            })

        # チャンネル別予測
        channel_predictions = self.predict_by_channel()
        high_usage_channels = [
            ch for ch, data in channel_predictions.items()
            if data["predicted_daily_cost"] > 2000
        ]
        if high_usage_channels:
            recommendations.append({
                "level": "info",
                "message": f"📊 高使用チャンネル: {', '.join(high_usage_channels)}",
                "action": "これらのチャンネルのスキャン頻度や maxResults を調整することでQuota節約可能",
            })

        # 推奨事項がない場合
        if not recommendations:
            recommendations.append({
                "level": "success",
                "message": "✅ 現在のQuota使用ペースは適切です",
                "action": "特別な対応は不要です",
            })

        return recommendations

    def generate_forecast_report(self) -> dict[str, Any]:
        """
        包括的な予測レポートを生成

        Returns:
            予測レポート辞書
        """
        return {
            "daily_prediction": self.predict_daily_usage(hours_sample=6),
            "time_to_limit": self.predict_time_to_limit(),
            "channel_predictions": self.predict_by_channel(),
            "usage_trend": self.get_usage_trend(days_back=7),
            "recommendations": self.get_recommendations(),
        }
