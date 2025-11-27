#!/usr/bin/env python3
"""
Anomaly Detector

Quota使用パターンの異常を検出するモジュール
"""

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """異常検出エンジン"""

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

    def detect_usage_spikes(self, hours_window: int = 1, spike_threshold: float = 2.0) -> list[dict[str, Any]]:
        """
        使用量の急増を検出

        Args:
            hours_window: 検出ウィンドウ（時間）
            spike_threshold: 急増閾値（平均の何倍で急増とみなすか）

        Returns:
            検出された急増リスト
        """
        operation_history = self.data.get("operation_history", [])

        # 時間帯別の使用量を計算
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
            except Exception:
                continue

        if not hourly_usage:
            return []

        # 平均使用量を計算
        avg_usage = sum(hourly_usage.values()) / len(hourly_usage)

        # 急増を検出
        spikes = []
        for hour, usage in hourly_usage.items():
            if usage > avg_usage * spike_threshold:
                spikes.append({
                    "hour": hour,
                    "usage": usage,
                    "average": round(avg_usage, 2),
                    "spike_ratio": round(usage / avg_usage, 2),
                    "severity": self._get_spike_severity(usage / avg_usage),
                })

        # spike_ratio降順でソート
        spikes.sort(key=lambda x: x["spike_ratio"], reverse=True)

        return spikes

    def _get_spike_severity(self, ratio: float) -> str:
        """
        急増の深刻度を取得

        Args:
            ratio: 平均の何倍か

        Returns:
            深刻度（critical/high/medium）
        """
        if ratio >= 5.0:
            return "critical"
        elif ratio >= 3.0:
            return "high"
        else:
            return "medium"

    def detect_unusual_operations(self) -> list[dict[str, Any]]:
        """
        通常と異なる操作パターンを検出

        Returns:
            検出された異常操作リスト
        """
        operation_history = self.data.get("operation_history", [])

        # 操作別の平均コスト
        operation_costs: dict[str, list[int]] = defaultdict(list)

        for entry in operation_history:
            operation = entry.get("operation", "UNKNOWN")
            cost = entry.get("cost", 0)
            operation_costs[operation].append(cost)

        # 異常なコストを検出
        anomalies = []
        for operation, costs in operation_costs.items():
            if not costs:
                continue

            avg_cost = sum(costs) / len(costs)
            max_cost = max(costs)
            min_cost = min(costs)

            # コストが予想と大きく異なる場合
            if max_cost > avg_cost * 2 or (avg_cost > 0 and min_cost < avg_cost * 0.5):
                anomalies.append({
                    "operation": operation,
                    "avg_cost": round(avg_cost, 2),
                    "max_cost": max_cost,
                    "min_cost": min_cost,
                    "occurrences": len(costs),
                    "anomaly_type": "cost_variance",
                })

        return anomalies

    def detect_failed_operations(self, hours_back: int = 24) -> list[dict[str, Any]]:
        """
        失敗した操作を検出（実装では操作履歴から推測）

        Args:
            hours_back: 検出対象期間（時間）

        Returns:
            検出された失敗操作リスト
        """
        operation_history = self.data.get("operation_history", [])
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours_back)

        # 操作別の頻度を集計
        operation_frequency: dict[str, int] = defaultdict(int)
        recent_operations = []

        for entry in operation_history:
            timestamp_str = entry.get("timestamp")
            if not timestamp_str:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp >= cutoff_time:
                    operation = entry.get("operation", "UNKNOWN")
                    operation_frequency[operation] += 1
                    recent_operations.append(entry)
            except Exception:
                continue

        # 通常のパターンと比較して異常を検出
        # （ここでは簡易実装として、0コスト操作を失敗とみなす）
        failures = []
        for entry in recent_operations:
            cost = entry.get("cost", 0)
            if cost == 0:
                failures.append({
                    "timestamp": entry.get("timestamp"),
                    "operation": entry.get("operation"),
                    "metadata": entry.get("metadata", {}),
                    "issue": "zero_cost_operation",
                })

        return failures

    def detect_quota_waste(self) -> list[dict[str, Any]]:
        """
        Quotaの無駄遣いを検出

        Returns:
            検出された無駄遣いリスト
        """
        operation_history = self.data.get("operation_history", [])

        # チャンネル別の操作統計
        channel_operations: dict[str, dict[str, int]] = defaultdict(
            lambda: {"search_count": 0, "total_cost": 0, "discoveries": 0}
        )

        for entry in operation_history:
            metadata = entry.get("metadata", {})
            channel_name = metadata.get("channel_name")
            operation = entry.get("operation", "")

            if not channel_name:
                continue

            cost = entry.get("cost", 0)
            channel_operations[channel_name]["total_cost"] += cost

            if operation == "SEARCH":
                channel_operations[channel_name]["search_count"] += 1

        # 無駄遣いを検出（コストが高いが結果が少ない）
        waste_detected = []
        for channel, stats in channel_operations.items():
            cost = stats["total_cost"]
            searches = stats["search_count"]

            # 100 units以上使っているがサーチが少ない
            if cost >= 100 and searches < 2:
                waste_detected.append({
                    "channel": channel,
                    "total_cost": cost,
                    "search_count": searches,
                    "waste_type": "low_activity_high_cost",
                    "recommendation": "スキャン頻度を削減するか、チャンネルを削除",
                })

        # コスト降順でソート
        waste_detected.sort(key=lambda x: x["total_cost"], reverse=True)

        return waste_detected

    def detect_rate_limit_risks(self) -> dict[str, Any]:
        """
        レート制限リスクを検出

        Returns:
            リスク分析辞書
        """
        quota_used = self.data.get("quota_used", 0)
        quota_remaining = 10000 - quota_used
        usage_percentage = (quota_used / 10000) * 100

        # リスクレベル判定
        if usage_percentage >= 95:
            risk_level = "critical"
            message = "⚠️ Quota使用率が95%を超えています - 即座に対応が必要"
        elif usage_percentage >= 85:
            risk_level = "high"
            message = "⚠️ Quota使用率が85%を超えています - 注意が必要"
        elif usage_percentage >= 70:
            risk_level = "medium"
            message = "📊 Quota使用率が70%を超えています - 監視が必要"
        else:
            risk_level = "low"
            message = "✅ Quota使用率は正常範囲内です"

        # 直近1時間の使用ペース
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

        # 現在のペースで上限到達までの時間
        if recent_cost > 0:
            hours_to_limit = quota_remaining / recent_cost
            will_exceed_today = hours_to_limit < 24
        else:
            hours_to_limit = float("inf")
            will_exceed_today = False

        return {
            "risk_level": risk_level,
            "message": message,
            "quota_used": quota_used,
            "quota_remaining": quota_remaining,
            "usage_percentage": round(usage_percentage, 2),
            "recent_hourly_rate": recent_cost,
            "hours_to_limit": hours_to_limit if hours_to_limit != float("inf") else None,
            "will_exceed_today": will_exceed_today,
        }

    def detect_all_anomalies(self) -> dict[str, Any]:
        """
        すべての異常検出を実行

        Returns:
            包括的な異常検出レポート
        """
        return {
            "usage_spikes": self.detect_usage_spikes(hours_window=1, spike_threshold=2.0),
            "unusual_operations": self.detect_unusual_operations(),
            "failed_operations": self.detect_failed_operations(hours_back=24),
            "quota_waste": self.detect_quota_waste(),
            "rate_limit_risks": self.detect_rate_limit_risks(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def get_anomaly_summary(self) -> dict[str, Any]:
        """
        異常検出結果のサマリーを生成

        Returns:
            サマリー辞書
        """
        anomalies = self.detect_all_anomalies()

        total_issues = (
            len(anomalies["usage_spikes"]) +
            len(anomalies["unusual_operations"]) +
            len(anomalies["failed_operations"]) +
            len(anomalies["quota_waste"])
        )

        rate_limit_risk = anomalies["rate_limit_risks"]["risk_level"]

        return {
            "total_anomalies_detected": total_issues,
            "usage_spikes_count": len(anomalies["usage_spikes"]),
            "unusual_operations_count": len(anomalies["unusual_operations"]),
            "failed_operations_count": len(anomalies["failed_operations"]),
            "quota_waste_count": len(anomalies["quota_waste"]),
            "rate_limit_risk_level": rate_limit_risk,
            "requires_immediate_action": rate_limit_risk in ["critical", "high"] or total_issues > 10,
        }
