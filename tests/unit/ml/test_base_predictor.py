#!/usr/bin/env python3
"""
BasePredictor Unit Tests

BasePredictorクラスの共通機能テスト
"""

import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
import pytest

if os.getenv("RUN_ML_TESTS", "0") != "1":
    pytest.skip(
        "ML-related tests skipped (set RUN_ML_TESTS=1 to enable).",
        allow_module_level=True,
    )

from src.unified_analytics.ml.predictor import BasePredictor, PredictionResult


# テスト用のダミーPredictor実装
class DummyPredictor(BasePredictor):
    """テスト用の具体的な予測器実装"""

    def __init__(self):
        super().__init__(model_name="dummy_predictor")
        self.trained = False

    def prepare_data(
        self, data: pd.DataFrame
    ) -> tuple[np.ndarray, np.ndarray | None]:
        """ダミーデータ準備"""
        X = data["x"].values.reshape(-1, 1)
        y = data["y"].values if "y" in data.columns else None
        return X, y

    def train(self, data: pd.DataFrame | None = None) -> dict[str, float]:
        """ダミー学習"""
        if data is None:
            data = pd.DataFrame(
                {"x": np.arange(10), "y": np.arange(10) * 2 + np.random.randn(10)}
            )

        X, y = self.prepare_data(data)
        self.model = {"slope": 2.0, "intercept": 0.0}
        self.is_trained = True
        self.training_date = datetime.now()
        self.trained = True

        return {"mae": 0.5, "rmse": 0.7, "mape": 5.0, "r2": 0.95}

    def predict(
        self, steps: int = 7, start_date: datetime | None = None
    ) -> PredictionResult:
        """ダミー予測"""
        if not self.is_trained:
            raise ValueError("Model not trained")

        if start_date is None:
            start_date = datetime.now()

        predictions = [i * 2.0 for i in range(steps)]
        timestamps = self.generate_future_dates(start_date, steps, freq="D")

        return PredictionResult(
            predictions=predictions,
            timestamps=timestamps,
            model_name="dummy_predictor",
            metadata={"test": True},
        )


class TestBasePredictor:
    """BasePredictor共通機能テスト"""

    def test_initialization(self):
        """初期化テスト"""
        predictor = DummyPredictor()

        assert predictor.model_name == "dummy_predictor"
        assert predictor.model is None
        assert not predictor.is_trained
        assert predictor.training_date is None

    def test_train_and_predict(self):
        """学習と予測テスト"""
        predictor = DummyPredictor()

        # 学習前は予測不可
        with pytest.raises(ValueError, match="Model not trained"):
            predictor.predict()

        # 学習実行
        metrics = predictor.train()

        assert predictor.is_trained
        assert predictor.training_date is not None
        assert "mae" in metrics
        assert "rmse" in metrics
        assert "r2" in metrics

        # 学習後は予測可能
        result = predictor.predict(steps=5)

        assert len(result.predictions) == 5
        assert len(result.timestamps) == 5
        assert result.model_name == "dummy_predictor"

    def test_calculate_metrics(self):
        """メトリクス計算テスト"""
        predictor = DummyPredictor()

        y_true = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        y_pred = np.array([1.1, 1.9, 3.2, 3.8, 5.1])

        metrics = predictor.calculate_metrics(y_true, y_pred)

        assert "mae" in metrics
        assert "rmse" in metrics
        assert "mape" in metrics
        assert "r2" in metrics

        # MAEの正確性確認
        expected_mae = np.mean(np.abs(y_true - y_pred))
        assert abs(metrics["mae"] - expected_mae) < 0.01

        # R²の範囲確認（-inf ~ 1.0）
        assert metrics["r2"] <= 1.0

    def test_calculate_metrics_perfect_prediction(self):
        """完全予測時のメトリクス"""
        predictor = DummyPredictor()

        y_true = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        y_pred = y_true.copy()

        metrics = predictor.calculate_metrics(y_true, y_pred)

        assert metrics["mae"] == 0.0
        assert metrics["rmse"] == 0.0
        assert metrics["mape"] == 0.0
        assert metrics["r2"] == pytest.approx(1.0, abs=0.01)

    def test_calculate_confidence_interval(self):
        """信頼区間計算テスト"""
        predictor = DummyPredictor()

        predictions = np.array([10.0, 12.0, 14.0, 16.0, 18.0])
        std = 2.0

        lower, upper = predictor.calculate_confidence_interval(
            predictions, std, confidence=0.95
        )

        # 95%信頼区間: z=1.96
        margin = 1.96 * std

        assert len(lower) == len(predictions)
        assert len(upper) == len(predictions)
        assert np.all(lower == predictions - margin)
        assert np.all(upper == predictions + margin)
        assert np.all(lower < predictions)
        assert np.all(upper > predictions)

    def test_calculate_confidence_interval_90(self):
        """90%信頼区間テスト"""
        predictor = DummyPredictor()

        predictions = np.array([10.0, 12.0, 14.0])
        std = 1.5

        lower, upper = predictor.calculate_confidence_interval(
            predictions, std, confidence=0.90
        )

        # 90%信頼区間: z=1.645
        margin = 1.645 * std

        assert np.allclose(lower, predictions - margin, atol=0.01)
        assert np.allclose(upper, predictions + margin, atol=0.01)

    def test_generate_future_dates(self):
        """未来日付生成テスト"""
        predictor = DummyPredictor()

        start_date = datetime(2025, 1, 1, 0, 0, 0)
        dates = predictor.generate_future_dates(start_date, 5, freq="D")

        assert len(dates) == 5
        assert dates[0] == start_date
        assert dates[1] == start_date + timedelta(days=1)
        assert dates[4] == start_date + timedelta(days=4)

    def test_generate_future_dates_hourly(self):
        """時間単位の未来日付生成"""
        predictor = DummyPredictor()

        start_date = datetime(2025, 1, 1, 12, 0, 0)
        dates = predictor.generate_future_dates(start_date, 3, freq="H")

        assert len(dates) == 3
        assert dates[0] == start_date
        assert dates[1] == start_date + timedelta(hours=1)
        assert dates[2] == start_date + timedelta(hours=2)

    def test_resample_timeseries(self):
        """時系列リサンプリングテスト"""
        predictor = DummyPredictor()

        # 日次データ作成
        dates = pd.date_range("2025-01-01", periods=10, freq="D")
        data = pd.DataFrame(
            {
                "timestamp": dates,
                "value": np.arange(10),
            }
        )

        # 週次にリサンプリング
        resampled = predictor.resample_timeseries(data, "timestamp", "value", "W")

        assert len(resampled) < len(data)
        assert "timestamp" in resampled.columns
        assert "value" in resampled.columns

    def test_save_and_load_model(self):
        """モデル保存・読み込みテスト"""
        predictor = DummyPredictor()
        predictor.train()

        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = Path(tmpdir) / "test_model.pkl"

            # モデル保存
            predictor.save_model(model_path)
            assert model_path.exists()

            # 新しいインスタンス作成
            new_predictor = DummyPredictor()
            assert not new_predictor.is_trained

            # モデル読み込み
            new_predictor.load_model(model_path)

            assert new_predictor.is_trained
            assert new_predictor.model is not None
            assert new_predictor.model_name == "dummy_predictor"

            # 読み込み後に予測可能
            result = new_predictor.predict(steps=3)
            assert len(result.predictions) == 3

    def test_save_model_not_trained(self):
        """未学習モデルの保存試行"""
        predictor = DummyPredictor()

        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = Path(tmpdir) / "test_model.pkl"

            with pytest.raises(ValueError, match="not trained"):
                predictor.save_model(model_path)

    def test_load_model_file_not_found(self):
        """存在しないモデルファイルの読み込み"""
        predictor = DummyPredictor()

        with pytest.raises(FileNotFoundError):
            predictor.load_model(Path("/nonexistent/model.pkl"))


class TestPredictionResult:
    """PredictionResult データクラステスト"""

    def test_prediction_result_basic(self):
        """基本的な PredictionResult 作成"""
        timestamps = [datetime.now() + timedelta(days=i) for i in range(3)]

        result = PredictionResult(
            predictions=[1.0, 2.0, 3.0],
            timestamps=timestamps,
            model_name="test_model",
        )

        assert len(result.predictions) == 3
        assert len(result.timestamps) == 3
        assert result.model_name == "test_model"
        assert result.confidence_lower is None
        assert result.confidence_upper is None
        assert result.metrics is None
        assert result.metadata is None

    def test_prediction_result_with_confidence(self):
        """信頼区間付き PredictionResult"""
        timestamps = [datetime.now() + timedelta(days=i) for i in range(3)]

        result = PredictionResult(
            predictions=[10.0, 12.0, 14.0],
            timestamps=timestamps,
            confidence_lower=[8.0, 10.0, 12.0],
            confidence_upper=[12.0, 14.0, 16.0],
            model_name="test_model",
        )

        assert result.confidence_lower == [8.0, 10.0, 12.0]
        assert result.confidence_upper == [12.0, 14.0, 16.0]

    def test_prediction_result_with_metadata(self):
        """メタデータ付き PredictionResult"""
        timestamps = [datetime.now()]

        result = PredictionResult(
            predictions=[5.0],
            timestamps=timestamps,
            model_name="test_model",
            metrics={"mae": 0.5, "r2": 0.9},
            metadata={"training_samples": 100, "feature_count": 3},
        )

        assert result.metrics["mae"] == 0.5
        assert result.metrics["r2"] == 0.9
        assert result.metadata["training_samples"] == 100
        assert result.metadata["feature_count"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
