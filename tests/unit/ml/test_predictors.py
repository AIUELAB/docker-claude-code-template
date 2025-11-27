#!/usr/bin/env python3
"""
Predictor Unit Tests

4つの予測器（Failure, Cost, Risk, Anomaly）の統合単体テスト
"""

import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

if os.getenv("RUN_ML_TESTS", "0") != "1":
    pytest.skip(
        "ML-related tests skipped (set RUN_ML_TESTS=1 to enable).",
        allow_module_level=True,
    )

from src.unified_analytics.ml import (
    AnomalyDetector,
    CostPredictor,
    FailurePredictor,
    RiskPredictor,
)
from tests.fixtures.ml_test_data_generator import MLTestDataGenerator


@pytest.fixture
def test_environment():
    """テスト環境セットアップ"""
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        generator = MLTestDataGenerator()

        # テストディレクトリ作成
        dirs = {
            "openai_cost": base_dir / ".openai_cost",
            "kairos": base_dir / ".kairos",
            "postmortems": base_dir / "docs" / "postmortems",
            "regressions": base_dir / "tests" / "regressions",
        }

        # データ生成
        generator.create_test_sqlite_db(dirs["openai_cost"] / "usage.db", days=30)
        generator.create_test_kairos_files(dirs["kairos"], sessions=50)
        generator.create_test_rca_files(
            dirs["postmortems"], dirs["regressions"], count=20
        )

        yield base_dir, dirs


class TestFailurePredictor:
    """FailurePredictor テスト"""

    def test_initialization(self, test_environment):
        """初期化テスト"""
        base_dir, _ = test_environment
        predictor = FailurePredictor(project_root=str(base_dir))

        assert predictor.model_name == "failure_predictor"
        assert predictor.model_type == "auto"
        assert not predictor.is_trained

    def test_load_failure_data(self, test_environment):
        """失敗データ読み込みテスト"""
        base_dir, _ = test_environment
        predictor = FailurePredictor(project_root=str(base_dir))

        data = predictor.load_failure_data()

        assert isinstance(data, pd.DataFrame)
        assert "timestamp" in data.columns
        assert "count" in data.columns
        assert len(data) > 0

    def test_train_with_small_data(self, test_environment):
        """少量データでの学習（SMAモデル）"""
        base_dir, _ = test_environment
        predictor = FailurePredictor(project_root=str(base_dir), model_type="auto")

        # 小データセット生成
        generator = MLTestDataGenerator()
        small_data = generator.generate_failure_data(days=10)

        metrics = predictor.train(data=small_data)

        assert predictor.is_trained
        assert predictor.model_type == "sma"
        assert "mae" in metrics or "training_samples" in metrics

    def test_train_with_large_data(self, test_environment):
        """大量データでの学習（ETSモデル）"""
        base_dir, _ = test_environment
        predictor = FailurePredictor(project_root=str(base_dir), model_type="auto")

        # 大データセット生成
        generator = MLTestDataGenerator()
        large_data = generator.generate_failure_data(days=40)

        metrics = predictor.train(data=large_data)

        assert predictor.is_trained
        assert predictor.model_type == "ets"

    def test_predict(self, test_environment):
        """予測テスト"""
        base_dir, _ = test_environment
        predictor = FailurePredictor(project_root=str(base_dir))

        # 学習
        predictor.train()

        # 7日予測
        result = predictor.predict(steps=7)

        assert len(result.predictions) == 7
        assert len(result.timestamps) == 7
        assert result.confidence_lower is not None
        assert result.confidence_upper is not None
        assert all(p >= 0 for p in result.predictions)  # 負の値なし


class TestCostPredictor:
    """CostPredictor テスト"""

    def test_initialization(self, test_environment):
        """初期化テスト"""
        base_dir, _ = test_environment
        predictor = CostPredictor(project_root=str(base_dir))

        assert predictor.model_name == "cost_predictor"
        assert predictor.model_type == "auto"
        assert not predictor.is_trained

    def test_load_cost_data(self, test_environment):
        """コストデータ読み込みテスト"""
        base_dir, _ = test_environment
        predictor = CostPredictor(project_root=str(base_dir))

        data = predictor.load_cost_data(days=30)

        assert isinstance(data, pd.DataFrame)
        assert "timestamp" in data.columns
        assert "cost_usd" in data.columns
        assert len(data) > 0
        assert all(data["cost_usd"] >= 0)  # 負のコストなし

    def test_train(self, test_environment):
        """学習テスト"""
        base_dir, _ = test_environment
        predictor = CostPredictor(project_root=str(base_dir))

        metrics = predictor.train()

        assert predictor.is_trained
        assert predictor.model_type in ["linear", "ets"]
        assert isinstance(metrics, dict)

    def test_predict(self, test_environment):
        """予測テスト"""
        base_dir, _ = test_environment
        predictor = CostPredictor(project_root=str(base_dir))

        predictor.train()
        result = predictor.predict(steps=14)

        assert len(result.predictions) == 14
        assert len(result.timestamps) == 14
        assert result.confidence_lower is not None
        assert result.confidence_upper is not None
        assert all(p >= 0 for p in result.predictions)  # 負のコストなし

    def test_predict_total_cost(self, test_environment):
        """総コスト予測テスト"""
        base_dir, _ = test_environment
        predictor = CostPredictor(project_root=str(base_dir))

        predictor.train()
        total_cost = predictor.predict_total_cost(steps=7)

        assert "total_predicted_cost_usd" in total_cost
        assert "confidence_lower_usd" in total_cost
        assert "confidence_upper_usd" in total_cost
        assert "period_days" in total_cost
        assert total_cost["period_days"] == 7
        assert total_cost["total_predicted_cost_usd"] >= 0


class TestRiskPredictor:
    """RiskPredictor テスト"""

    def test_initialization(self, test_environment):
        """初期化テスト"""
        base_dir, _ = test_environment
        predictor = RiskPredictor(project_root=str(base_dir))

        assert predictor.model_name == "risk_predictor"
        assert predictor.model_type == "random_forest"
        assert predictor.risk_levels == ["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

    def test_load_kairos_data(self, test_environment):
        """KAIROSデータ読み込みテスト"""
        base_dir, _ = test_environment
        predictor = RiskPredictor(project_root=str(base_dir))

        data = predictor.load_kairos_data()

        assert isinstance(data, pd.DataFrame)
        assert "file_count" in data.columns
        assert "dir_count" in data.columns
        assert "risk_level" in data.columns
        assert "is_duplicate" in data.columns
        assert len(data) >= 10  # 最低限のデータ数

    def test_train_random_forest(self, test_environment):
        """Random Forest学習テスト"""
        base_dir, _ = test_environment
        predictor = RiskPredictor(project_root=str(base_dir), model_type="random_forest")

        metrics = predictor.train()

        assert predictor.is_trained
        assert "accuracy" in metrics
        assert "precision" in metrics
        assert "recall" in metrics
        assert "f1" in metrics
        assert 0 <= metrics["accuracy"] <= 1

    def test_train_logistic(self, test_environment):
        """Logistic Regression学習テスト"""
        base_dir, _ = test_environment
        predictor = RiskPredictor(project_root=str(base_dir), model_type="logistic")

        metrics = predictor.train()

        assert predictor.is_trained
        assert "accuracy" in metrics

    def test_predict(self, test_environment):
        """リスク分布予測テスト"""
        base_dir, _ = test_environment
        predictor = RiskPredictor(project_root=str(base_dir))

        predictor.train()
        result = predictor.predict(steps=5)

        assert len(result.predictions) == 5
        assert len(result.timestamps) == 5
        assert result.metadata is not None
        assert "risk_levels" in result.metadata

    def test_predict_task_risk(self, test_environment):
        """個別タスクリスク予測テスト"""
        base_dir, _ = test_environment
        predictor = RiskPredictor(project_root=str(base_dir))

        predictor.train()

        # 低リスクタスク
        low_risk = predictor.predict_task_risk(file_count=2, dir_count=1, is_duplicate=False)
        assert low_risk["risk_level"] in predictor.risk_levels
        assert "risk_index" in low_risk
        assert "features" in low_risk

        # 高リスクタスク
        high_risk = predictor.predict_task_risk(file_count=20, dir_count=5, is_duplicate=True)
        assert high_risk["risk_level"] in predictor.risk_levels

        # 確率分布確認（Random Forestの場合）
        if "probabilities" in high_risk:
            probs = high_risk["probabilities"]
            assert len(probs) == 5  # 5つのリスクレベル
            assert abs(sum(probs.values()) - 1.0) < 0.01  # 確率合計≈1


class TestAnomalyDetector:
    """AnomalyDetector テスト"""

    def test_initialization_iqr(self):
        """IQR初期化テスト"""
        detector = AnomalyDetector(project_root=".", method="iqr")

        assert detector.model_name == "anomaly_detector"
        assert detector.method == "iqr"
        assert not detector.is_trained

    def test_initialization_zscore(self):
        """Z-score初期化テスト"""
        detector = AnomalyDetector(project_root=".", method="zscore", threshold=2.5)

        assert detector.method == "zscore"
        assert detector.threshold == 2.5

    def test_initialization_isolation_forest(self):
        """Isolation Forest初期化テスト"""
        detector = AnomalyDetector(project_root=".", method="isolation_forest")

        assert detector.method == "isolation_forest"

    def test_train_iqr(self):
        """IQR学習テスト"""
        detector = AnomalyDetector(project_root=".", method="iqr")

        # テストデータ生成
        generator = MLTestDataGenerator()
        data = generator.generate_anomaly_data(samples=30, anomaly_rate=0.1)

        metrics = detector.train(data)

        assert detector.is_trained
        assert detector.model is not None
        assert detector.model["method"] == "iqr"
        assert "q1" in detector.model
        assert "q3" in detector.model
        assert "iqr" in detector.model

    def test_train_zscore(self):
        """Z-score学習テスト"""
        detector = AnomalyDetector(project_root=".", method="zscore")

        generator = MLTestDataGenerator()
        data = generator.generate_anomaly_data(samples=30)

        metrics = detector.train(data)

        assert detector.is_trained
        assert detector.model["method"] == "zscore"
        assert "mean" in detector.model
        assert "std" in detector.model

    def test_detect_anomalies(self):
        """異常検知テスト"""
        detector = AnomalyDetector(project_root=".", method="iqr")

        generator = MLTestDataGenerator()
        data = generator.generate_anomaly_data(samples=30, anomaly_rate=0.15)

        detector.train(data)
        anomaly_scores = detector.detect_anomalies(data)

        assert len(anomaly_scores) == len(data)
        assert all(0 <= score <= 1 for score in anomaly_scores)
        assert np.sum(anomaly_scores > 0) > 0  # 少なくとも1つは異常検出

    def test_get_anomaly_alerts(self):
        """異常アラート生成テスト"""
        detector = AnomalyDetector(project_root=".", method="zscore", threshold=2.0)

        generator = MLTestDataGenerator()
        data = generator.generate_anomaly_data(samples=30, anomaly_rate=0.2)

        detector.train(data)
        alerts = detector.get_anomaly_alerts(data, top_n=5)

        assert isinstance(alerts, list)
        assert len(alerts) <= 5  # Top 5まで
        for alert in alerts:
            assert "index" in alert
            assert "score" in alert
            assert "data" in alert
            assert "severity" in alert
            assert alert["severity"] in ["high", "medium"]

    def test_analyze_time_series_anomalies(self):
        """時系列異常分析テスト"""
        detector = AnomalyDetector(project_root=".", method="iqr")

        generator = MLTestDataGenerator()
        data = generator.generate_anomaly_data(samples=30, anomaly_rate=0.1)

        result = detector.analyze_time_series_anomalies(
            data, value_col="cost_usd", timestamp_col="timestamp"
        )

        assert "method" in result
        assert "total_anomalies" in result
        assert "anomaly_rate" in result
        assert "anomaly_dates" in result
        assert "max_anomaly_score" in result
        assert 0 <= result["anomaly_rate"] <= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
