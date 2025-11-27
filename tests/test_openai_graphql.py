#!/usr/bin/env python3
"""
OpenAI GraphQL API のテスト

Strawberry GraphQL APIのテスト
"""

import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.openai_cost_graphql_api import app
from src.openai_cost_tracker import OpenAICostTracker


@pytest.fixture
def client():
    """テスト用クライアント"""
    return TestClient(app)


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
                "timestamp": (base_time - timedelta(days=2)).isoformat(),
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
                "timestamp": (base_time - timedelta(days=1)).isoformat(),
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
            },
            {
                "timestamp": base_time.isoformat(),
                "model": "gpt-4o",
                "input_tokens": 1500,
                "output_tokens": 800,
                "total_tokens": 2300,
                "input_cost_usd": 0.015,
                "output_cost_usd": 0.024,
                "total_cost_usd": 0.039,
                "request_id": "req_003",
                "purpose": "テスト3",
                "project_id": "another-project"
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
    assert data["graphql"] == "/graphql"


def test_graphql_query_projects(client):
    """プロジェクト一覧クエリのテスト"""
    query = """
        query {
            projects {
                projectId
                totalRequests
                totalCostUsd
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "projects" in data["data"]
    projects = data["data"]["projects"]
    assert isinstance(projects, list)


def test_graphql_query_cost_summary(client):
    """コストサマリークエリのテスト"""
    query = """
        query {
            costSummary {
                totalRequests
                totalTokens
                totalCostUsd
                totalCostJpy
                averageCostPerRequestUsd
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "costSummary" in data["data"]
    summary = data["data"]["costSummary"]
    assert "totalRequests" in summary
    assert "totalCostUsd" in summary


def test_graphql_query_usage_records(client):
    """使用記録一覧クエリのテスト"""
    query = """
        query {
            usageRecords(limit: 10) {
                id
                timestamp
                model
                inputTokens
                outputTokens
                totalCostUsd
                requestId
                projectId
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "usageRecords" in data["data"]
    records = data["data"]["usageRecords"]
    assert isinstance(records, list)


def test_graphql_query_usage_records_with_filter(client):
    """フィルタ付き使用記録クエリのテスト"""
    query = """
        query {
            usageRecords(projectId: "test-project", limit: 5) {
                projectId
                model
                totalCostUsd
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    records = data["data"]["usageRecords"]
    assert isinstance(records, list)


def test_graphql_query_model_stats(client):
    """モデル統計クエリのテスト"""
    query = """
        query {
            modelStats {
                model
                totalRequests
                totalTokens
                totalCostUsd
                averageTokensPerRequest
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "modelStats" in data["data"]
    stats = data["data"]["modelStats"]
    assert isinstance(stats, list)


def test_graphql_query_daily_cost_trend(client):
    """日次コスト推移クエリのテスト"""
    query = """
        query {
            dailyCostTrend(days: 7) {
                date
                totalRequests
                totalCostUsd
                totalTokens
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "dailyCostTrend" in data["data"]
    trend = data["data"]["dailyCostTrend"]
    assert isinstance(trend, list)


def test_graphql_query_hourly_cost_trend(client):
    """時間別コスト推移クエリのテスト"""
    query = """
        query {
            hourlyCostTrend {
                hour
                totalRequests
                totalCostUsd
                averageCostPerRequest
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "hourlyCostTrend" in data["data"]
    trend = data["data"]["hourlyCostTrend"]
    assert isinstance(trend, list)


def test_graphql_mutation_create_usage_record(client):
    """使用記録作成ミューテーションのテスト"""
    mutation = """
        mutation {
            createUsageRecord(input: {
                model: "gpt-4o",
                inputTokens: 100,
                outputTokens: 50,
                requestId: "test_graphql_001",
                purpose: "GraphQLテスト",
                projectId: "graphql-test"
            }) {
                id
                model
                inputTokens
                outputTokens
                totalCostUsd
                requestId
                projectId
            }
        }
    """

    response = client.post("/graphql", json={"query": mutation})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "createUsageRecord" in data["data"]
    record = data["data"]["createUsageRecord"]
    assert record["model"] == "gpt-4o"
    assert record["inputTokens"] == 100
    assert record["outputTokens"] == 50
    assert record["projectId"] == "graphql-test"


def test_graphql_complex_query(client):
    """複雑なクエリのテスト（複数フィールド同時取得）"""
    query = """
        query {
            projects {
                projectId
                totalCostUsd
            }
            costSummary {
                totalRequests
                totalCostUsd
            }
            modelStats {
                model
                totalCostUsd
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "projects" in data["data"]
    assert "costSummary" in data["data"]
    assert "modelStats" in data["data"]


def test_graphql_introspection(client):
    """GraphQLスキーマイントロスペクションのテスト"""
    query = """
        query {
            __schema {
                types {
                    name
                }
            }
        }
    """

    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "__schema" in data["data"]
