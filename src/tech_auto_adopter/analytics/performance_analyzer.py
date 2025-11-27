#!/usr/bin/env python3
"""
Channel Performance Analyzer

チャンネル別のパフォーマンスとROIを分析するモジュール
"""

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class ChannelPerformanceAnalyzer:
    """チャンネルパフォーマンス分析エンジン"""

    def __init__(self, quota_file: Path | str, discovery_file: Path | str):
        """
        初期化

        Args:
            quota_file: youtube_quota.jsonファイルのパス
            discovery_file: youtube_discoveries.jsonlファイルのパス
        """
        self.quota_file = Path(quota_file)
        self.discovery_file = Path(discovery_file)
        self.quota_data: dict[str, Any] = {}
        self.discoveries: list[dict[str, Any]] = []
        self._load_data()

    def _load_data(self) -> None:
        """データを読み込み"""
        # Quotaデータ読み込み
        if self.quota_file.exists():
            try:
                with open(self.quota_file, "r", encoding="utf-8") as f:
                    self.quota_data = json.load(f)
                logger.info(f"✅ Loaded quota data from {self.quota_file}")
            except Exception as e:
                logger.error(f"❌ Failed to load quota data: {e}")
                self.quota_data = {}
        else:
            logger.warning(f"Quota file not found: {self.quota_file}")
            self.quota_data = {}

        # 発見データ読み込み（JSONL形式）
        if self.discovery_file.exists():
            try:
                with open(self.discovery_file, "r", encoding="utf-8") as f:
                    self.discoveries = [
                        json.loads(line.strip())
                        for line in f
                        if line.strip()
                    ]
                logger.info(f"✅ Loaded {len(self.discoveries)} discoveries from {self.discovery_file}")
            except Exception as e:
                logger.error(f"❌ Failed to load discoveries: {e}")
                self.discoveries = []
        else:
            logger.warning(f"Discovery file not found: {self.discovery_file}")
            self.discoveries = []

    def calculate_channel_roi(self) -> dict[str, dict[str, Any]]:
        """
        チャンネル別のROI（投資対効果）を計算

        Returns:
            チャンネル別ROI辞書
        """
        operation_history = self.quota_data.get("operation_history", [])

        # チャンネル別コスト集計
        channel_costs: dict[str, int] = defaultdict(int)
        for entry in operation_history:
            metadata = entry.get("metadata", {})
            channel_name = metadata.get("channel_name")
            if channel_name:
                channel_costs[channel_name] += entry.get("cost", 0)

        # チャンネル別発見動画数
        channel_discoveries: dict[str, int] = defaultdict(int)
        for discovery in self.discoveries:
            # 'channel_name' または 'channel' フィールドをサポート（互換性）
            channel_name = discovery.get("channel_name") or discovery.get("channel")
            if channel_name:
                channel_discoveries[channel_name] += 1

        # ROI計算
        roi_results: dict[str, dict[str, Any]] = {}
        for channel in set(list(channel_costs.keys()) + list(channel_discoveries.keys())):
            cost = channel_costs.get(channel, 0)
            discoveries_count = channel_discoveries.get(channel, 0)

            # コストあたりの発見数
            discoveries_per_quota = (
                round(discoveries_count / cost, 3) if cost > 0 else 0
            )

            # ROIスコア（発見数 / コスト * 100）
            roi_score = round((discoveries_count / max(cost, 1)) * 100, 2)

            roi_results[channel] = {
                "total_cost": cost,
                "discoveries_count": discoveries_count,
                "discoveries_per_quota_unit": discoveries_per_quota,
                "roi_score": roi_score,
                "efficiency_rating": self._get_efficiency_rating(roi_score),
            }

        return roi_results

    def _get_efficiency_rating(self, roi_score: float) -> str:
        """
        ROIスコアから効率性評価を取得

        Args:
            roi_score: ROIスコア

        Returns:
            評価（excellent/good/average/poor）
        """
        if roi_score >= 5.0:
            return "excellent"
        elif roi_score >= 2.0:
            return "good"
        elif roi_score >= 0.5:
            return "average"
        else:
            return "poor"

    def analyze_channel_activity(self, days_back: int = 7) -> dict[str, dict[str, Any]]:
        """
        チャンネルの活動状況を分析

        Args:
            days_back: 分析対象日数

        Returns:
            チャンネル別活動分析辞書
        """
        cutoff_time = datetime.now(timezone.utc) - timedelta(days=days_back)

        # 期間内の発見をフィルタ
        recent_discoveries = [
            d for d in self.discoveries
            if datetime.fromisoformat(d.get("published_at", "1970-01-01T00:00:00+00:00")) >= cutoff_time
        ]

        # チャンネル別集計
        channel_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "video_count": 0,
                "total_views": 0,
                "avg_views_per_video": 0,
                "upload_frequency": 0,
            }
        )

        for discovery in recent_discoveries:
            # 'channel_name' または 'channel' フィールドをサポート（互換性）
            channel_name = discovery.get("channel_name") or discovery.get("channel")
            if not channel_name:
                continue

            views = discovery.get("view_count", 0)
            channel_stats[channel_name]["video_count"] += 1
            channel_stats[channel_name]["total_views"] += views

        # 平均値計算
        for channel, stats in channel_stats.items():
            video_count = stats["video_count"]
            if video_count > 0:
                stats["avg_views_per_video"] = round(stats["total_views"] / video_count, 0)
                # 動画数 / 日数 = アップロード頻度（動画/日）
                stats["upload_frequency"] = round(video_count / days_back, 2)

        return dict(channel_stats)

    def compare_channels(self) -> list[dict[str, Any]]:
        """
        チャンネルを総合的に比較

        Returns:
            チャンネル比較リスト（スコア降順）
        """
        roi_data = self.calculate_channel_roi()
        activity_data = self.analyze_channel_activity(days_back=7)

        comparison_results = []

        for channel in set(list(roi_data.keys()) + list(activity_data.keys())):
            roi_info = roi_data.get(channel, {})
            activity_info = activity_data.get(channel, {})

            # 総合スコア計算（ROIスコア + 活動性ボーナス）
            roi_score = roi_info.get("roi_score", 0)
            video_count = activity_info.get("video_count", 0)
            activity_bonus = min(video_count * 0.5, 5)  # 最大+5ポイント
            total_score = roi_score + activity_bonus

            comparison_results.append({
                "channel_name": channel,
                "total_score": round(total_score, 2),
                "roi_score": roi_score,
                "efficiency_rating": roi_info.get("efficiency_rating", "unknown"),
                "discoveries_count": roi_info.get("discoveries_count", 0),
                "total_cost": roi_info.get("total_cost", 0),
                "video_count_last_7d": video_count,
                "upload_frequency": activity_info.get("upload_frequency", 0),
                "avg_views": activity_info.get("avg_views_per_video", 0),
            })

        # スコア降順でソート
        comparison_results.sort(key=lambda x: x["total_score"], reverse=True)

        return comparison_results

    def identify_underperforming_channels(self, threshold: float = 1.0) -> list[dict[str, Any]]:
        """
        パフォーマンスが低いチャンネルを特定

        Args:
            threshold: ROIスコア閾値（これ以下を低パフォーマンスとみなす）

        Returns:
            低パフォーマンスチャンネルリスト
        """
        roi_data = self.calculate_channel_roi()

        underperforming = []
        for channel, data in roi_data.items():
            roi_score = data["roi_score"]
            if roi_score < threshold:
                underperforming.append({
                    "channel_name": channel,
                    "roi_score": roi_score,
                    "efficiency_rating": data["efficiency_rating"],
                    "total_cost": data["total_cost"],
                    "discoveries_count": data["discoveries_count"],
                    "recommendation": self._get_recommendation(data),
                })

        # ROIスコア昇順（最も低いものが先頭）
        underperforming.sort(key=lambda x: x["roi_score"])

        return underperforming

    def _get_recommendation(self, channel_data: dict[str, Any]) -> str:
        """
        チャンネルデータに基づいた推奨事項を生成

        Args:
            channel_data: チャンネルデータ

        Returns:
            推奨事項文字列
        """
        roi_score = channel_data["roi_score"]
        discoveries = channel_data["discoveries_count"]
        cost = channel_data["total_cost"]

        if discoveries == 0 and cost > 100:
            return "監視を停止するか、スキャン頻度を大幅に削減することを推奨"
        elif roi_score < 0.5:
            return "優先度を下げるか、maxResultsを削減して効率化"
        elif roi_score < 1.0:
            return "スキャン間隔を延長するか、優先度を見直し"
        else:
            return "現状維持"

    def identify_high_value_channels(self, top_n: int = 5) -> list[dict[str, Any]]:
        """
        高価値チャンネルを特定

        Args:
            top_n: 取得する上位チャンネル数

        Returns:
            高価値チャンネルリスト
        """
        comparison = self.compare_channels()
        return comparison[:top_n]

    def get_optimization_suggestions(self) -> list[dict[str, str]]:
        """
        パフォーマンスデータに基づいた最適化提案を生成

        Returns:
            最適化提案リスト
        """
        suggestions = []

        # 低パフォーマンスチャンネル
        underperforming = self.identify_underperforming_channels(threshold=1.0)
        if underperforming:
            total_wasted_cost = sum(ch["total_cost"] for ch in underperforming)
            suggestions.append({
                "level": "warning",
                "category": "low_roi_channels",
                "message": f"⚠️ {len(underperforming)}個のチャンネルがROI 1.0未満（合計{total_wasted_cost} units消費）",
                "action": "これらのチャンネルの優先度を下げるか、監視頻度を削減してください",
                "affected_channels": [ch["channel_name"] for ch in underperforming[:3]],
            })

        # 高価値チャンネル
        high_value = self.identify_high_value_channels(top_n=3)
        if high_value:
            suggestions.append({
                "level": "success",
                "category": "high_value_channels",
                "message": f"✅ 上位3チャンネルの平均ROIスコア: {sum(ch['total_score'] for ch in high_value) / len(high_value):.2f}",
                "action": "これらのチャンネルは優先度を維持または引き上げてください",
                "affected_channels": [ch["channel_name"] for ch in high_value],
            })

        # 活動性分析
        activity = self.analyze_channel_activity(days_back=7)
        inactive_channels = [
            ch for ch, data in activity.items()
            if data["video_count"] == 0
        ]
        if inactive_channels:
            suggestions.append({
                "level": "info",
                "category": "inactive_channels",
                "message": f"📊 {len(inactive_channels)}個のチャンネルが過去7日間動画を投稿していません",
                "action": "スキャン頻度を週1回に削減するか、一時的に監視を停止することを検討",
                "affected_channels": inactive_channels[:3],
            })

        return suggestions

    def generate_performance_report(self) -> dict[str, Any]:
        """
        包括的なパフォーマンスレポートを生成

        Returns:
            パフォーマンスレポート辞書
        """
        return {
            "channel_roi": self.calculate_channel_roi(),
            "channel_activity": self.analyze_channel_activity(days_back=7),
            "channel_comparison": self.compare_channels(),
            "high_value_channels": self.identify_high_value_channels(top_n=5),
            "underperforming_channels": self.identify_underperforming_channels(threshold=1.0),
            "optimization_suggestions": self.get_optimization_suggestions(),
        }
