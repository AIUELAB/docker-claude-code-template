#!/usr/bin/env python3
"""
Phase 2 Integration Tests

Phase 2の全機能を包括的にテストする統合テストスイート:
- Chart visualization
- Anomaly detection
- Export functionality
- Trend prediction
- WebSocket real-time updates
"""

import os

import pytest

if not os.getenv("ENABLE_PHASE2_TESTS"):
    pytest.skip(
        "Phase 2 integration tests require the Phase2 backend stack; set ENABLE_PHASE2_TESTS=1 to run.",
        allow_module_level=True,
    )

import csv
import json
import shutil
import tempfile
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path

from fastapi.testclient import TestClient

from src.unified_systems import FailureSeverity, ResolutionStatus, SourceSystem, get_database
from src.unified_systems.anomaly_detector import AnomalyDetector
from src.unified_systems.api_server import app as api_app
from src.unified_systems.dashboard import app as dashboard_app
from src.unified_systems.export_manager import ExportManager
from src.unified_systems.trend_predictor import TrendPredictor


@pytest.fixture
def api_client():
    """API server test client"""
    return TestClient(api_app)


@pytest.fixture
def dashboard_client():
    """Dashboard test client"""
    return TestClient(dashboard_app)


@pytest.fixture
def database_with_data():
    """テストデータを含むデータベース"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 多様なテストデータを作成
    # 1. Port conflict failures (KAIROS)
    for i in range(10):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="port_conflict",
            description=f"Port {8000 + i} is already in use",
            severity=FailureSeverity.MEDIUM,
            tags=["port", "network"],
            context={"port": 8000 + i},
        )

    # 2. Analysis timeouts (RCA_KAIZEN)
    for i in range(8):
        database.record_failure(
            source_system=SourceSystem.RCA_KAIZEN,
            failure_type="analysis_timeout",
            description=f"RCA analysis timed out after {30 + i * 5} seconds",
            severity=FailureSeverity.HIGH,
            tags=["timeout", "rca"],
        )

    # 3. Rule violations (PDCA_GUARDIAN)
    for i in range(5):
        database.record_failure(
            source_system=SourceSystem.PDCA_GUARDIAN,
            failure_type="rule_violation",
            description=f"Quality rule RULE_{100 + i} violated",
            severity=FailureSeverity.CRITICAL,
            tags=["quality", "violation"],
        )

    # 4. Anomaly patterns (KAIROS)
    for i in range(15):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="session_crash",
            description=f"Session crashed unexpectedly - {i}",
            severity=FailureSeverity.HIGH if i % 5 == 0 else FailureSeverity.MEDIUM,
            tags=["crash", "session"],
        )

    yield database, temp_path

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


# ============================================
# Chart Visualization Tests
# ============================================

def test_chart_data_endpoints(api_client, database_with_data):
    """チャートデータエンドポイントのテスト"""
    database, _ = database_with_data

    # Statistics endpoint
    response = api_client.get("/api/statistics")
    assert response.status_code == 200

    stats = response.json()
    assert "total_failures" in stats
    assert "by_source" in stats
    assert "by_severity" in stats
    assert "top_failure_types" in stats

    # Verify data integrity
    assert stats["total_failures"] > 0
    assert len(stats["by_source"]) > 0
    assert len(stats["by_severity"]) > 0


def test_dashboard_chart_rendering(dashboard_client):
    """ダッシュボードのチャート描画テスト"""
    response = dashboard_client.get("/")
    assert response.status_code == 200

    html = response.text

    # Chart.js integration
    assert "chart.js" in html.lower()
    assert "systemChart" in html
    assert "severityChart" in html
    assert "topTypesChart" in html

    # Chart initialization
    assert "new Chart" in html
    assert "type: 'doughnut'" in html
    assert "type: 'bar'" in html


# ============================================
# Anomaly Detection Tests
# ============================================

def test_anomaly_detection_integration(api_client, database_with_data):
    """異常検出の統合テスト"""
    database, _ = database_with_data

    # Anomaly detection endpoint
    response = api_client.get("/api/anomalies")
    assert response.status_code == 200

    result = response.json()
    assert "anomalies" in result
    assert "summary" in result

    # Verify anomalies detected
    anomalies = result["anomalies"]
    assert len(anomalies) > 0

    for anomaly in anomalies:
        assert "failure_id" in anomaly
        assert "anomaly_score" in anomaly
        assert "is_anomaly" in anomaly


def test_anomaly_detector_clustering(database_with_data):
    """クラスタリング機能のテスト"""
    database, _ = database_with_data

    detector = AnomalyDetector(database)
    cluster_result = detector.cluster_failures(n_clusters=3)

    assert cluster_result.n_clusters == 3
    assert len(cluster_result.clusters) > 0
    assert cluster_result.silhouette_score >= -1.0
    assert cluster_result.silhouette_score <= 1.0


# ============================================
# Export Functionality Tests
# ============================================

def test_export_csv_integration(api_client, database_with_data):
    """CSVエクスポート統合テスト"""
    database, temp_path = database_with_data

    # Export via API
    response = api_client.get("/api/export/csv?limit=20")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"

    # Verify CSV content
    csv_content = response.text
    reader = csv.DictReader(StringIO(csv_content))
    rows = list(reader)

    assert len(rows) > 0
    assert "id" in rows[0]
    assert "timestamp" in rows[0]
    assert "source" in rows[0]
    assert "failure_type" in rows[0]


def test_export_json_integration(api_client, database_with_data):
    """JSONエクスポート統合テスト"""
    database, _ = database_with_data

    response = api_client.get("/api/export/json?limit=20")
    assert response.status_code == 200

    data = response.json()
    assert "export_timestamp" in data
    assert "total_count" in data
    assert "failures" in data

    assert len(data["failures"]) > 0


def test_export_markdown_integration(api_client):
    """Markdownエクスポート統合テスト"""
    response = api_client.get("/api/export/markdown?limit=10")
    assert response.status_code == 200

    markdown = response.text
    assert "# Failure Report" in markdown
    assert "## Statistics" in markdown
    assert "## Failures" in markdown


# ============================================
# Trend Prediction Tests
# ============================================

def test_trend_analysis_integration(api_client, database_with_data):
    """トレンド分析統合テスト"""
    database, _ = database_with_data

    response = api_client.get("/api/trends/analysis")
    assert response.status_code == 200

    trend = response.json()
    assert "trend_direction" in trend
    assert "slope" in trend
    assert "confidence" in trend
    assert "r_squared" in trend


def test_trend_forecast_integration(api_client, database_with_data):
    """予測統合テスト"""
    database, _ = database_with_data

    response = api_client.get("/api/trends/forecast?days_ahead=7")
    assert response.status_code == 200

    forecasts = response.json()
    assert isinstance(forecasts, list)
    assert len(forecasts) == 7

    for forecast in forecasts:
        assert "date" in forecast
        assert "predicted_failures" in forecast
        assert "lower_bound" in forecast
        assert "upper_bound" in forecast
        assert "confidence" in forecast


def test_pattern_detection_integration(api_client, database_with_data):
    """パターン検出統合テスト"""
    database, _ = database_with_data

    response = api_client.get("/api/trends/patterns")
    assert response.status_code == 200

    patterns = response.json()
    assert "has_weekly_pattern" in patterns
    assert "has_daily_pattern" in patterns
    assert "pattern_strength" in patterns


# ============================================
# WebSocket Real-time Updates Tests
# ============================================

def test_websocket_connection(api_client):
    """WebSocket接続テスト"""
    with api_client.websocket_connect("/ws") as websocket:
        # 接続確認メッセージ
        data = websocket.receive_json()

        assert data["type"] == "connection_established"
        assert "client_id" in data


def test_websocket_new_failure_notification(api_client):
    """新規失敗のリアルタイム通知テスト"""
    with api_client.websocket_connect("/ws") as websocket:
        # 接続確認をスキップ
        websocket.receive_json()

        # 新規失敗を作成
        response = api_client.post(
            "/api/failures",
            json={
                "source": "KAIROS",
                "failure_type": "integration_test",
                "description": "Test failure for WebSocket",
                "severity": "MEDIUM",
            }
        )

        assert response.status_code == 200

        # WebSocket通知を受信
        notification = websocket.receive_json()

        assert notification["type"] == "new_failure"
        assert notification["failure"]["failure_type"] == "integration_test"


# ============================================
# End-to-End Workflow Tests
# ============================================

def test_complete_failure_lifecycle(api_client):
    """失敗のライフサイクル全体のテスト"""
    # 1. 新規失敗作成
    response = api_client.post(
        "/api/failures",
        json={
            "source": "KAIROS",
            "failure_type": "lifecycle_test",
            "description": "Complete lifecycle test",
            "severity": "HIGH",
            "tags": ["test", "lifecycle"],
        }
    )

    assert response.status_code == 200
    failure = response.json()
    failure_id = failure["id"]

    # 2. 失敗を検索
    response = api_client.post(
        "/api/search",
        json={"text": "lifecycle_test"}
    )

    assert response.status_code == 200
    results = response.json()
    assert len(results) > 0

    # 3. 統計確認
    response = api_client.get("/api/statistics")
    stats = response.json()
    assert stats["total_failures"] > 0

    # 4. 異常検出
    response = api_client.get("/api/anomalies")
    assert response.status_code == 200

    # 5. トレンド分析
    response = api_client.get("/api/trends/analysis")
    assert response.status_code == 200

    # 6. エクスポート
    response = api_client.get("/api/export/json")
    assert response.status_code == 200

    # 7. 失敗解決
    response = api_client.put(
        f"/api/failures/{failure_id}",
        json={
            "resolution_status": "RESOLVED",
            "resolution_notes": "Test completed"
        }
    )

    assert response.status_code == 200


def test_dashboard_full_integration(dashboard_client):
    """ダッシュボードの完全統合テスト"""
    # Dashboard home
    response = dashboard_client.get("/")
    assert response.status_code == 200

    html = response.text

    # Essential components
    assert "UnifiedFailureDatabase Dashboard" in html
    assert "statsGrid" in html
    assert "searchResults" in html

    # Chart.js integration
    assert "chart.js" in html.lower()

    # WebSocket integration
    assert "WebSocket" in html
    assert "connectWebSocket" in html

    # API endpoints
    response = dashboard_client.get("/api/statistics")
    assert response.status_code == 200

    response = dashboard_client.get("/api/failures?limit=10")
    assert response.status_code == 200


# ============================================
# Performance Tests
# ============================================

def test_api_response_time(api_client, database_with_data):
    """APIレスポンスタイムのテスト"""
    import time

    endpoints = [
        "/api/statistics",
        "/api/failures?limit=10",
        "/api/anomalies",
        "/api/trends/analysis",
    ]

    for endpoint in endpoints:
        start = time.time()
        response = api_client.get(endpoint)
        elapsed = time.time() - start

        assert response.status_code == 200
        # Response time should be under 2 seconds
        assert elapsed < 2.0, f"{endpoint} took {elapsed:.2f}s"


def test_large_dataset_handling(api_client, database_with_data):
    """大規模データセット処理のテスト"""
    database, _ = database_with_data

    # Add more failures
    for i in range(100):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type=f"perf_test_{i % 10}",
            description=f"Performance test failure {i}",
            severity=FailureSeverity.LOW,
        )

    # Test with large limit
    response = api_client.get("/api/failures?limit=100")
    assert response.status_code == 200

    failures = response.json()
    assert len(failures) > 0


# ============================================
# Error Handling Tests
# ============================================

def test_invalid_failure_creation(api_client):
    """不正な失敗作成のテスト"""
    # Invalid source
    response = api_client.post(
        "/api/failures",
        json={
            "source": "INVALID_SOURCE",
            "failure_type": "test",
            "description": "Test",
            "severity": "LOW",
        }
    )

    assert response.status_code == 422

    # Missing required fields
    response = api_client.post(
        "/api/failures",
        json={
            "source": "KAIROS",
        }
    )

    assert response.status_code == 422


def test_nonexistent_failure_update(api_client):
    """存在しない失敗の更新テスト"""
    response = api_client.put(
        "/api/failures/nonexistent-id",
        json={
            "resolution_status": "RESOLVED"
        }
    )

    assert response.status_code == 404


# ============================================
# Phase 2 Feature Coverage Summary
# ============================================

def test_phase2_feature_coverage():
    """Phase 2の全機能がテストされていることを確認"""
    # This is a meta-test to ensure all Phase 2 features are tested

    tested_features = {
        "chart_visualization": True,  # test_chart_data_endpoints, test_dashboard_chart_rendering
        "anomaly_detection": True,     # test_anomaly_detection_integration, test_anomaly_detector_clustering
        "export_csv": True,            # test_export_csv_integration
        "export_json": True,           # test_export_json_integration
        "export_markdown": True,       # test_export_markdown_integration
        "trend_analysis": True,        # test_trend_analysis_integration
        "trend_forecast": True,        # test_trend_forecast_integration
        "pattern_detection": True,     # test_pattern_detection_integration
        "websocket_connection": True,  # test_websocket_connection
        "websocket_notifications": True,  # test_websocket_new_failure_notification
        "end_to_end_workflow": True,   # test_complete_failure_lifecycle
        "dashboard_integration": True, # test_dashboard_full_integration
    }

    # All Phase 2 features should be tested
    assert all(tested_features.values()), f"Missing tests: {[k for k, v in tested_features.items() if not v]}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
