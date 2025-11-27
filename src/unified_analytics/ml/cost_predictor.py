#!/usr/bin/env python3
"""
Cost Predictor

OpenAI Costデータからコストを予測する機械学習モデル
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .predictor import BasePredictor, PredictionResult


class CostPredictor(BasePredictor):
    """
    コスト予測モデル

    過去のAPI使用コストから将来のコストを予測

    使用モデル:
        - 線形回帰（Linear Regression）
        - 指数平滑法（Exponential Smoothing）
    """

    def __init__(self, project_root: str = ".", model_type: str = "auto", **kwargs) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            model_type: モデルタイプ（'linear', 'ets', 'auto'）
            **kwargs: その他のパラメータ
        """
        super().__init__(model_name="cost_predictor")
        self.project_root = Path(project_root)
        self.model_type = model_type

        # OpenAI CostデータベースPath
        self.db_path = self.project_root / ".openai_cost" / "usage.db"

    def load_cost_data(self, days: int = 30) -> pd.DataFrame:
        """
        コストデータ読み込み

        Args:
            days: 取得日数

        Returns:
            pd.DataFrame: コストデータ（timestamp, cost_usd列）
        """
        if not self.db_path.exists():
            # データがない場合はダミーデータ生成
            return self._generate_dummy_data(days)

        try:
            conn = sqlite3.connect(self.db_path)

            # 日次コスト取得
            query = """
                SELECT
                    DATE(timestamp) as date,
                    SUM(cost_usd) as cost_usd
                FROM usage
                GROUP BY DATE(timestamp)
                ORDER BY date DESC
                LIMIT ?
            """

            df = pd.read_sql_query(query, conn, params=(days,))
            conn.close()

            if df.empty:
                return self._generate_dummy_data(days)

            df["timestamp"] = pd.to_datetime(df["date"])
            df = df[["timestamp", "cost_usd"]].sort_values("timestamp")

            return df

        except Exception:
            # エラーの場合はダミーデータ
            return self._generate_dummy_data(days)

    def _generate_dummy_data(self, days: int = 30) -> pd.DataFrame:
        """
        ダミーデータ生成

        Args:
            days: 日数

        Returns:
            pd.DataFrame: ダミーコストデータ
        """
        np.random.seed(42)
        dates = pd.date_range(end=datetime.now(), periods=days, freq="D")

        # 線形トレンド + ノイズ
        trend = np.linspace(10, 20, days)
        noise = np.random.normal(0, 2, days)
        costs = np.maximum(trend + noise, 0)  # 負の値を排除

        return pd.DataFrame({"timestamp": dates, "cost_usd": costs})

    def prepare_data(self, data: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
        """
        データ前処理

        Args:
            data: 入力データ

        Returns:
            Tuple[X, y]: 特徴量とターゲット
        """
        # 時系列データ：日数をXに、コストをyに
        data = data.sort_values("timestamp").reset_index(drop=True)
        X = np.arange(len(data)).reshape(-1, 1)
        y = data["cost_usd"].values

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
            data = self.load_cost_data()

        self.training_data = data
        X, y = self.prepare_data(data)

        # データ量に応じてモデル選択
        if self.model_type == "auto":
            if len(y) < 14:
                self.model_type = "linear"
            else:
                self.model_type = "ets"

        # モデル学習
        if self.model_type == "linear":
            # 線形回帰
            from sklearn.linear_model import LinearRegression

            self.model = LinearRegression()
            self.model.fit(X, y)

        elif self.model_type == "ets":
            # 指数平滑法
            from statsmodels.tsa.holtwinters import ExponentialSmoothing

            try:
                self.model = ExponentialSmoothing(
                    y, seasonal_periods=7, trend="add", seasonal=None
                ).fit()
            except Exception:
                # 失敗した場合は線形回帰にフォールバック
                from sklearn.linear_model import LinearRegression

                self.model = LinearRegression()
                self.model.fit(X, y)
                self.model_type = "linear"

        self.is_trained = True
        self.training_date = datetime.now()

        # 評価メトリクス計算
        if self.model_type == "linear":
            train_pred = self.model.predict(X)
        else:
            train_pred = self.model.fittedvalues

        metrics = self.calculate_metrics(y, train_pred)

        return metrics

    def predict(self, steps: int = 7, start_date: datetime | None = None) -> PredictionResult:
        """
        コスト予測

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
        if self.model_type == "linear":
            # 線形回帰
            n_train = len(self.training_data)
            future_X = np.arange(n_train, n_train + steps).reshape(-1, 1)
            predictions = self.model.predict(future_X)

        elif self.model_type == "ets":
            # 指数平滑法
            predictions = self.model.forecast(steps=steps)

        else:
            predictions = np.zeros(steps)

        # 負の値を0にクリップ
        predictions = np.maximum(predictions, 0)

        # 信頼区間計算
        std = self.training_data["cost_usd"].std()
        lower, upper = self.calculate_confidence_interval(predictions, std, confidence=0.95)
        lower = np.maximum(lower, 0)

        return PredictionResult(
            predictions=predictions.tolist(),
            timestamps=future_dates,
            confidence_lower=lower.tolist(),
            confidence_upper=upper.tolist(),
            model_name=f"cost_{self.model_type}",
            metadata={
                "training_samples": len(self.training_data),
                "training_date": self.training_date.isoformat() if self.training_date else None,
                "unit": "USD",
            },
        )

    def predict_total_cost(
        self, steps: int = 7, start_date: datetime | None = None
    ) -> dict[str, float]:
        """
        期間内の総コスト予測

        Args:
            steps: 予測日数
            start_date: 予測開始日

        Returns:
            Dict[str, float]: 総コスト予測
        """
        result = self.predict(steps, start_date)

        total_cost = sum(result.predictions)
        total_lower = sum(result.confidence_lower) if result.confidence_lower else 0
        total_upper = sum(result.confidence_upper) if result.confidence_upper else 0

        return {
            "total_predicted_cost_usd": total_cost,
            "confidence_lower_usd": total_lower,
            "confidence_upper_usd": total_upper,
            "period_days": steps,
        }

    def predict_by_model(
        self, steps: int = 7, start_date: datetime | None = None
    ) -> dict[str, PredictionResult]:
        """
        モデル別コスト予測

        Args:
            steps: 予測日数
            start_date: 予測開始日

        Returns:
            Dict[str, PredictionResult]: モデル別予測結果
        """
        # 簡易実装：全体予測のみ
        overall_prediction = self.predict(steps, start_date)

        return {"overall": overall_prediction}
