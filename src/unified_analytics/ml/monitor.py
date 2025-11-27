#!/usr/bin/env python3
"""
ML Model Monitoring System

ML予測モデルの監視とパフォーマンストラッキング

Features:
- 予測精度のリアルタイムトラッキング
- データドリフト検出
- モデル劣化アラート
- パフォーマンスメトリクス収集
- エラー率監視
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """アラートレベル"""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class PredictionLog:
    """予測ログ"""

    predictor_name: str
    timestamp: datetime
    prediction_id: str
    predicted_value: float
    actual_value: float | None = None
    error: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """辞書に変換"""
        return {
            "predictor_name": self.predictor_name,
            "timestamp": self.timestamp.isoformat(),
            "prediction_id": self.prediction_id,
            "predicted_value": self.predicted_value,
            "actual_value": self.actual_value,
            "error": self.error,
            "metadata": self.metadata,
        }


@dataclass
class MonitoringAlert:
    """監視アラート"""

    level: AlertLevel
    predictor_name: str
    timestamp: datetime
    message: str
    metric_name: str
    metric_value: float
    threshold: float
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """辞書に変換"""
        return {
            "level": self.level.value,
            "predictor_name": self.predictor_name,
            "timestamp": self.timestamp.isoformat(),
            "message": self.message,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "threshold": self.threshold,
            "details": self.details,
        }


class MLMonitor:
    """MLモデル監視システム"""

    def __init__(
        self,
        project_root: str = ".",
        log_file: Path | None = None,
        alert_file: Path | None = None,
        max_logs: int = 10000,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            log_file: 予測ログファイルパス
            alert_file: アラートファイルパス
            max_logs: 最大ログ保存件数
        """
        self.project_root = Path(project_root)
        self.log_file = log_file or self.project_root / ".ml_monitor" / "predictions.jsonl"
        self.alert_file = alert_file or self.project_root / ".ml_monitor" / "alerts.jsonl"
        self.max_logs = max_logs

        # ディレクトリ作成
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        # メモリ内ログ（最近のログを保持）
        self._recent_logs: list[PredictionLog] = []
        self._recent_alerts: list[MonitoringAlert] = []

        # メトリクスしきい値
        self.thresholds = {
            "mae_degradation": 0.3,  # MAEが30%悪化
            "prediction_error_rate": 0.2,  # 20%以上のエラー率
            "data_drift_score": 0.15,  # ドリフトスコア15%以上
            "response_time_ms": 5000,  # 5秒以上
        }

    def log_prediction(
        self,
        predictor_name: str,
        prediction_id: str,
        predicted_value: float,
        actual_value: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> PredictionLog:
        """予測をログに記録"""
        log_entry = PredictionLog(
            predictor_name=predictor_name,
            timestamp=datetime.now(),
            prediction_id=prediction_id,
            predicted_value=predicted_value,
            actual_value=actual_value,
            error=abs(predicted_value - actual_value) if actual_value is not None else None,
            metadata=metadata or {},
        )

        # メモリ内ログに追加
        self._recent_logs.append(log_entry)
        if len(self._recent_logs) > self.max_logs:
            self._recent_logs = self._recent_logs[-self.max_logs :]

        # ファイルに追記
        self._append_to_file(self.log_file, log_entry.to_dict())

        return log_entry

    def update_actual_value(self, prediction_id: str, actual_value: float) -> PredictionLog | None:
        """実測値を更新"""
        for log in reversed(self._recent_logs):
            if log.prediction_id == prediction_id:
                log.actual_value = actual_value
                log.error = abs(log.predicted_value - actual_value)

                # ファイル更新（簡易的には再書き込み）
                # 本番環境ではDBを使用する方が効率的
                logger.info(f"Updated actual value for {prediction_id}: {actual_value}")
                return log

        logger.warning(f"Prediction ID not found: {prediction_id}")
        return None

    def calculate_metrics(
        self, predictor_name: str, time_window_hours: int = 24
    ) -> dict[str, float]:
        """メトリクス計算"""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)

        # 該当予測器の最近のログをフィルタ
        relevant_logs = [
            log
            for log in self._recent_logs
            if log.predictor_name == predictor_name
            and log.timestamp >= cutoff_time
            and log.actual_value is not None
        ]

        if not relevant_logs:
            return {"mae": 0.0, "rmse": 0.0, "mape": 0.0, "prediction_count": 0, "error_rate": 0.0}

        errors = [log.error for log in relevant_logs if log.error is not None]
        actual_values = [log.actual_value for log in relevant_logs]
        [log.predicted_value for log in relevant_logs]

        # メトリクス計算
        mae = np.mean(errors) if errors else 0.0
        rmse = np.sqrt(np.mean([e**2 for e in errors])) if errors else 0.0

        # MAPE計算（0除算対策）
        mape_values = []
        for actual, error in zip(actual_values, errors, strict=False):
            if actual != 0:
                mape_values.append(abs(error / actual) * 100)
        mape = np.mean(mape_values) if mape_values else 0.0

        # エラー率（予測が実測から50%以上乖離）
        high_error_count = sum(
            1 for log in relevant_logs if log.error and abs(log.error / log.actual_value) > 0.5
        )
        error_rate = high_error_count / len(relevant_logs) if relevant_logs else 0.0

        return {
            "mae": mae,
            "rmse": rmse,
            "mape": mape,
            "prediction_count": len(relevant_logs),
            "error_rate": error_rate,
        }

    def detect_data_drift(
        self,
        predictor_name: str,
        baseline_window_hours: int = 168,  # 1週間
        current_window_hours: int = 24,  # 1日
    ) -> dict[str, Any]:
        """データドリフト検出"""
        baseline_cutoff = datetime.now() - timedelta(hours=baseline_window_hours)
        current_cutoff = datetime.now() - timedelta(hours=current_window_hours)

        # ベースライン期間のログ
        baseline_logs = [
            log
            for log in self._recent_logs
            if log.predictor_name == predictor_name
            and log.timestamp < current_cutoff
            and log.timestamp >= baseline_cutoff
        ]

        # 現在期間のログ
        current_logs = [
            log
            for log in self._recent_logs
            if log.predictor_name == predictor_name and log.timestamp >= current_cutoff
        ]

        if not baseline_logs or not current_logs:
            return {
                "drift_detected": False,
                "drift_score": 0.0,
                "message": "Insufficient data for drift detection",
            }

        # 統計比較
        baseline_values = [log.predicted_value for log in baseline_logs]
        current_values = [log.predicted_value for log in current_logs]

        baseline_mean = np.mean(baseline_values)
        current_mean = np.mean(current_values)

        baseline_std = np.std(baseline_values)
        current_std = np.std(current_values)

        # ドリフトスコア（平均と標準偏差の相対的変化）
        mean_drift = abs(current_mean - baseline_mean) / (baseline_mean + 1e-6)
        std_drift = abs(current_std - baseline_std) / (baseline_std + 1e-6)
        drift_score = (mean_drift + std_drift) / 2

        drift_detected = drift_score > self.thresholds["data_drift_score"]

        return {
            "drift_detected": drift_detected,
            "drift_score": drift_score,
            "baseline_mean": baseline_mean,
            "current_mean": current_mean,
            "baseline_std": baseline_std,
            "current_std": current_std,
            "mean_drift": mean_drift,
            "std_drift": std_drift,
            "message": "Significant data drift detected"
            if drift_detected
            else "No significant drift",
        }

    def check_model_degradation(
        self, predictor_name: str, baseline_mae: float, current_window_hours: int = 24
    ) -> dict[str, Any]:
        """モデル劣化チェック"""
        current_metrics = self.calculate_metrics(
            predictor_name, time_window_hours=current_window_hours
        )
        current_mae = current_metrics["mae"]

        if baseline_mae == 0:
            return {"degraded": False, "degradation_ratio": 0.0, "message": "Baseline MAE is zero"}

        degradation_ratio = (current_mae - baseline_mae) / baseline_mae
        degraded = degradation_ratio > self.thresholds["mae_degradation"]

        return {
            "degraded": degraded,
            "baseline_mae": baseline_mae,
            "current_mae": current_mae,
            "degradation_ratio": degradation_ratio,
            "message": f"Model degraded by {degradation_ratio:.1%}"
            if degraded
            else "Model performance stable",
        }

    def create_alert(
        self,
        level: AlertLevel,
        predictor_name: str,
        message: str,
        metric_name: str,
        metric_value: float,
        threshold: float,
        details: dict[str, Any] | None = None,
    ) -> MonitoringAlert:
        """アラート作成"""
        alert = MonitoringAlert(
            level=level,
            predictor_name=predictor_name,
            timestamp=datetime.now(),
            message=message,
            metric_name=metric_name,
            metric_value=metric_value,
            threshold=threshold,
            details=details or {},
        )

        # メモリ内アラートに追加
        self._recent_alerts.append(alert)
        if len(self._recent_alerts) > 100:
            self._recent_alerts = self._recent_alerts[-100:]

        # ファイルに追記
        self._append_to_file(self.alert_file, alert.to_dict())

        logger.log(
            logging.WARNING
            if level in [AlertLevel.WARNING, AlertLevel.ERROR]
            else logging.CRITICAL,
            f"Alert: {message}",
        )

        return alert

    def run_health_check(
        self, predictor_name: str, baseline_mae: float | None = None
    ) -> dict[str, Any]:
        """ヘルスチェック実行"""
        health_status = {
            "predictor_name": predictor_name,
            "timestamp": datetime.now().isoformat(),
            "checks": {},
        }

        # メトリクス計算
        metrics = self.calculate_metrics(predictor_name)
        health_status["metrics"] = metrics

        # エラー率チェック
        if metrics["error_rate"] > self.thresholds["prediction_error_rate"]:
            self.create_alert(
                level=AlertLevel.WARNING,
                predictor_name=predictor_name,
                message=f"High error rate detected: {metrics['error_rate']:.1%}",
                metric_name="error_rate",
                metric_value=metrics["error_rate"],
                threshold=self.thresholds["prediction_error_rate"],
            )
            health_status["checks"]["error_rate"] = "FAIL"
        else:
            health_status["checks"]["error_rate"] = "PASS"

        # データドリフトチェック
        drift_result = self.detect_data_drift(predictor_name)
        health_status["drift"] = drift_result

        if drift_result["drift_detected"]:
            self.create_alert(
                level=AlertLevel.WARNING,
                predictor_name=predictor_name,
                message=f"Data drift detected (score: {drift_result['drift_score']:.3f})",
                metric_name="drift_score",
                metric_value=drift_result["drift_score"],
                threshold=self.thresholds["data_drift_score"],
                details=drift_result,
            )
            health_status["checks"]["data_drift"] = "FAIL"
        else:
            health_status["checks"]["data_drift"] = "PASS"

        # モデル劣化チェック
        if baseline_mae is not None:
            degradation_result = self.check_model_degradation(predictor_name, baseline_mae)
            health_status["degradation"] = degradation_result

            if degradation_result["degraded"]:
                self.create_alert(
                    level=AlertLevel.ERROR,
                    predictor_name=predictor_name,
                    message=f"Model degradation detected: {degradation_result['degradation_ratio']:.1%}",
                    metric_name="mae_degradation",
                    metric_value=degradation_result["degradation_ratio"],
                    threshold=self.thresholds["mae_degradation"],
                    details=degradation_result,
                )
                health_status["checks"]["model_degradation"] = "FAIL"
            else:
                health_status["checks"]["model_degradation"] = "PASS"

        # 総合判定
        failed_checks = [k for k, v in health_status["checks"].items() if v == "FAIL"]
        health_status["overall_status"] = "HEALTHY" if not failed_checks else "UNHEALTHY"
        health_status["failed_checks"] = failed_checks

        return health_status

    def get_recent_alerts(
        self, level: AlertLevel | None = None, limit: int = 10
    ) -> list[dict[str, Any]]:
        """最近のアラート取得"""
        alerts = self._recent_alerts

        if level:
            alerts = [a for a in alerts if a.level == level]

        return [a.to_dict() for a in alerts[-limit:]]

    def get_summary(self, predictor_name: str) -> dict[str, Any]:
        """サマリー取得"""
        metrics_24h = self.calculate_metrics(predictor_name, time_window_hours=24)
        metrics_7d = self.calculate_metrics(predictor_name, time_window_hours=168)

        recent_alerts = self.get_recent_alerts(limit=5)

        return {
            "predictor_name": predictor_name,
            "metrics_24h": metrics_24h,
            "metrics_7d": metrics_7d,
            "recent_alerts": recent_alerts,
            "alert_count_24h": len(
                [
                    a
                    for a in self._recent_alerts
                    if a.predictor_name == predictor_name
                    and a.timestamp >= datetime.now() - timedelta(hours=24)
                ]
            ),
        }

    def _append_to_file(self, file_path: Path, data: dict[str, Any]) -> None:
        """ファイルに追記"""
        try:
            with open(file_path, "a") as f:
                json.dump(data, f, default=str)
                f.write("\n")
        except Exception as e:
            logger.error(f"Failed to write to {file_path}: {e}")


# 使用例
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="ML Model Monitoring System")
    parser.add_argument("--project-root", type=str, default=".", help="Project root directory")
    parser.add_argument("--predictor", type=str, required=True, help="Predictor name")
    parser.add_argument("--health-check", action="store_true", help="Run health check")
    parser.add_argument("--summary", action="store_true", help="Show summary")
    parser.add_argument("--baseline-mae", type=float, help="Baseline MAE for degradation check")

    args = parser.parse_args()

    monitor = MLMonitor(project_root=args.project_root)

    if args.health_check:
        result = monitor.run_health_check(args.predictor, baseline_mae=args.baseline_mae)
        print(json.dumps(result, indent=2))
    elif args.summary:
        summary = monitor.get_summary(args.predictor)
        print(json.dumps(summary, indent=2))
    else:
        print("Use --health-check or --summary")
