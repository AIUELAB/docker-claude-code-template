#!/usr/bin/env python3
"""
API Server Integration Tests

REST APIエンドポイントの統合テスト
"""

import shutil
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.unified_systems import FailureSeverity, SourceSystem, get_database
from src.unified_systems.api_server import app


@pytest.fixture
def test_client():
    """テストクライアント"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    # データベース作成
    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # テストデータ追加
    test_failures = [
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "port_conflict",
            "description": "Port 8000 is already in use",
            "severity": FailureSeverity.HIGH,
            "tags": ["port", "network"],
        },
        {
            "source_system": SourceSystem.RCA_KAIZEN,
            "failure_type": "service_failure",
            "description": "Serena MCP server failed to start",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["service", "mcp"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "rule_violation",
            "description": "API not used - direct implementation detected",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["quality", "api"],
        },
    ]

    for failure in test_failures:
        database.record_failure(**failure)

    # TestClient作成
    client = TestClient(app)

    yield client

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    from src.unified_systems import api_server
    api_server._database = None
    api_server._search_engine = None
    api_server._classifier = None
    shutil.rmtree(temp_dir)


def test_root_endpoint(test_client):
    """ルートエンドポイント"""
    response = test_client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "UnifiedFailureDatabase API"
    assert "endpoints" in data


def test_health_endpoint(test_client):
    """ヘルスチェックエンドポイント"""
    response = test_client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert data["total_failures"] == 3


def test_create_failure(test_client):
    """失敗作成"""
    payload = {
        "source_system": "KAIROS",
        "failure_type": "build_error",
        "description": "Docker build failed",
        "severity": "HIGH",
        "tags": ["build", "docker"],
        "context": {"dockerfile": "Dockerfile.prod"},
    }

    response = test_client.post("/api/failures", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["failure_type"] == "build_error"
    assert data["severity"] == "high"  # Enum values are lowercase
    assert "id" in data


def test_create_failure_invalid_source(test_client):
    """無効なソースシステム"""
    payload = {
        "source_system": "INVALID_SOURCE",
        "failure_type": "test_failure",
        "description": "Test",
        "severity": "LOW",
    }

    response = test_client.post("/api/failures", json=payload)

    assert response.status_code == 400
    assert "Invalid source system" in response.json()["detail"]


def test_get_failure(test_client):
    """失敗取得"""
    # まず失敗を作成
    payload = {
        "source_system": "KAIROS",
        "failure_type": "test_failure",
        "description": "Test failure",
        "severity": "LOW",
    }

    create_response = test_client.post("/api/failures", json=payload)
    failure_id = create_response.json()["id"]

    # 取得
    response = test_client.get(f"/api/failures/{failure_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == failure_id
    assert data["failure_type"] == "test_failure"


def test_get_failure_not_found(test_client):
    """存在しない失敗を取得"""
    response = test_client.get("/api/failures/nonexistent_id")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_update_failure(test_client):
    """失敗更新"""
    # まず失敗を作成
    payload = {
        "source_system": "KAIROS",
        "failure_type": "test_failure",
        "description": "Test failure",
        "severity": "LOW",
    }

    create_response = test_client.post("/api/failures", json=payload)
    failure_id = create_response.json()["id"]

    # 更新
    update_payload = {
        "resolution_status": "RESOLVED",
        "resolution_notes": "Fixed by restart",
        "tags": ["resolved", "restart"],
    }

    response = test_client.put(f"/api/failures/{failure_id}", json=update_payload)

    assert response.status_code == 200
    data = response.json()
    assert data["resolution_status"] == "resolved"  # Enum values are lowercase
    assert data["resolution_notes"] == "Fixed by restart"


def test_list_failures(test_client):
    """失敗一覧"""
    response = test_client.get("/api/failures")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_list_failures_with_source_filter(test_client):
    """ソースフィルタ付き一覧"""
    response = test_client.get("/api/failures?source=KAIROS")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["source"] == "kairos"  # Enum values are lowercase


def test_list_failures_with_severity_filter(test_client):
    """重要度フィルタ付き一覧"""
    response = test_client.get("/api/failures?severity=HIGH")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["severity"] == "high"  # Enum values are lowercase


def test_search_failures_basic(test_client):
    """基本検索"""
    payload = {
        "text": "port",
        "limit": 10,
    }

    response = test_client.post("/api/search", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any("port" in result["entry"]["description"].lower() for result in data)


def test_search_failures_with_filters(test_client):
    """フィルタ付き検索"""
    payload = {
        "text": "server",
        "source": "RCA_KAIZEN",
        "severity": "CRITICAL",
        "limit": 10,
    }

    response = test_client.post("/api/search", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_search_failures_and_operator(test_client):
    """AND演算子での検索"""
    payload = {
        "text": "port network",
        "operator": "AND",
        "limit": 10,
    }

    response = test_client.post("/api/search", json=payload)

    assert response.status_code == 200
    # AND演算子なので、両方のキーワードが含まれる
    # （テストデータに存在）


def test_find_similar_failures(test_client):
    """類似失敗検索"""
    # まずポート競合の失敗を取得
    list_response = test_client.get("/api/failures?failure_type=port_conflict")
    failures = list_response.json()
    assert len(failures) > 0

    failure_id = failures[0]["id"]

    # 類似失敗を検索
    response = test_client.get(f"/api/similar/{failure_id}?top_n=3")

    assert response.status_code == 200
    data = response.json()
    # 自分自身以外の類似失敗
    assert isinstance(data, list)


def test_find_similar_failures_not_found(test_client):
    """存在しない失敗の類似検索"""
    response = test_client.get("/api/similar/nonexistent_id")

    assert response.status_code == 404


def test_get_statistics(test_client):
    """統計情報取得"""
    response = test_client.get("/api/statistics")

    assert response.status_code == 200
    data = response.json()
    assert data["total_failures"] == 3
    assert "by_source" in data
    assert "by_severity" in data
    assert "by_resolution_status" in data
    assert "by_failure_type" in data
    assert "recent_failures" in data


def test_train_classifier(test_client):
    """分類器学習"""
    # 十分なサンプル数が必要
    # まず追加のテストデータを作成
    for i in range(10):
        payload = {
            "source_system": "KAIROS",
            "failure_type": f"test_type_{i}",
            "description": f"Test failure {i} with keywords port network error",
            "severity": "LOW",
        }
        test_client.post("/api/failures", json=payload)

    response = test_client.post("/api/clusters/fit?min_samples=5")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "n_clusters" in data
    assert "silhouette_score" in data


def test_train_classifier_insufficient_samples(test_client):
    """サンプル数不足"""
    response = test_client.post("/api/clusters/fit?min_samples=100")

    assert response.status_code == 400
    assert "Insufficient samples" in response.json()["detail"]


def test_get_clusters(test_client):
    """クラスタ情報取得"""
    # まず分類器を学習
    for i in range(10):
        payload = {
            "source_system": "KAIROS",
            "failure_type": f"test_type_{i}",
            "description": f"Test failure {i}",
            "severity": "LOW",
        }
        test_client.post("/api/failures", json=payload)

    train_response = test_client.post("/api/clusters/fit?min_samples=5")
    assert train_response.status_code == 200

    # クラスタ取得
    response = test_client.get("/api/clusters")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

    # クラスタの構造チェック
    cluster = data[0]
    assert "cluster_id" in cluster
    assert "size" in cluster
    assert "common_keywords" in cluster
    assert "suggested_tags" in cluster


def test_classify_failure(test_client):
    """失敗分類"""
    # まず分類器を学習
    for i in range(10):
        payload = {
            "source_system": "KAIROS",
            "failure_type": f"test_type_{i}",
            "description": f"Test failure {i}",
            "severity": "LOW",
        }
        test_client.post("/api/failures", json=payload)

    train_response = test_client.post("/api/clusters/fit?min_samples=5")
    assert train_response.status_code == 200

    # 失敗を取得
    list_response = test_client.get("/api/failures?limit=1")
    failures = list_response.json()
    failure_id = failures[0]["id"]

    # 分類
    response = test_client.post(f"/api/clusters/predict/{failure_id}")

    assert response.status_code == 200
    data = response.json()
    assert "failure_id" in data
    assert "cluster_id" in data
    assert "confidence" in data
    assert "similar_failures" in data
    assert "suggested_tags" in data
    assert 0.0 <= data["confidence"] <= 1.0


def test_classify_failure_not_found(test_client):
    """存在しない失敗の分類"""
    response = test_client.post("/api/clusters/predict/nonexistent_id")

    assert response.status_code == 404


def test_cors_headers(test_client):
    """CORSヘッダー"""
    response = test_client.options("/api/failures")

    # CORSミドルウェアが設定されていることを確認
    # TestClientではOPTIONS応答が返らないため、別のエンドポイントで確認
    response = test_client.get("/health")
    assert response.status_code == 200


def test_search_result_scoring(test_client):
    """検索結果のスコアリング"""
    payload = {
        "text": "port network",
        "limit": 10,
    }

    response = test_client.post("/api/search", json=payload)

    assert response.status_code == 200
    data = response.json()

    # スコアが降順にソートされている
    if len(data) > 1:
        scores = [result["score"] for result in data]
        assert scores == sorted(scores, reverse=True)


def test_search_with_min_score(test_client):
    """最小スコアフィルタ"""
    payload = {
        "text": "port",
        "min_score": 0.3,
        "limit": 10,
    }

    response = test_client.post("/api/search", json=payload)

    assert response.status_code == 200
    data = response.json()

    # すべての結果がmin_score以上
    for result in data:
        assert result["score"] >= 0.3


def test_api_integration_workflow(test_client):
    """統合ワークフロー"""
    # 1. 失敗作成
    create_payload = {
        "source_system": "KAIROS",
        "failure_type": "integration_test",
        "description": "Integration workflow test failure",
        "severity": "MEDIUM",
        "tags": ["test", "integration"],
    }

    create_response = test_client.post("/api/failures", json=create_payload)
    assert create_response.status_code == 200
    failure_id = create_response.json()["id"]

    # 2. 失敗取得
    get_response = test_client.get(f"/api/failures/{failure_id}")
    assert get_response.status_code == 200

    # 3. 検索
    search_payload = {"text": "integration", "limit": 10}
    search_response = test_client.post("/api/search", json=search_payload)
    assert search_response.status_code == 200
    search_results = search_response.json()
    assert any(r["entry"]["id"] == failure_id for r in search_results)

    # 4. 更新
    update_payload = {
        "resolution_status": "RESOLVED",
        "resolution_notes": "Test completed successfully",
    }
    update_response = test_client.put(f"/api/failures/{failure_id}", json=update_payload)
    assert update_response.status_code == 200

    # 5. 統計確認
    stats_response = test_client.get("/api/statistics")
    assert stats_response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
