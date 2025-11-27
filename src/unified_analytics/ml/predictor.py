#!/usr/bin/env python3
"""
Base Predictor Module

機械学習予測モデルのベースクラスとユーティリティ
"""

import pickle
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class PredictionResult:
    """予測結果データクラス"""

    predictions: list[float]  # 予測値リスト
    timestamps: list[datetime]  # タイムスタンプリスト
    confidence_lower: list[float] | None = None  # 信頼区間下限
    confidence_upper: list[float] | None = None  # 信頼区間上限
    model_name: str = "unknown"  # モデル名
    metrics: dict[str, float] | None = None  # 評価メトリクス
    metadata: dict[str, Any] | None = None  # その他メタデータ

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "predictions": self.predictions,
            "timestamps": [ts.isoformat() for ts in self.timestamps],
            "confidence_lower": self.confidence_lower,
            "confidence_upper": self.confidence_upper,
            "model_name": self.model_name,
            "metrics": self.metrics,
            "metadata": self.metadata,
        }

    def to_dataframe(self) -> pd.DataFrame:
        """DataFrameに変換"""
        data = {
            "timestamp": self.timestamps,
            "prediction": self.predictions,
        }

        if self.confidence_lower is not None:
            data["confidence_lower"] = self.confidence_lower

        if self.confidence_upper is not None:
            data["confidence_upper"] = self.confidence_upper

        return pd.DataFrame(data)


class BasePredictor(ABC):
    """
    予測モデルベースクラス

    全ての予測モデルはこのクラスを継承する
    """

    def __init__(self, model_name: str = "base_predictor") -> None:
        """
        初期化

        Args:
            model_name: モデル名
        """
        self.model_name = model_name
        self.model = None
        self.is_trained = False
        self.training_date = None
        self.feature_names = None

    @abstractmethod
    def prepare_data(self, data: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
        """
        データ前処理（サブクラスで実装）

        Args:
            data: 入力データ

        Returns:
            Tuple[X, y]: 特徴量とターゲット
        """
        pass

    @abstractmethod
    def train(self, data: pd.DataFrame) -> dict[str, float]:
        """
        モデル学習（サブクラスで実装）

        Args:
            data: 学習データ

        Returns:
            Dict[str, float]: 評価メトリクス
        """
        pass

    @abstractmethod
    def predict(self, steps: int = 7, start_date: datetime | None = None) -> PredictionResult:
        """
        予測実行（サブクラスで実装）

        Args:
            steps: 予測ステップ数
            start_date: 予測開始日

        Returns:
            PredictionResult: 予測結果
        """
        pass

    def save_model(self, filepath: Path) -> None:
        """
        モデル保存

        Args:
            filepath: 保存先パス
        """
        if not self.is_trained:
            raise ValueError("Model is not trained yet")

        filepath.parent.mkdir(parents=True, exist_ok=True)

        model_data = {
            "model": self.model,
            "model_name": self.model_name,
            "training_date": self.training_date,
            "feature_names": self.feature_names,
        }

        with open(filepath, "wb") as f:
            pickle.dump(model_data, f)

    def load_model(self, filepath: Path) -> None:
        """
        モデル読み込み

        Args:
            filepath: モデルファイルパス
        """
        if not filepath.exists():
            raise FileNotFoundError(f"Model file not found: {filepath}")

        with open(filepath, "rb") as f:
            # SECURITY WARNING: pickle.load can execute arbitrary code.
            # Only load pickle files from trusted sources that were created by this application.
            # This predictor model file is locally generated and controlled by this training system.
            model_data = pickle.load(f)  # noqa: S301

        self.model = model_data["model"]
        self.model_name = model_data["model_name"]
        self.training_date = model_data["training_date"]
        self.feature_names = model_data.get("feature_names")
        self.is_trained = True

    def calculate_metrics(self, y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
        """
        評価メトリクス計算

        Args:
            y_true: 真値
            y_pred: 予測値

        Returns:
            Dict[str, float]: メトリクス
        """
        from sklearn.metrics import (
            mean_absolute_error,
            mean_absolute_percentage_error,
            mean_squared_error,
            r2_score,
        )

        metrics = {
            "mae": mean_absolute_error(y_true, y_pred),
            "rmse": np.sqrt(mean_squared_error(y_true, y_pred)),
            "mape": mean_absolute_percentage_error(y_true, y_pred) * 100,
            "r2": r2_score(y_true, y_pred),
        }

        return metrics

    @staticmethod
    def resample_timeseries(
        df: pd.DataFrame,
        timestamp_col: str,
        value_col: str,
        freq: str = "D",
        agg_func: str = "sum",
    ) -> pd.DataFrame:
        """
        時系列データのリサンプリング

        Args:
            df: 入力DataFrame
            timestamp_col: タイムスタンプカラム名
            value_col: 値カラム名
            freq: リサンプリング周期（'D'=日次, 'W'=週次, 'M'=月次）
            agg_func: 集約関数（'sum', 'mean', 'count'等）

        Returns:
            pd.DataFrame: リサンプリング済みデータ
        """
        df_copy = df.copy()
        df_copy[timestamp_col] = pd.to_datetime(df_copy[timestamp_col])
        df_copy = df_copy.set_index(timestamp_col)

        # リサンプリング
        resampled = df_copy[value_col].resample(freq).agg(agg_func)

        # 欠損値補完（前方補完）
        resampled = resampled.fillna(method="ffill")

        return resampled.reset_index()

    @staticmethod
    def generate_future_dates(start_date: datetime, steps: int, freq: str = "D") -> list[datetime]:
        """
        未来の日付リスト生成

        Args:
            start_date: 開始日
            steps: ステップ数
            freq: 周期（'D', 'W', 'M'）

        Returns:
            List[datetime]: 日付リスト
        """
        freq_map = {"D": timedelta(days=1), "W": timedelta(weeks=1), "M": timedelta(days=30)}

        delta = freq_map.get(freq, timedelta(days=1))
        dates = [start_date + delta * i for i in range(steps)]

        return dates

    @staticmethod
    def calculate_confidence_interval(
        predictions: np.ndarray, std: float, confidence: float = 0.95
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        信頼区間計算

        Args:
            predictions: 予測値
            std: 標準偏差
            confidence: 信頼水準（デフォルト95%）

        Returns:
            Tuple[lower, upper]: 下限・上限
        """
        from scipy import stats

        z_score = stats.norm.ppf((1 + confidence) / 2)
        margin = z_score * std

        lower = predictions - margin
        upper = predictions + margin

        return lower, upper
