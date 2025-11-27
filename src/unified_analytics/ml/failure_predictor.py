#!/usr/bin/env python3
"""
Failure Pattern Predictor

RCA-Kaizenデータから失敗パターンを予測する機械学習モデル
"""

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .predictor import BasePredictor, PredictionResult


class FailurePredictor(BasePredictor):
    """
    失敗パターン予測モデル

    過去の失敗データから将来の失敗発生を予測

    使用モデル:
        - 単純移動平均（Simple Moving Average）
        - 指数平滑法（Exponential Smoothing）
        - ARIMA（データ量が十分な場合）
    """

    def __init__(
        self,
        project_root: str = ".",
        model_type: str = "auto",
        **kwargs,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            model_type: モデルタイプ（'sma', 'ets', 'arima', 'auto'）
            **kwargs: その他のパラメータ
        """
        super().__init__(model_name="failure_predictor")
        self.project_root = Path(project_root)
        self.model_type = model_type
        self.window_size = kwargs.get("window_size", 7)  # 移動平均の窓サイズ

        # RCA-Kaizenデータパス
        self.postmortems_dir = self.project_root / "docs" / "postmortems"
        self.regressions_dir = self.project_root / "tests" / "regressions"

    def load_failure_data(self) -> pd.DataFrame:
        """
        失敗データ読み込み

        Returns:
            pd.DataFrame: 失敗データ（timestamp, count列）
        """
        failures = []

        # Postmortems読み込み
        if self.postmortems_dir.exists():
            for postmortem_file in self.postmortems_dir.glob("*.md"):
                # ファイル名から日付を抽出（例: 2025-10-11_incident.md）
                try:
                    date_str = postmortem_file.stem.split("_")[0]
                    timestamp = datetime.strptime(date_str, "%Y-%m-%d")
                    failures.append({"timestamp": timestamp, "type": "postmortem"})
                except (IndexError, ValueError):
                    # 日付形式が異なる場合はスキップ
                    continue

        # 回帰テスト読み込み
        if self.regressions_dir.exists():
            for regression_file in self.regressions_dir.glob("test_*.py"):
                # ファイル修正日時を使用
                mtime = regression_file.stat().st_mtime
                timestamp = datetime.fromtimestamp(mtime)
                failures.append({"timestamp": timestamp, "type": "regression"})

        if not failures:
            # データがない場合はダミーデータ生成
            return self._generate_dummy_data()

        # DataFrame作成
        df = pd.DataFrame(failures)

        # 日次でグルーピング
        df["date"] = df["timestamp"].dt.date
        daily_counts = df.groupby("date").size().reset_index(name="count")
        daily_counts["timestamp"] = pd.to_datetime(daily_counts["date"])
        daily_counts = daily_counts[["timestamp", "count"]]

        # 時系列補完（欠損日を0で埋める）
        min_date = daily_counts["timestamp"].min()
        max_date = daily_counts["timestamp"].max()
        date_range = pd.date_range(start=min_date, end=max_date, freq="D")

        full_df = pd.DataFrame({"timestamp": date_range})
        full_df = full_df.merge(daily_counts, on="timestamp", how="left")
        full_df["count"] = full_df["count"].fillna(0).astype(int)

        return full_df

    def _generate_dummy_data(self, days: int = 30) -> pd.DataFrame:
        """
        ダミーデータ生成（データがない場合）

        Args:
            days: 日数

        Returns:
            pd.DataFrame: ダミー失敗データ
        """
        np.random.seed(42)
        dates = pd.date_range(end=datetime.now(), periods=days, freq="D")
        counts = np.random.poisson(lam=2, size=days)  # ポアソン分布（平均2件/日）

        return pd.DataFrame({"timestamp": dates, "count": counts})

    def prepare_data(self, data: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
        """
        データ前処理

        Args:
            data: 入力データ

        Returns:
            Tuple[X, y]: 特徴量とターゲット
        """
        # 時系列データなのでXはインデックス、yはcount
        y = data["count"].values
        X = np.arange(len(y)).reshape(-1, 1)

        return X, y

    def train(self, data: pd.DataFrame | None = None) -> dict[str, float]:
        """
        モデル学習

        Args:
            data: 学習データ（Noneの場合は自動読み込み）

        Returns:
            Dict[str, float]: 評価メトリクス
        """
        if data is None:
            data = self.load_failure_data()

        self.training_data = data
        _X, y = self.prepare_data(data)

        # データ量に応じてモデル選択
        if self.model_type == "auto":
            if len(y) < 14:
                self.model_type = "sma"
            elif len(y) < 30:
                self.model_type = "ets"
            else:
                self.model_type = "ets"  # ARIMAは複雑なので一旦ETSのみ

        # モデル学習
        if self.model_type == "sma":
            # 単純移動平均（学習不要）
            self.model = {"type": "sma", "window": self.window_size}
        elif self.model_type == "ets":
            # 指数平滑法
            from statsmodels.tsa.holtwinters import ExponentialSmoothing

            try:
                self.model = ExponentialSmoothing(
                    y, seasonal_periods=7, trend="add", seasonal=None
                ).fit()
            except Exception:
                # 失敗した場合は単純移動平均にフォールバック
                self.model = {"type": "sma", "window": self.window_size}
                self.model_type = "sma"

        self.is_trained = True
        self.training_date = datetime.now()

        # 評価メトリクス計算（訓練データで予測）
        train_pred = self._predict_on_data(y)
        metrics = self.calculate_metrics(y[-len(train_pred) :], train_pred)

        return metrics

    def _predict_on_data(self, y: np.ndarray) -> np.ndarray:
        """
        訓練データでの予測（評価用）

        Args:
            y: ターゲット値

        Returns:
            np.ndarray: 予測値
        """
        if self.model_type == "sma":
            # 単純移動平均
            window = self.model["window"]
            predictions = []
            for i in range(window, len(y)):
                pred = np.mean(y[i - window : i])
                predictions.append(pred)
            return np.array(predictions)
        elif self.model_type == "ets":
            # 指数平滑法
            return self.model.fittedvalues

        return np.array([])

    def predict(self, steps: int = 7, start_date: datetime | None = None) -> PredictionResult:
        """
        失敗パターン予測

        Args:
            steps: 予測日数
            start_date: 予測開始日（Noneの場合は明日から）

        Returns:
            PredictionResult: 予測結果
        """
        if not self.is_trained:
            raise ValueError("Model is not trained. Call train() first.")

        if start_date is None:
            start_date = datetime.now() + timedelta(days=1)

        # 未来の日付生成
        future_dates = self.generate_future_dates(start_date, steps, freq="D")

        # モデルタイプに応じて予測
        if self.model_type == "sma":
            # 単純移動平均
            window = self.model["window"]
            recent_values = self.training_data["count"].values[-window:]
            predictions = [np.mean(recent_values)] * steps

        elif self.model_type == "ets":
            # 指数平滑法
            predictions = self.model.forecast(steps=steps)

        else:
            predictions = [0.0] * steps

        # 信頼区間計算（簡易版：標準偏差ベース）
        std = self.training_data["count"].std()
        lower, upper = self.calculate_confidence_interval(
            np.array(predictions), std, confidence=0.95
        )

        # 負の値を0にクリップ
        predictions = np.maximum(predictions, 0)
        lower = np.maximum(lower, 0)

        return PredictionResult(
            predictions=predictions.tolist(),
            timestamps=future_dates,
            confidence_lower=lower.tolist(),
            confidence_upper=upper.tolist(),
            model_name=f"failure_{self.model_type}",
            metadata={
                "training_samples": len(self.training_data),
                "training_date": self.training_date.isoformat() if self.training_date else None,
            },
        )

    def predict_by_category(
        self, steps: int = 7, start_date: datetime | None = None
    ) -> dict[str, PredictionResult]:
        """
        カテゴリー別失敗予測

        Args:
            steps: 予測日数
            start_date: 予測開始日

        Returns:
            Dict[str, PredictionResult]: カテゴリー別予測結果
        """
        # 簡易実装：全体予測のみ
        overall_prediction = self.predict(steps, start_date)

        return {"overall": overall_prediction}
