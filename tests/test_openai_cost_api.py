#!/usr/bin/env python3
"""
OpenAI Cost API のテスト

FastAPI RESTful APIのテスト
"""

import os
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.openai_cost_api import app
from src.openai_cost_tracker import OpenAICostTracker


@pytest.fixture
def api_key():
    """テスト用APIキー"""
    key = "test-api-key-12345"
    os.environ["OPENAI_COST_API_KEY"] = key
    yield key
    del os.environ["OPENAI_COST_API_KEY"]


@pytest.fixture
def client(api_key):
    """テスト用クライアント"""
    return TestClient(app)


@pytest.fixture
def auth_headers(api_key):
    """認証ヘッダー"""
    return {"X-API-Key": api_key}


@pytest.fixture
def temp_tracker():
    """テスト用トラッカー"""
    with tempfile.TemporaryDirectory() as tmpdir:
        tracker = OpenAICostTracker(
            project_root=Path(tmpdir),
            project_id="test-project"
        )

        # テストデータ投入
        base_time = datetime.now()
        test_records = [
            {
                "timestamp": (base_time - timedelta(days=1)).isoformat(),
                "model": "gpt-4o",
                "input_tokens": 1000,
                "output_tokens": 500,
                "total_tokens": 1500,
                "input_cost_usd": 0.01,
                "output_cost_usd": 0.015,
                "total_cost_usd": 0.025,
                "request_id": "req_001",
                "purpose": "テスト1",
                "project_id": "test-project"
            },
            {
                "timestamp": base_time.isoformat(),
                "model": "gpt-5-pro",
                "input_tokens": 2000,
                "output_tokens": 1500,
                "total_tokens": 3500,
                "input_cost_usd": 0.12,
                "output_cost_usd": 0.12,
                "total_cost_usd": 0.24,
                "request_id": "req_002",
                "purpose": "テスト2",
                "project_id": "test-project"
            }
        ]

        with sqlite3.connect(str(tracker.db_path)) as conn:
            for record in test_records:
                conn.execute("""
                    INSERT INTO usage (
                        timestamp, model, input_tokens, output_tokens, total_tokens,
                        input_cost_usd, output_cost_usd, total_cost_usd,
                        request_id, purpose, project_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    record["timestamp"], record["model"], record["input_tokens"],
                    record["output_tokens"], record["total_tokens"],
                    record["input_cost_usd"], record["output_cost_usd"],
                    record["total_cost_usd"], record["request_id"],
                    record["purpose"], record["project_id"]
                ))
            conn.commit()

        yield tracker


def test_root_endpoint(client):
    """ルートエンドポイントのテスト"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data
    assert data["version"] == "1.2.0"


def test_health_check(client):
    """ヘルスチェックのテスト"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "database_path" in data
    assert "total_records" in data


def test_create_usage_record_without_auth(client):
    """認証なしでの使用記録作成（失敗）"""
    payload = {
        "model": "gpt-4o",
        "input_tokens": 100,
        "output_tokens": 50,
        "request_id": "test_001",
        "purpose": "テスト"
    }

    response = client.post("/usage", json=payload)
    assert response.status_code == 422  # Unprocessable Entity (Missing required header)


def test_create_usage_record_invalid_auth(client):
    """無効な認証での使用記録作成（失敗）"""
    payload = {
        "model": "gpt-4o",
        "input_tokens": 100,
        "output_tokens": 50,
        "request_id": "test_001",
        "purpose": "テスト"
    }

    headers = {"X-API-Key": "invalid-key"}
    response = client.post("/usage", json=payload, headers=headers)
    assert response.status_code == 401  # Unauthorized


def test_list_usage_records_without_auth(client):
    """認証なしでの使用記録一覧取得（失敗）"""
    response = client.get("/usage")
    assert response.status_code == 422  # Unprocessable Entity (Missing required header)


def test_list_usage_records_with_auth(client, auth_headers):
    """認証ありでの使用記録一覧取得"""
    response = client.get("/usage", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_summary_with_auth(client, auth_headers):
    """認証ありでのサマリー取得"""
    response = client.get("/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_requests" in data
    assert "total_cost_usd" in data
    assert "total_cost_jpy" in data


def test_list_projects_with_auth(client, auth_headers):
    """認証ありでのプロジェクト一覧取得"""
    response = client.get("/projects", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_model_stats_with_auth(client, auth_headers):
    """認証ありでのモデル統計取得"""
    response = client.get("/stats/models", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_list_usage_with_filters(client, auth_headers):
    """フィルタ付き使用記録一覧取得"""
    # プロジェクトIDフィルタ
    response = client.get(
        "/usage",
        params={"project_id": "test-project"},
        headers=auth_headers
    )
    assert response.status_code == 200

    # 日付範囲フィルタ
    start_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
    end_date = datetime.now().strftime("%Y-%m-%d")

    response = client.get(
        "/usage",
        params={"start_date": start_date, "end_date": end_date},
        headers=auth_headers
    )
    assert response.status_code == 200

    # モデルフィルタ
    response = client.get(
        "/usage",
        params={"model": "gpt-4o"},
        headers=auth_headers
    )
    assert response.status_code == 200


def test_api_documentation(client):
    """APIドキュメントのテスト"""
    # OpenAPI schema
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "openapi" in schema
    assert schema["info"]["title"] == "OpenAI Cost Tracking API"

    # Swagger UI
    response = client.get("/docs")
    assert response.status_code == 200

    # ReDoc
    response = client.get("/redoc")
    assert response.status_code == 200
