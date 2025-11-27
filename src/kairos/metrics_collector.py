#!/usr/bin/env python3
"""
KAIROS Metrics Collector
KAIROS操作のメトリクス収集と分析
"""

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class MetricsCollector:
    """メトリクス収集システム"""

    def __init__(self, kairos_dir: str) -> None:
        """
        初期化

        Args:
            kairos_dir: KAIROSディレクトリパス
        """
        self.kairos_dir = Path(kairos_dir)
        self.metrics_file = self.kairos_dir / "kairos_metrics.json"

        # メトリクスデータ
        self.metrics: dict[str, Any] = self._load_metrics()

        # セッション開始時刻
        self.session_start = datetime.now()

    def record_task_analysis(self, analysis: dict[str, Any]) -> None:
        """
        タスク分析結果を記録

        Args:
            analysis: 分析結果
        """
        if "task_analyses" not in self.metrics:
            self.metrics["task_analyses"] = []

        self.metrics["task_analyses"].append(
            {
                "timestamp": analysis.get("timestamp", datetime.now().isoformat()),
                "complexity_level": analysis.get("complexity_level"),
                "complexity_score": analysis.get("complexity_score"),
                "should_delegate": analysis.get("should_delegate", False),
                "agent_type": analysis.get("recommendations", {}).get("agent_type"),
            }
        )

        self._save_metrics()

        logger.debug(f"📊 Recorded task analysis: {analysis.get('complexity_level')}")

    def record_delegation(self, task_description: str, agent_type: str, success: bool) -> None:
        """
        サブエージェント委譲を記録

        Args:
            task_description: タスク説明
            agent_type: エージェントタイプ
            success: 成功したか
        """
        if "delegations" not in self.metrics:
            self.metrics["delegations"] = []

        self.metrics["delegations"].append(
            {
                "timestamp": datetime.now().isoformat(),
                "task": task_description[:100],
                "agent_type": agent_type,
                "success": success,
            }
        )

        self._save_metrics()

        logger.info(f"🤖 Recorded delegation: {agent_type} - {'✅' if success else '❌'}")

    def record_token_usage(self, operation: str, tokens: int) -> None:
        """
        トークン使用量を記録

        Args:
            operation: 操作名
            tokens: トークン数
        """
        if "token_usage" not in self.metrics:
            self.metrics["token_usage"] = []

        self.metrics["token_usage"].append(
            {
                "timestamp": datetime.now().isoformat(),
                "operation": operation,
                "tokens": tokens,
            }
        )

        self._save_metrics()

    def record_duplicate_detection(self, task_description: str, similarity: float) -> None:
        """
        二度手間検出を記録

        Args:
            task_description: タスク説明
            similarity: 類似度
        """
        if "duplicate_detections" not in self.metrics:
            self.metrics["duplicate_detections"] = []

        self.metrics["duplicate_detections"].append(
            {
                "timestamp": datetime.now().isoformat(),
                "task": task_description[:100],
                "similarity": similarity,
            }
        )

        self._save_metrics()

        logger.warning(f"⚠️ Duplicate detected: {similarity:.2%} similarity")

    def get_summary(self) -> dict[str, Any]:
        """
        メトリクスサマリーを取得

        Returns:
            サマリー情報
        """
        summary = {
            "session_duration_seconds": (datetime.now() - self.session_start).total_seconds(),
            "total_tasks_analyzed": len(self.metrics.get("task_analyses", [])),
            "total_delegations": len(self.metrics.get("delegations", [])),
            "total_duplicates_detected": len(self.metrics.get("duplicate_detections", [])),
        }

        # 複雑度レベルの分布
        task_analyses = self.metrics.get("task_analyses", [])
        if task_analyses:
            complexity_distribution = defaultdict(int)
            for analysis in task_analyses:
                level = analysis.get("complexity_level", "UNKNOWN")
                complexity_distribution[level] += 1

            summary["complexity_distribution"] = dict(complexity_distribution)

            # 委譲率
            delegations_count = sum(1 for a in task_analyses if a.get("should_delegate", False))
            summary["delegation_rate"] = (
                delegations_count / len(task_analyses) if task_analyses else 0
            )

        # 委譲成功率
        delegations = self.metrics.get("delegations", [])
        if delegations:
            success_count = sum(1 for d in delegations if d.get("success", False))
            summary["delegation_success_rate"] = success_count / len(delegations)

        # トークン使用統計
        token_usage = self.metrics.get("token_usage", [])
        if token_usage:
            total_tokens = sum(t.get("tokens", 0) for t in token_usage)
            summary["total_tokens_used"] = total_tokens
            summary["average_tokens_per_operation"] = (
                total_tokens / len(token_usage) if token_usage else 0
            )

        # 二度手間検出統計
        duplicates = self.metrics.get("duplicate_detections", [])
        if duplicates:
            summary["duplicate_prevention_count"] = len(duplicates)
            avg_similarity = sum(d.get("similarity", 0) for d in duplicates) / len(duplicates)
            summary["average_duplicate_similarity"] = avg_similarity

        return summary

    def get_time_series_data(self, metric_type: str, hours: int = 24) -> list[dict[str, Any]]:
        """
        時系列データを取得

        Args:
            metric_type: メトリクスタイプ（task_analyses/delegations/token_usage）
            hours: 過去何時間分か

        Returns:
            時系列データ
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)

        data = self.metrics.get(metric_type, [])

        # 指定時間内のデータのみフィルタ
        filtered = []
        for item in data:
            timestamp_str = item.get("timestamp", "")
            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp >= cutoff_time:
                    filtered.append(item)
            except ValueError:
                continue

        return filtered

    def get_agent_performance(self) -> dict[str, Any]:
        """
        エージェントタイプ別のパフォーマンス統計

        Returns:
            エージェント別統計
        """
        delegations = self.metrics.get("delegations", [])

        if not delegations:
            return {}

        agent_stats = defaultdict(lambda: {"total": 0, "success": 0, "failure": 0})

        for delegation in delegations:
            agent_type = delegation.get("agent_type", "unknown")
            agent_stats[agent_type]["total"] += 1

            if delegation.get("success", False):
                agent_stats[agent_type]["success"] += 1
            else:
                agent_stats[agent_type]["failure"] += 1

        # 成功率を計算
        for agent_type, stats in agent_stats.items():
            stats["success_rate"] = stats["success"] / stats["total"] if stats["total"] > 0 else 0

        return dict(agent_stats)

    def _load_metrics(self) -> dict[str, Any]:
        """
        メトリクスをロード

        Returns:
            メトリクスデータ
        """
        if self.metrics_file.exists():
            with self.metrics_file.open() as f:
                return json.load(f)
        return {}

    def _save_metrics(self) -> None:
        """メトリクスを保存"""
        with self.metrics_file.open("w") as f:
            json.dump(self.metrics, f, indent=2, ensure_ascii=False)

    def export_report(self, output_file: str) -> None:
        """
        レポートをエクスポート

        Args:
            output_file: 出力ファイルパス
        """
        report = {
            "generated_at": datetime.now().isoformat(),
            "summary": self.get_summary(),
            "agent_performance": self.get_agent_performance(),
            "recent_task_analyses": self.get_time_series_data("task_analyses", 24),
            "recent_delegations": self.get_time_series_data("delegations", 24),
        }

        output_path = Path(output_file)
        with output_path.open("w") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        logger.info(f"📄 Metrics report exported to: {output_path}")
