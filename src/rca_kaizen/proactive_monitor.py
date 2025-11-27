"""
RCA-Kaizen Loop: プロアクティブ監視システム

失敗が発生する前に予兆を検知し、事前対策を提案
"""

import asyncio
import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import aiofiles

from .failure_detector import FailureCategory, FailureDetector, FailureSeverity
from .ml_analyzer import MLAnalyzer

logger = logging.getLogger(__name__)


@dataclass
class AnomalySignal:
    """異常兆候シグナル"""

    timestamp: datetime
    signal_type: str  # metric_spike, pattern_deviation, trend_anomaly
    severity: str  # low, medium, high, critical
    description: str
    metrics: dict[str, float]
    predicted_failure: FailureCategory | None = None
    confidence: float = 0.0
    recommended_actions: list[str] = None


class ProactiveMonitor:
    """プロアクティブ監視エンジン"""

    def __init__(
        self, project_root: Path, detector: FailureDetector, ml_analyzer: MLAnalyzer
    ) -> None:
        self.project_root = project_root
        self.detector = detector
        self.ml_analyzer = ml_analyzer

        self.metrics_log = project_root / ".rca_kaizen" / "metrics_log.jsonl"
        self.metrics_log.parent.mkdir(parents=True, exist_ok=True)

        # 監視メトリクス
        self.metrics_history: list[dict[str, Any]] = []
        self.baseline_metrics: dict[str, float] = {}

        # アラートハンドラ
        self.alert_handlers: list[Callable[[AnomalySignal], None]] = []

        # 監視スレッド制御
        self.monitoring = False

    def add_alert_handler(self, handler: Callable[[AnomalySignal], None]) -> None:
        """アラートハンドラを追加"""
        self.alert_handlers.append(handler)

    async def start_monitoring(self, interval: int = 60) -> None:
        """監視開始（非同期）"""
        self.monitoring = True
        logger.info("Proactive monitoring started")

        while self.monitoring:
            try:
                await self._check_metrics()
                await asyncio.sleep(interval)
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(interval)

    def stop_monitoring(self) -> None:
        """監視停止"""
        self.monitoring = False
        logger.info("Proactive monitoring stopped")

    async def _check_metrics(self) -> None:
        """メトリクスをチェック"""

        # 1. システムメトリクス収集
        current_metrics = await self._collect_metrics()

        # 2. ベースライン更新
        if not self.baseline_metrics:
            self.baseline_metrics = current_metrics
            return

        # 3. 異常検知
        anomalies = self._detect_anomalies(current_metrics)

        # 4. アラート発火
        for anomaly in anomalies:
            await self._trigger_alert(anomaly)

        # 5. メトリクス履歴保存
        self._save_metrics(current_metrics)

    async def _collect_metrics(self) -> dict[str, float]:
        """システムメトリクスを収集"""

        metrics = {}

        # 1. 失敗イベントの頻度
        recent_events = self.detector.get_recent_events(hours=1)
        metrics["failure_count_1h"] = len(recent_events)

        # 重要度別カウント
        p0_count = sum(1 for e in recent_events if e.severity == FailureSeverity.P0_CRITICAL)
        p1_count = sum(1 for e in recent_events if e.severity == FailureSeverity.P1_HIGH)
        metrics["p0_count_1h"] = p0_count
        metrics["p1_count_1h"] = p1_count

        # 2. カテゴリ別頻度
        for category in FailureCategory:
            count = sum(1 for e in recent_events if e.category == category)
            metrics[f"{category.value}_count_1h"] = count

        # 3. テストカバレッジ（存在する場合）
        coverage_file = self.project_root / "htmlcov" / "index.html"
        if coverage_file.exists():
            coverage = self._extract_coverage(coverage_file)
            if coverage:
                metrics["test_coverage"] = coverage

        # 4. CI成功率（過去24時間）
        ci_stats = await self._get_ci_statistics()
        metrics.update(ci_stats)

        return metrics

    def _extract_coverage(self, coverage_file: Path) -> float | None:
        """カバレッジHTMLファイルから数値を抽出"""
        try:
            content = coverage_file.read_text()
            match = re.search(r'<span class="pc_cov">(\d+)%</span>', content)
            if match:
                return float(match.group(1))
        except Exception as e:
            logger.warning(f"Failed to extract coverage: {e}")
        return None

    async def _get_ci_statistics(self) -> dict[str, float]:
        """CI統計を取得"""

        stats = {
            "ci_success_rate_24h": 100.0,  # デフォルト
            "ci_avg_duration_24h": 0.0,
        }

        # GitHub Actions の workflow runs から取得（実装例）
        # 実際にはGitHub APIを呼び出す
        workflows_dir = self.project_root / ".github" / "workflows"

        if workflows_dir.exists():
            # 簡易実装: ローカルログから推定
            log_file = self.project_root / ".rca_kaizen" / "ci_log.jsonl"

            if log_file.exists():
                async with aiofiles.open(log_file) as f:
                    content = await f.read()
                    runs = [json.loads(line) for line in content.splitlines() if line.strip()]

                # 過去24時間
                cutoff = datetime.now() - timedelta(hours=24)
                recent_runs = [r for r in runs if datetime.fromisoformat(r["timestamp"]) >= cutoff]

                if recent_runs:
                    success_count = sum(1 for r in recent_runs if r["status"] == "success")
                    stats["ci_success_rate_24h"] = (success_count / len(recent_runs)) * 100

                    durations = [r.get("duration", 0) for r in recent_runs]
                    stats["ci_avg_duration_24h"] = (
                        sum(durations) / len(durations) if durations else 0.0
                    )

        return stats

    def _detect_anomalies(self, current_metrics: dict[str, float]) -> list[AnomalySignal]:
        """異常を検知"""

        anomalies = []

        # 1. スパイク検知（急激な増加）
        for key, value in current_metrics.items():
            baseline = self.baseline_metrics.get(key, 0.0)

            # 2倍以上の増加
            if baseline > 0 and value > baseline * 2:
                anomaly = AnomalySignal(
                    timestamp=datetime.now(),
                    signal_type="metric_spike",
                    severity="high" if "p0" in key or "p1" in key else "medium",
                    description=f"{key} が急増: {baseline:.2f} → {value:.2f}",
                    metrics={key: value, f"{key}_baseline": baseline},
                    confidence=0.8,
                )
                anomalies.append(anomaly)

        # 2. カバレッジ低下検知
        coverage = current_metrics.get("test_coverage", 100.0)
        baseline_coverage = self.baseline_metrics.get("test_coverage", 100.0)

        if coverage < baseline_coverage - 5.0:  # 5%以上低下
            anomaly = AnomalySignal(
                timestamp=datetime.now(),
                signal_type="pattern_deviation",
                severity="medium",
                description=f"テストカバレッジが低下: {baseline_coverage:.1f}% → {coverage:.1f}%",
                metrics={"coverage": coverage, "baseline_coverage": baseline_coverage},
                recommended_actions=["テストの追加", "カバレッジ計測の見直し"],
                confidence=0.9,
            )
            anomalies.append(anomaly)

        # 3. CI成功率低下
        ci_success = current_metrics.get("ci_success_rate_24h", 100.0)

        if ci_success < 80.0:
            anomaly = AnomalySignal(
                timestamp=datetime.now(),
                signal_type="trend_anomaly",
                severity="critical" if ci_success < 50.0 else "high",
                description=f"CI成功率が低下: {ci_success:.1f}%",
                metrics={"ci_success_rate": ci_success},
                recommended_actions=[
                    "失敗しているテストの確認",
                    "環境設定の見直し",
                    "RCA-Kaizen Loop起動",
                ],
                confidence=1.0,
            )
            anomalies.append(anomaly)

        # 4. 失敗頻度の傾向分析
        failure_trend = self._analyze_failure_trend()
        if failure_trend["is_increasing"]:
            anomaly = AnomalySignal(
                timestamp=datetime.now(),
                signal_type="trend_anomaly",
                severity="high",
                description=f"失敗頻度が増加傾向: {failure_trend['trend_description']}",
                metrics=failure_trend["metrics"],
                predicted_failure=failure_trend.get("predicted_category"),
                recommended_actions=["根本原因の調査", "プロアクティブな対策実施"],
                confidence=failure_trend.get("confidence", 0.7),
            )
            anomalies.append(anomaly)

        return anomalies

    def _analyze_failure_trend(self) -> dict[str, Any]:
        """失敗の傾向を分析"""

        # 過去7日間のデータ
        periods = [1, 6, 24, 24 * 7]  # 1h, 6h, 24h, 7d
        counts = []

        for hours in periods:
            events = self.detector.get_recent_events(hours=hours)
            counts.append(len(events))

        # 増加傾向の判定（単純な線形チェック）
        is_increasing = all(counts[i] <= counts[i + 1] for i in range(len(counts) - 1))

        # トレンド説明
        if is_increasing and counts[-1] > counts[0] * 2:
            trend = f"{counts[0]}件(1h) → {counts[-1]}件(7d) と大幅増加"
        elif is_increasing:
            trend = "緩やかな増加傾向"
        else:
            trend = "安定または減少"

        # 最頻カテゴリを予測
        recent = self.detector.get_recent_events(hours=24)
        category_counts = {}
        for event in recent:
            cat = event.category.value
            category_counts[cat] = category_counts.get(cat, 0) + 1

        predicted_category = None
        if category_counts:
            most_common_cat = max(category_counts, key=category_counts.get)
            predicted_category = FailureCategory(most_common_cat)

        return {
            "is_increasing": is_increasing,
            "trend_description": trend,
            "metrics": {f"count_{p}h": c for p, c in zip(periods, counts, strict=False)},
            "predicted_category": predicted_category,
            "confidence": 0.7 if is_increasing else 0.3,
        }

    async def _trigger_alert(self, anomaly: AnomalySignal) -> None:
        """アラートをトリガー"""

        # ログ出力
        logger.warning(
            f"🚨 Anomaly detected: {anomaly.signal_type} - {anomaly.description} "
            f"(severity: {anomaly.severity}, confidence: {anomaly.confidence:.2f})"
        )

        # アラートファイルに記録
        alert_log = self.project_root / ".rca_kaizen" / "alerts.jsonl"
        async with aiofiles.open(alert_log, "a") as f:
            alert_data = {
                "timestamp": anomaly.timestamp.isoformat(),
                "type": anomaly.signal_type,
                "severity": anomaly.severity,
                "description": anomaly.description,
                "metrics": anomaly.metrics,
                "predicted_failure": anomaly.predicted_failure.value
                if anomaly.predicted_failure
                else None,
                "confidence": anomaly.confidence,
                "recommended_actions": anomaly.recommended_actions or [],
            }
            await f.write(json.dumps(alert_data) + "\n")

        # 登録されたハンドラを呼び出し
        for handler in self.alert_handlers:
            try:
                handler(anomaly)
            except Exception as e:
                logger.error(f"Alert handler error: {e}")

        # 重大度が高い場合は即座にRCA-Kaizen Loop起動を推奨
        if anomaly.severity in ["critical", "high"]:
            logger.error(
                f"⚠️  重大な異常を検出しました。RCA-Kaizen Loopの起動を推奨します。\n"
                f'   bin/new-postmortem "{anomaly.description}" --priority P0'
            )

    def _save_metrics(self, metrics: dict[str, float]) -> None:
        """メトリクスを保存"""

        # 履歴に追加
        self.metrics_history.append({"timestamp": datetime.now().isoformat(), "metrics": metrics})

        # 最新1000件のみ保持
        if len(self.metrics_history) > 1000:
            self.metrics_history = self.metrics_history[-1000:]

        # ファイルに保存
        with open(self.metrics_log, "a") as f:
            f.write(json.dumps({"timestamp": datetime.now().isoformat(), **metrics}) + "\n")

        # ベースライン更新（移動平均）
        for key, value in metrics.items():
            if key in self.baseline_metrics:
                # 指数移動平均（EMA）
                alpha = 0.1
                self.baseline_metrics[key] = (
                    alpha * value + (1 - alpha) * self.baseline_metrics[key]
                )
            else:
                self.baseline_metrics[key] = value

    def get_health_status(self) -> dict[str, Any]:
        """システムヘルス状態を取得"""

        if not self.metrics_history:
            return {"status": "unknown", "message": "メトリクスデータなし"}

        latest = self.metrics_history[-1]
        metrics = latest["metrics"]

        # ヘルススコア計算
        health_score = 100.0

        # 失敗数によるペナルティ
        p0_count = metrics.get("p0_count_1h", 0)
        p1_count = metrics.get("p1_count_1h", 0)
        health_score -= p0_count * 20  # P0は-20点
        health_score -= p1_count * 10  # P1は-10点

        # カバレッジボーナス/ペナルティ
        coverage = metrics.get("test_coverage", 0.0)
        if coverage >= 80:
            health_score += 10
        elif coverage < 50:
            health_score -= 10

        # CI成功率
        ci_success = metrics.get("ci_success_rate_24h", 100.0)
        if ci_success < 80:
            health_score -= (100 - ci_success) * 0.5

        # 正規化
        health_score = max(0.0, min(100.0, health_score))

        # ステータス判定
        if health_score >= 80:
            status = "healthy"
        elif health_score >= 60:
            status = "warning"
        elif health_score >= 40:
            status = "degraded"
        else:
            status = "critical"

        return {
            "status": status,
            "score": health_score,
            "metrics": metrics,
            "timestamp": latest["timestamp"],
        }


def create_proactive_monitor(
    project_root: Path | None = None,
    detector: FailureDetector | None = None,
    ml_analyzer: MLAnalyzer | None = None,
) -> ProactiveMonitor:
    """ProactiveMonitorのファクトリ関数"""

    if project_root is None:
        project_root = Path.cwd()

    if detector is None:
        from .failure_detector import create_detector

        detector = create_detector(project_root)

    if ml_analyzer is None:
        from .ml_analyzer import create_ml_analyzer

        ml_analyzer = create_ml_analyzer(project_root)

    return ProactiveMonitor(project_root, detector, ml_analyzer)
