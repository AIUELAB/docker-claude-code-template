#!/usr/bin/env python3
"""
ML API Integration Tests

ML予測APIエンドポイントの統合テスト
"""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

if os.getenv("RUN_ML_API_TESTS", "0") != "1":
    pytest.skip(
        "ML API integration tests skipped (set RUN_ML_API_TESTS=1 to enable).",
        allow_module_level=True,
    )

from src.unified_analytics.api.unified_api import app
from tests.fixtures.ml_test_data_generator import create_full_test_environment


@pytest.fixture(scope="module")
def test_environment():
    """テスト環境セットアップ（モジュール全体で共有）"""
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        dirs = create_full_test_environment(base_dir)
        yield base_dir, dirs


@pytest.fixture(scope="module")
def client():
    """FastAPI TestClient"""
    return TestClient(app)


class TestFailurePredictionAPI:
    """失敗予測APIテスト"""

    def test_failure_prediction_default(self, client, test_environment):
        """デフォルトパラメータでの失敗予測"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/failures",
            params={"project_root": str(base_dir), "steps": 7},
        )

        assert response.status_code == 200
        data = response.json()

        # レスポンス構造確認
        assert "prediction" in data
        assert "total_predicted_failures" in data
        assert "average_daily_failures" in data

        # prediction詳細確認
        pred = data["prediction"]
        assert "predictions" in pred
        assert "timestamps" in pred
        assert "model_name" in pred
        assert len(pred["predictions"]) == 7
        assert len(pred["timestamps"]) == 7

    def test_failure_prediction_14days(self, client, test_environment):
        """14日予測"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/failures",
            params={"project_root": str(base_dir), "steps": 14},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["prediction"]["predictions"]) == 14

    def test_failure_prediction_invalid_steps(self, client, test_environment):
        """無効なステップ数（範囲外）"""
        base_dir, _ = test_environment

        # 範囲外: 0日
        response = client.get(
            "/api/v1/predictions/failures",
            params={"project_root": str(base_dir), "steps": 0},
        )
        assert response.status_code == 422  # Validation Error

        # 範囲外: 100日
        response = client.get(
            "/api/v1/predictions/failures",
            params={"project_root": str(base_dir), "steps": 100},
        )
        assert response.status_code == 422

    def test_failure_prediction_confidence_interval(self, client, test_environment):
        """信頼区間の確認"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/failures",
            params={"project_root": str(base_dir), "steps": 7},
        )

        data = response.json()
        pred = data["prediction"]

        # 信頼区間存在確認
        assert "confidence_lower" in pred
        assert "confidence_upper" in pred
        assert len(pred["confidence_lower"]) == 7
        assert len(pred["confidence_upper"]) == 7

        # 信頼区間の論理チェック
        for i in range(7):
            lower = pred["confidence_lower"][i]
            upper = pred["confidence_upper"][i]
            prediction = pred["predictions"][i]
            assert lower <= prediction <= upper


class TestCostPredictionAPI:
    """コスト予測APIテスト"""

    def test_cost_prediction_default(self, client, test_environment):
        """デフォルトパラメータでのコスト予測"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/costs",
            params={"project_root": str(base_dir), "steps": 7},
        )

        assert response.status_code == 200
        data = response.json()

        # レスポンス構造確認
        assert "prediction" in data
        assert "total_predicted_cost_usd" in data
        assert "average_daily_cost_usd" in data
        assert "confidence_range_usd" in data

        # コスト範囲確認
        assert "lower" in data["confidence_range_usd"]
        assert "upper" in data["confidence_range_usd"]

    def test_cost_prediction_30days(self, client, test_environment):
        """30日予測"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/costs",
            params={"project_root": str(base_dir), "steps": 30},
        )

        assert response.status_code == 200
        data = response.json()

        # 予測値が負でないことを確認
        for cost in data["prediction"]["predictions"]:
            assert cost >= 0

        # 総コストが正であることを確認
        assert data["total_predicted_cost_usd"] >= 0
        assert data["average_daily_cost_usd"] >= 0

    def test_cost_prediction_metadata(self, client, test_environment):
        """メタデータの確認"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/costs",
            params={"project_root": str(base_dir), "steps": 14},
        )

        data = response.json()
        metadata = data["prediction"]["metadata"]

        assert "unit" in metadata
        assert metadata["unit"] == "USD"


class TestRiskPredictionAPI:
    """リスク予測APIテスト"""

    def test_risk_prediction_default(self, client, test_environment):
        """デフォルトパラメータでのリスク予測"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/risks",
            params={"project_root": str(base_dir), "steps": 5},
        )

        assert response.status_code == 200
        data = response.json()

        # レスポンス構造確認
        assert "prediction" in data
        assert "risk_levels" in data
        assert data["risk_levels"] == ["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

    def test_risk_prediction_individual_task(self, client, test_environment):
        """個別タスクリスク評価"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/risks",
            params={
                "project_root": str(base_dir),
                "steps": 5,
                "file_count": 8,
                "dir_count": 3,
                "is_duplicate": False,
            },
        )

        assert response.status_code == 200
        data = response.json()

        # 個別タスクリスク情報確認
        assert "individual_task_risk" in data
        task_risk = data["individual_task_risk"]

        assert "risk_level" in task_risk
        assert "risk_index" in task_risk
        assert "features" in task_risk

        # risk_levelが5段階のいずれかであることを確認
        assert task_risk["risk_level"] in data["risk_levels"]

        # featuresの確認
        features = task_risk["features"]
        assert features["file_count"] == 8
        assert features["dir_count"] == 3
        assert features["is_duplicate"] is False

    def test_risk_prediction_high_risk_task(self, client, test_environment):
        """高リスクタスク評価"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/risks",
            params={
                "project_root": str(base_dir),
                "steps": 5,
                "file_count": 20,
                "dir_count": 5,
                "is_duplicate": True,
            },
        )

        data = response.json()
        task_risk = data["individual_task_risk"]

        # 高ファイル数・二度手間タスクは高リスクになるはず
        assert task_risk["risk_level"] in ["MEDIUM", "HIGH", "CRITICAL"]


class TestAnomalyDetectionAPI:
    """異常検知APIテスト"""

    def test_anomaly_detection_iqr(self, client, test_environment):
        """IQR法による異常検知"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/anomalies",
            params={"project_root": str(base_dir), "method": "iqr", "top_n": 5},
        )

        assert response.status_code == 200
        data = response.json()

        # レスポンス構造確認
        assert "method" in data
        assert data["method"] == "iqr"
        assert "anomaly_scores" in data
        assert "anomaly_count" in data
        assert "anomaly_rate" in data
        assert "top_anomalies" in data

        # スコアの妥当性確認
        assert all(0 <= score <= 1 for score in data["anomaly_scores"])
        assert 0 <= data["anomaly_rate"] <= 1

    def test_anomaly_detection_zscore(self, client, test_environment):
        """Z-score法による異常検知"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/anomalies",
            params={"project_root": str(base_dir), "method": "zscore", "top_n": 3},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["method"] == "zscore"
        assert len(data["top_anomalies"]) <= 3

    def test_anomaly_detection_isolation_forest(self, client, test_environment):
        """Isolation Forest法による異常検知"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/anomalies",
            params={"project_root": str(base_dir), "method": "isolation_forest"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["method"] == "isolation_forest"

    def test_anomaly_detection_invalid_method(self, client, test_environment):
        """無効な検知手法"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/anomalies",
            params={"project_root": str(base_dir), "method": "invalid_method"},
        )

        assert response.status_code == 422  # Validation Error

    def test_anomaly_detection_top_anomalies_structure(self, client, test_environment):
        """Top異常の構造確認"""
        base_dir, _ = test_environment

        response = client.get(
            "/api/v1/predictions/anomalies",
            params={"project_root": str(base_dir), "method": "iqr", "top_n": 5},
        )

        data = response.json()
        top_anomalies = data["top_anomalies"]

        for anomaly in top_anomalies:
            assert "index" in anomaly
            assert "score" in anomaly
            assert "data" in anomaly
            assert "severity" in anomaly
            assert anomaly["severity"] in ["high", "medium"]


class TestAPIErrorHandling:
    """APIエラーハンドリングテスト"""

    def test_nonexistent_project_root(self, client):
        """存在しないプロジェクトルート"""
        response = client.get(
            "/api/v1/predictions/failures",
            params={"project_root": "/nonexistent/path", "steps": 7},
        )

        # エラーまたはダミーデータで対応
        # 実装によってはダミーデータ生成で成功する
        assert response.status_code in [200, 500]

    def test_missing_required_params(self, client):
        """必須パラメータ欠如（stepsなし）"""
        # stepsはデフォルト値があるためエラーにならない
        response = client.get("/api/v1/predictions/failures")
        assert response.status_code in [200, 422]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
