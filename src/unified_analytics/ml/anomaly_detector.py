#!/usr/bin/env python3
"""
Anomaly Detector

統計的異常検知システム
"""

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .predictor import BasePredictor, PredictionResult


class AnomalyDetector(BasePredictor):
    """
    異常検知システム

    統計的手法で異常値を検出

    手法:
        - IQR（四分位範囲）
        - Z-score（標準化スコア）
        - Isolation Forest（機械学習ベース）
    """

    def __init__(self, project_root: str = ".", method: str = "iqr", **kwargs) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            method: 異常検知手法（'iqr', 'zscore', 'isolation_forest'）
            **kwargs: その他のパラメータ
        """
        super().__init__(model_name="anomaly_detector")
        self.project_root = Path(project_root)
        self.method = method
        self.threshold = kwargs.get("threshold", 3.0)  # Z-score閾値

    def prepare_data(self, data: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
        """
        データ前処理

        Args:
            data: 入力データ

        Returns:
            Tuple[X, y]: 特徴量（異常検知ではyはNone）
        """
        # 数値カラムのみ抽出
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        X = data[numeric_cols].values

        return X, None

    def train(self, data: pd.DataFrame | None = None) -> dict[str, float]:
        """
        モデル学習（異常検知では統計量の計算）

        Args:
            data: 学習データ

        Returns:
            Dict[str, float]: 統計情報
        """
        if data is None:
            raise ValueError("Data is required for anomaly detection training")

        self.training_data = data
        X, _ = self.prepare_data(data)

        if self.method == "iqr":
            # IQR法：四分位範囲計算
            q1 = np.percentile(X, 25, axis=0)
            q3 = np.percentile(X, 75, axis=0)
            iqr = q3 - q1
            self.model = {
                "method": "iqr",
                "q1": q1,
                "q3": q3,
                "iqr": iqr,
                "lower_bound": q1 - 1.5 * iqr,
                "upper_bound": q3 + 1.5 * iqr,
            }

        elif self.method == "zscore":
            # Z-score法：平均と標準偏差計算
            mean = np.mean(X, axis=0)
            std = np.std(X, axis=0)
            self.model = {
                "method": "zscore",
                "mean": mean,
                "std": std,
                "threshold": self.threshold,
            }

        elif self.method == "isolation_forest":
            # Isolation Forest
            from sklearn.ensemble import IsolationForest

            self.model = IsolationForest(contamination=0.1, random_state=42)
            self.model.fit(X)

        self.is_trained = True
        self.training_date = datetime.now()

        # 統計情報返却
        return {
            "method": self.method,
            "training_samples": len(data),
            "n_features": X.shape[1],
        }

    def predict(self, steps: int = 7, start_date: datetime | None = None) -> PredictionResult:
        """
        異常検知（将来予測ではなく、現在データの異常検出）

        Args:
            steps: 分析日数
            start_date: 分析開始日

        Returns:
            PredictionResult: 異常スコア
        """
        if not self.is_trained:
            raise ValueError("Model is not trained. Call train() first.")

        # 訓練データから異常スコア計算
        anomaly_scores = self.detect_anomalies(self.training_data)

        if start_date is None:
            start_date = datetime.now() - timedelta(days=len(anomaly_scores))

        timestamps = self.generate_future_dates(start_date, len(anomaly_scores), freq="D")

        return PredictionResult(
            predictions=anomaly_scores.tolist(),
            timestamps=timestamps[: len(anomaly_scores)],
            model_name=f"anomaly_{self.method}",
            metadata={
                "method": self.method,
                "anomaly_count": int(np.sum(anomaly_scores > 0.5)),
            },
        )

    def detect_anomalies(self, data: pd.DataFrame) -> np.ndarray:
        """
        異常検知実行

        Args:
            data: 検証データ

        Returns:
            np.ndarray: 異常スコア（0-1、1が異常）
        """
        if not self.is_trained:
            raise ValueError("Model is not trained. Call train() first.")

        X, _ = self.prepare_data(data)

        if self.method == "iqr":
            # IQR法
            lower = self.model["lower_bound"]
            upper = self.model["upper_bound"]

            # 範囲外なら異常
            outliers = (X < lower) | (X > upper)
            anomaly_scores = np.any(outliers, axis=1).astype(float)

        elif self.method == "zscore":
            # Z-score法
            mean = self.model["mean"]
            std = self.model["std"]
            threshold = self.model["threshold"]

            z_scores = np.abs((X - mean) / (std + 1e-10))
            outliers = z_scores > threshold
            anomaly_scores = np.any(outliers, axis=1).astype(float)

        elif self.method == "isolation_forest":
            # Isolation Forest（-1が異常、1が正常）
            predictions = self.model.predict(X)
            anomaly_scores = (predictions == -1).astype(float)

        else:
            anomaly_scores = np.zeros(len(X))

        return anomaly_scores

    def get_anomaly_alerts(self, data: pd.DataFrame, top_n: int = 5) -> list[dict[str, any]]:
        """
        異常アラート生成

        Args:
            data: データ
            top_n: トップN件の異常

        Returns:
            List[Dict]: 異常アラートリスト
        """
        anomaly_scores = self.detect_anomalies(data)

        # スコアでソート
        anomaly_indices = np.argsort(anomaly_scores)[::-1][:top_n]

        alerts = []
        for idx in anomaly_indices:
            if anomaly_scores[idx] > 0:
                alert = {
                    "index": int(idx),
                    "score": float(anomaly_scores[idx]),
                    "data": data.iloc[idx].to_dict(),
                    "severity": "high" if anomaly_scores[idx] > 0.8 else "medium",
                }
                alerts.append(alert)

        return alerts

    def analyze_time_series_anomalies(
        self, data: pd.DataFrame, value_col: str, timestamp_col: str = "timestamp"
    ) -> dict[str, any]:
        """
        時系列データの異常分析

        Args:
            data: 時系列データ
            value_col: 値カラム名
            timestamp_col: タイムスタンプカラム名

        Returns:
            Dict: 異常分析結果
        """
        # 時系列を数値データフレームに変換
        ts_data = data[[value_col]].copy()

        # 異常検知
        self.train(ts_data)
        anomaly_scores = self.detect_anomalies(ts_data)

        # 異常期間特定
        anomaly_dates = data[timestamp_col][anomaly_scores > 0.5].tolist()

        return {
            "method": self.method,
            "total_anomalies": int(np.sum(anomaly_scores > 0.5)),
            "anomaly_rate": float(np.mean(anomaly_scores)),
            "anomaly_dates": [
                d.isoformat() if isinstance(d, datetime) else str(d) for d in anomaly_dates
            ],
            "max_anomaly_score": float(np.max(anomaly_scores)),
        }
