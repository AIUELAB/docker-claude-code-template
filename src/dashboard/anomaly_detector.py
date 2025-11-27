#!/usr/bin/env python3
"""
異常検知モジュール - Anomaly Detection Module
Isolation Forestを使用したシステムメトリクスの異常検知
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """
    異常検知システム

    機能:
    - Isolation Forestによる異常検知
    - 線形回帰による短期予測
    - ベースライン学習
    """

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.model_file = cache_dir / "anomaly_model.json"

        # Isolation Forest パラメータ
        self.contamination = 0.1  # 異常データの割合（10%）
        self.model: Optional[IsolationForest] = None

        # ベースライン統計
        self.baseline: Dict[str, Dict[str, float]] = {
            "cpu": {"mean": 0, "std": 0, "max": 0},
            "memory": {"mean": 0, "std": 0, "max": 0},
            "disk": {"mean": 0, "std": 0, "max": 0}
        }

        # 予測モデル
        self.predictor: Optional[LinearRegression] = None

        # 学習済みフラグ
        self.is_trained = False

        # 最小学習データ数
        self.min_training_samples = 30

    def train(self, history: List[Dict]) -> bool:
        """
        履歴データから異常検知モデルを学習

        Args:
            history: メトリクス履歴データ

        Returns:
            学習成功フラグ
        """
        try:
            if len(history) < self.min_training_samples:
                logger.warning(f"Not enough data for training: {len(history)} < {self.min_training_samples}")
                return False

            # 特徴量抽出
            X = np.array([
                [entry["cpu"], entry["memory"], entry["disk"]]
                for entry in history
            ])

            # Isolation Forest学習
            self.model = IsolationForest(
                contamination=self.contamination,
                random_state=42,
                n_estimators=100
            )
            self.model.fit(X)

            # ベースライン統計計算
            self.baseline["cpu"]["mean"] = float(np.mean(X[:, 0]))
            self.baseline["cpu"]["std"] = float(np.std(X[:, 0]))
            self.baseline["cpu"]["max"] = float(np.max(X[:, 0]))

            self.baseline["memory"]["mean"] = float(np.mean(X[:, 1]))
            self.baseline["memory"]["std"] = float(np.std(X[:, 1]))
            self.baseline["memory"]["max"] = float(np.max(X[:, 1]))

            self.baseline["disk"]["mean"] = float(np.mean(X[:, 2]))
            self.baseline["disk"]["std"] = float(np.std(X[:, 2]))
            self.baseline["disk"]["max"] = float(np.max(X[:, 2]))

            # 予測モデル学習（線形回帰）
            # 時系列インデックスを特徴量として使用
            X_time = np.arange(len(history)).reshape(-1, 1)
            self.predictor = LinearRegression()

            # CPU予測モデル
            self.predictor.fit(X_time, X[:, 0])

            self.is_trained = True
            self._save_model()

            logger.info(f"✅ Anomaly detection model trained with {len(history)} samples")
            return True

        except Exception as e:
            logger.error(f"Failed to train anomaly detection model: {e}")
            return False

    def detect_anomaly(self, metrics: Dict[str, float]) -> Dict:
        """
        メトリクスの異常検知

        Args:
            metrics: {"cpu": float, "memory": float, "disk": float}

        Returns:
            異常検知結果
        """
        if not self.is_trained or self.model is None:
            return {
                "is_anomaly": False,
                "score": 0.0,
                "severity": "unknown",
                "message": "Model not trained yet"
            }

        try:
            # 特徴量準備
            X = np.array([[metrics["cpu"], metrics["memory"], metrics["disk"]]])

            # 異常スコア計算（-1: 異常, 1: 正常）
            prediction = self.model.predict(X)[0]
            score = self.model.score_samples(X)[0]

            # 異常判定
            is_anomaly = prediction == -1

            # 深刻度計算
            severity = self._calculate_severity(metrics, score)

            # メッセージ生成
            message = self._generate_message(metrics, is_anomaly, severity)

            return {
                "is_anomaly": bool(is_anomaly),
                "score": float(score),
                "severity": severity,
                "message": message,
                "details": {
                    "cpu_deviation": abs(metrics["cpu"] - self.baseline["cpu"]["mean"]),
                    "memory_deviation": abs(metrics["memory"] - self.baseline["memory"]["mean"]),
                    "disk_deviation": abs(metrics["disk"] - self.baseline["disk"]["mean"])
                }
            }

        except Exception as e:
            logger.error(f"Failed to detect anomaly: {e}")
            return {
                "is_anomaly": False,
                "score": 0.0,
                "severity": "error",
                "message": f"Detection error: {str(e)}"
            }

    def predict_future(self, history: List[Dict], minutes: int = 30) -> Dict:
        """
        将来のリソース使用率を予測

        Args:
            history: メトリクス履歴データ
            minutes: 予測する未来の時間（分）

        Returns:
            予測結果
        """
        if not self.is_trained or len(history) < self.min_training_samples:
            return {
                "success": False,
                "message": "Not enough data for prediction"
            }

        try:
            # 最新データから予測
            X = np.array([
                [entry["cpu"], entry["memory"], entry["disk"]]
                for entry in history[-100:]  # 最新100件を使用
            ])

            # 時系列インデックス
            X_time = np.arange(len(X)).reshape(-1, 1)

            # 各メトリクスの予測
            predictions = {}

            # CPU予測
            cpu_model = LinearRegression()
            cpu_model.fit(X_time, X[:, 0])
            future_index = len(X) + (minutes // 3)  # 3秒間隔なので
            cpu_pred = cpu_model.predict([[future_index]])[0]
            predictions["cpu"] = float(np.clip(cpu_pred, 0, 100))

            # Memory予測
            mem_model = LinearRegression()
            mem_model.fit(X_time, X[:, 1])
            mem_pred = mem_model.predict([[future_index]])[0]
            predictions["memory"] = float(np.clip(mem_pred, 0, 100))

            # Disk予測
            disk_model = LinearRegression()
            disk_model.fit(X_time, X[:, 2])
            disk_pred = disk_model.predict([[future_index]])[0]
            predictions["disk"] = float(np.clip(disk_pred, 0, 100))

            # アラート判定
            alerts = []
            if predictions["cpu"] > 90:
                alerts.append(f"⚠️ CPU: {minutes}分後に{predictions['cpu']:.1f}%に達する予測")
            if predictions["memory"] > 90:
                alerts.append(f"⚠️ Memory: {minutes}分後に{predictions['memory']:.1f}%に達する予測")
            if predictions["disk"] > 95:
                alerts.append(f"⚠️ Disk: {minutes}分後に{predictions['disk']:.1f}%に達する予測")

            return {
                "success": True,
                "predictions": predictions,
                "alerts": alerts,
                "minutes": minutes,
                "has_alerts": len(alerts) > 0
            }

        except Exception as e:
            logger.error(f"Failed to predict future metrics: {e}")
            return {
                "success": False,
                "message": f"Prediction error: {str(e)}"
            }

    def _calculate_severity(self, metrics: Dict[str, float], score: float) -> str:
        """深刻度を計算"""
        # 閾値超過チェック
        critical_count = sum([
            metrics["cpu"] > 95,
            metrics["memory"] > 95,
            metrics["disk"] > 98
        ])

        warning_count = sum([
            metrics["cpu"] > 85,
            metrics["memory"] > 85,
            metrics["disk"] > 90
        ])

        # スコアベースの判定
        if score < -0.5 or critical_count >= 2:
            return "critical"
        elif score < -0.3 or critical_count >= 1 or warning_count >= 2:
            return "warning"
        elif score < -0.1 or warning_count >= 1:
            return "info"
        else:
            return "normal"

    def _generate_message(self, metrics: Dict[str, float], is_anomaly: bool, severity: str) -> str:
        """異常検知メッセージを生成"""
        if not is_anomaly:
            return "正常範囲内"

        issues = []
        if metrics["cpu"] > 85:
            issues.append(f"CPU {metrics['cpu']:.1f}%")
        if metrics["memory"] > 85:
            issues.append(f"メモリ {metrics['memory']:.1f}%")
        if metrics["disk"] > 90:
            issues.append(f"ディスク {metrics['disk']:.1f}%")

        if issues:
            return f"異常検知: {', '.join(issues)}"
        else:
            return "パターン異常を検出"

    def _save_model(self):
        """モデルをファイルに保存"""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

            model_data = {
                "baseline": self.baseline,
                "is_trained": self.is_trained,
                "contamination": self.contamination,
                "trained_at": datetime.now().isoformat()
            }

            with open(self.model_file, 'w') as f:
                json.dump(model_data, f, indent=2)

            logger.debug(f"Model saved to {self.model_file}")

        except Exception as e:
            logger.error(f"Failed to save model: {e}")

    def load_model(self):
        """モデルをファイルから読み込み"""
        try:
            if not self.model_file.exists():
                logger.info("No saved model found")
                return False

            with open(self.model_file, 'r') as f:
                model_data = json.load(f)

            self.baseline = model_data.get("baseline", self.baseline)
            self.is_trained = model_data.get("is_trained", False)
            self.contamination = model_data.get("contamination", 0.1)

            logger.info(f"✅ Model loaded from {self.model_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False

    def get_status(self) -> Dict:
        """異常検知システムのステータスを取得"""
        return {
            "is_trained": self.is_trained,
            "baseline": self.baseline,
            "min_samples": self.min_training_samples,
            "contamination": self.contamination,
            "model_file": str(self.model_file)
        }
