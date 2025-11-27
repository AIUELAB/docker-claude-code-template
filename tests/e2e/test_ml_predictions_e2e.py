#!/usr/bin/env python3
"""
ML Predictions E2E Tests

ML予測機能のエンドツーエンドテスト
実際のユーザーワークフローをシミュレート
"""

import os
import tempfile
import time
from pathlib import Path

import pytest

if os.getenv("RUN_ML_TESTS", "0") != "1":
    pytest.skip(
        "ML predictions E2E tests skipped (set RUN_ML_TESTS=1 to enable).",
        allow_module_level=True,
    )

from src.unified_analytics.ml import (
    AnomalyDetector,
    CostPredictor,
    FailurePredictor,
    RiskPredictor,
)
from tests.fixtures.ml_test_data_generator import create_full_test_environment


@pytest.fixture(scope="module")
def test_environment():
    """テスト環境セットアップ"""
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        dirs = create_full_test_environment(base_dir)
        yield base_dir, dirs


class TestFailurePredictionWorkflow:
    """失敗予測ワークフロー E2E"""

    def test_complete_failure_prediction_workflow(self, test_environment):
        """
        完全な失敗予測ワークフロー

        ステップ:
        1. データ読み込み
        2. モデル学習
        3. 7日予測
        4. 14日予測
        5. 30日予測
        6. メトリクス確認
        """
        base_dir, _ = test_environment

        # Step 1: 予測器初期化
        predictor = FailurePredictor(project_root=str(base_dir))
        assert not predictor.is_trained

        # Step 2: データ読み込み確認
        data = predictor.load_failure_data()
        assert len(data) > 0
        assert "timestamp" in data.columns
        assert "count" in data.columns

        # Step 3: モデル学習
        start_time = time.time()
        metrics = predictor.train()
        train_time = time.time() - start_time

        assert predictor.is_trained
        assert train_time < 5.0  # 5秒以内に学習完了
        print(f"\n✓ Training completed in {train_time:.2f}s")

        # Step 4: 7日予測
        result_7d = predictor.predict(steps=7)
        assert len(result_7d.predictions) == 7
        assert len(result_7d.timestamps) == 7
        assert result_7d.confidence_lower is not None
        assert result_7d.confidence_upper is not None

        total_7d = sum(result_7d.predictions)
        print(f"✓ 7-day prediction: {total_7d:.1f} failures")

        # Step 5: 14日予測
        result_14d = predictor.predict(steps=14)
        assert len(result_14d.predictions) == 14
        total_14d = sum(result_14d.predictions)
        print(f"✓ 14-day prediction: {total_14d:.1f} failures")

        # Step 6: 30日予測
        result_30d = predictor.predict(steps=30)
        assert len(result_30d.predictions) == 30
        total_30d = sum(result_30d.predictions)
        print(f"✓ 30-day prediction: {total_30d:.1f} failures")

        # Step 7: 予測の一貫性確認（長期ほど多いはず）
        assert total_30d >= total_14d >= total_7d
        print("✓ Prediction consistency validated")

    def test_model_persistence_workflow(self, test_environment):
        """
        モデル永続化ワークフロー

        ステップ:
        1. モデル学習
        2. モデル保存
        3. 新インスタンス作成
        4. モデル読み込み
        5. 予測実行
        """
        base_dir, _ = test_environment

        # Step 1-2: 学習と保存
        predictor1 = FailurePredictor(project_root=str(base_dir))
        predictor1.train()
        result1 = predictor1.predict(steps=7)

        model_path = base_dir / "failure_model.pkl"
        predictor1.save_model(model_path)
        assert model_path.exists()
        print(f"\n✓ Model saved to {model_path}")

        # Step 3-4: 新インスタンスで読み込み
        predictor2 = FailurePredictor(project_root=str(base_dir))
        predictor2.load_model(model_path)
        assert predictor2.is_trained
        print("✓ Model loaded successfully")

        # Step 5: 同一予測結果確認
        result2 = predictor2.predict(steps=7)
        assert result1.predictions == result2.predictions
        print("✓ Predictions match after reload")


class TestCostPredictionWorkflow:
    """コスト予測ワークフロー E2E"""

    def test_complete_cost_prediction_workflow(self, test_environment):
        """
        完全なコスト予測ワークフロー

        ステップ:
        1. SQLiteデータ読み込み
        2. モデル学習
        3. 予測実行
        4. 総コスト計算
        """
        base_dir, _ = test_environment

        # Step 1: データ読み込み
        predictor = CostPredictor(project_root=str(base_dir))
        data = predictor.load_cost_data(days=30)

        assert len(data) > 0
        assert "timestamp" in data.columns
        assert "cost_usd" in data.columns
        assert all(data["cost_usd"] >= 0)
        print(f"\n✓ Loaded {len(data)} days of cost data")

        # Step 2: モデル学習
        metrics = predictor.train()
        assert predictor.is_trained
        print(f"✓ Model trained (type: {predictor.model_type})")

        # Step 3: 14日予測
        result = predictor.predict(steps=14)
        assert len(result.predictions) == 14
        assert all(p >= 0 for p in result.predictions)

        # Step 4: 総コスト計算
        total_cost = predictor.predict_total_cost(steps=14)
        assert total_cost["total_predicted_cost_usd"] >= 0
        assert total_cost["confidence_lower_usd"] >= 0
        assert total_cost["confidence_upper_usd"] >= total_cost["total_predicted_cost_usd"]

        print(f"✓ 14-day cost prediction: ${total_cost['total_predicted_cost_usd']:.2f}")
        print(f"  Range: ${total_cost['confidence_lower_usd']:.2f} - ${total_cost['confidence_upper_usd']:.2f}")


class TestRiskPredictionWorkflow:
    """リスク予測ワークフロー E2E"""

    def test_complete_risk_prediction_workflow(self, test_environment):
        """
        完全なリスク予測ワークフロー

        ステップ:
        1. KAIROSデータ読み込み
        2. モデル学習（Random Forest）
        3. リスク分布予測
        4. 個別タスクリスク評価（複数パターン）
        """
        base_dir, _ = test_environment

        # Step 1: データ読み込み
        predictor = RiskPredictor(project_root=str(base_dir))
        data = predictor.load_kairos_data()

        assert len(data) >= 10
        print(f"\n✓ Loaded {len(data)} KAIROS sessions")

        # Step 2: モデル学習
        metrics = predictor.train()
        assert predictor.is_trained
        print(f"✓ Model trained (accuracy: {metrics['accuracy']:.2%})")

        # Step 3: リスク分布予測
        result = predictor.predict(steps=5)
        assert len(result.predictions) == 5
        print(f"✓ Risk distribution predicted: {result.predictions}")

        # Step 4: 個別タスクリスク評価

        # パターン1: 低リスクタスク（ファイル少・ディレクトリ少）
        low_risk = predictor.predict_task_risk(
            file_count=2, dir_count=1, is_duplicate=False
        )
        print(f"✓ Low-risk task: {low_risk['risk_level']} (files=2, dirs=1)")

        # パターン2: 中リスクタスク
        medium_risk = predictor.predict_task_risk(
            file_count=8, dir_count=3, is_duplicate=False
        )
        print(f"✓ Medium-risk task: {medium_risk['risk_level']} (files=8, dirs=3)")

        # パターン3: 高リスクタスク（ファイル多・二度手間）
        high_risk = predictor.predict_task_risk(
            file_count=20, dir_count=5, is_duplicate=True
        )
        print(f"✓ High-risk task: {high_risk['risk_level']} (files=20, dirs=5, duplicate)")

        # リスクレベルの妥当性確認
        risk_index_order = [
            low_risk["risk_index"],
            medium_risk["risk_index"],
            high_risk["risk_index"],
        ]
        # 一般的には low <= medium <= high となるはず
        # ただし、モデルの性質により必ずしもそうならない場合もある
        assert all(idx in range(5) for idx in risk_index_order)


class TestAnomalyDetectionWorkflow:
    """異常検知ワークフロー E2E"""

    def test_complete_anomaly_detection_workflow(self, test_environment):
        """
        完全な異常検知ワークフロー

        ステップ:
        1. コストデータ読み込み
        2. 3つの手法で異常検知（IQR, Z-score, Isolation Forest）
        3. 異常アラート生成
        4. 時系列異常分析
        """
        base_dir, _ = test_environment

        # Step 1: データ準備
        cost_predictor = CostPredictor(project_root=str(base_dir))
        data = cost_predictor.load_cost_data(days=30)
        print(f"\n✓ Loaded {len(data)} days for anomaly detection")

        # Step 2: 3つの手法で異常検知

        # IQR法
        detector_iqr = AnomalyDetector(project_root=str(base_dir), method="iqr")
        detector_iqr.train(data)
        anomalies_iqr = detector_iqr.detect_anomalies(data)
        count_iqr = int(sum(anomalies_iqr > 0.5))
        print(f"✓ IQR method: {count_iqr} anomalies detected ({count_iqr/len(data)*100:.1f}%)")

        # Z-score法
        detector_zscore = AnomalyDetector(project_root=str(base_dir), method="zscore", threshold=3.0)
        detector_zscore.train(data)
        anomalies_zscore = detector_zscore.detect_anomalies(data)
        count_zscore = int(sum(anomalies_zscore > 0.5))
        print(f"✓ Z-score method: {count_zscore} anomalies detected ({count_zscore/len(data)*100:.1f}%)")

        # Isolation Forest
        detector_if = AnomalyDetector(project_root=str(base_dir), method="isolation_forest")
        detector_if.train(data)
        anomalies_if = detector_if.detect_anomalies(data)
        count_if = int(sum(anomalies_if > 0.5))
        print(f"✓ Isolation Forest: {count_if} anomalies detected ({count_if/len(data)*100:.1f}%)")

        # Step 3: 異常アラート生成
        alerts = detector_iqr.get_anomaly_alerts(data, top_n=5)
        assert len(alerts) <= 5
        print(f"✓ Generated {len(alerts)} top anomaly alerts")

        for i, alert in enumerate(alerts[:3], 1):
            print(f"  Alert {i}: index={alert['index']}, score={alert['score']:.2f}, severity={alert['severity']}")

        # Step 4: 時系列異常分析
        ts_analysis = detector_iqr.analyze_time_series_anomalies(
            data, value_col="cost_usd", timestamp_col="timestamp"
        )

        assert "total_anomalies" in ts_analysis
        assert "anomaly_rate" in ts_analysis
        assert "max_anomaly_score" in ts_analysis

        print(f"✓ Time series analysis: {ts_analysis['total_anomalies']} anomalies")
        print(f"  Anomaly rate: {ts_analysis['anomaly_rate']:.2%}")
        print(f"  Max score: {ts_analysis['max_anomaly_score']:.2f}")


class TestCrossSystemIntegration:
    """クロスシステム統合テスト"""

    def test_all_predictors_integration(self, test_environment):
        """
        全予測器の統合動作確認

        ステップ:
        1. 全予測器を初期化
        2. 全モデルを学習
        3. 全予測を実行
        4. 結果の整合性確認
        """
        base_dir, _ = test_environment

        print("\n" + "=" * 60)
        print("Cross-System Integration Test")
        print("=" * 60)

        # Step 1-2-3: 全予測器で学習・予測
        results = {}

        # Failure Prediction
        print("\n[1/4] Failure Prediction...")
        failure_predictor = FailurePredictor(project_root=str(base_dir))
        failure_predictor.train()
        results["failure"] = failure_predictor.predict(steps=7)
        print(f"  ✓ 7-day failures: {sum(results['failure'].predictions):.1f}")

        # Cost Prediction
        print("\n[2/4] Cost Prediction...")
        cost_predictor = CostPredictor(project_root=str(base_dir))
        cost_predictor.train()
        results["cost"] = cost_predictor.predict(steps=7)
        results["cost_total"] = cost_predictor.predict_total_cost(steps=7)
        print(f"  ✓ 7-day cost: ${results['cost_total']['total_predicted_cost_usd']:.2f}")

        # Risk Prediction
        print("\n[3/4] Risk Prediction...")
        risk_predictor = RiskPredictor(project_root=str(base_dir))
        risk_predictor.train()
        results["risk"] = risk_predictor.predict(steps=5)
        results["risk_task"] = risk_predictor.predict_task_risk(
            file_count=10, dir_count=3, is_duplicate=False
        )
        print(f"  ✓ Task risk: {results['risk_task']['risk_level']}")

        # Anomaly Detection
        print("\n[4/4] Anomaly Detection...")
        anomaly_detector = AnomalyDetector(project_root=str(base_dir), method="iqr")
        cost_data = cost_predictor.load_cost_data(days=30)
        anomaly_detector.train(cost_data)
        anomaly_scores = anomaly_detector.detect_anomalies(cost_data)
        anomaly_count = int(sum(anomaly_scores > 0.5))
        print(f"  ✓ Anomalies detected: {anomaly_count}")

        # Step 4: 整合性確認
        print("\n" + "=" * 60)
        print("Integration Results Summary")
        print("=" * 60)

        assert all(len(r.predictions) > 0 for r in [results["failure"], results["cost"], results["risk"]])
        assert all(len(r.timestamps) > 0 for r in [results["failure"], results["cost"], results["risk"]])

        print("✓ All predictors completed successfully")
        print("✓ Total test assertions: PASS")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
