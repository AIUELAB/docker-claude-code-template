#!/usr/bin/env python3
"""
Search Engine Integration Tests

クロスシステム検索エンジンの統合テスト
"""

import shutil
import tempfile
from pathlib import Path

import pytest

from src.unified_systems import FailureSeverity, SourceSystem, get_database
from src.unified_systems.search_engine import (
    QueryOperator,
    SearchQuery,
    UnifiedSearchEngine,
)


@pytest.fixture
def search_engine_with_data():
    """テストデータを含む検索エンジン"""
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
            "description": "Port 8000 is already in use by another service",
            "severity": FailureSeverity.HIGH,
            "tags": ["port", "network", "deploy"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "port_conflict",
            "description": "Port 8080 is already in use",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["port", "network"],
        },
        {
            "source_system": SourceSystem.RCA_KAIZEN,
            "failure_type": "service_failure",
            "description": "Serena MCP server failed to start",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["service", "mcp", "startup"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "rule_violation",
            "description": "API not used - direct implementation detected",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["quality", "api", "code"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "build_error",
            "description": "Docker build failed due to syntax error in Dockerfile",
            "severity": FailureSeverity.HIGH,
            "tags": ["build", "docker", "deploy"],
        },
    ]

    for failure in test_failures:
        database.record_failure(**failure)

    # 検索エンジン作成
    search_engine = UnifiedSearchEngine(database)

    yield search_engine

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_basic_text_search(search_engine_with_data):
    """基本的なテキスト検索"""
    engine = search_engine_with_data

    # "port" で検索
    query = SearchQuery(text="port")
    results = engine.search(query)

    assert len(results) >= 2
    assert all("port" in r.entry.description.lower() for r in results)


def test_search_with_source_filter(search_engine_with_data):
    """ソースフィルタ付き検索"""
    engine = search_engine_with_data

    # KAIROS のみ
    query = SearchQuery(source=SourceSystem.KAIROS)
    results = engine.search(query)

    assert len(results) == 3
    assert all(r.entry.source == SourceSystem.KAIROS for r in results)


def test_search_with_failure_type_filter(search_engine_with_data):
    """失敗タイプフィルタ付き検索"""
    engine = search_engine_with_data

    # port_conflict のみ
    query = SearchQuery(failure_type="port_conflict")
    results = engine.search(query)

    assert len(results) == 2
    assert all(r.entry.failure_type == "port_conflict" for r in results)


def test_search_with_tags_filter(search_engine_with_data):
    """タグフィルタ付き検索"""
    engine = search_engine_with_data

    # "network" タグ
    query = SearchQuery(tags=["network"])
    results = engine.search(query)

    assert len(results) == 2
    assert all("network" in r.entry.tags for r in results)


def test_search_with_severity_filter(search_engine_with_data):
    """重要度フィルタ付き検索"""
    engine = search_engine_with_data

    # HIGH のみ
    query = SearchQuery(severity=FailureSeverity.HIGH)
    results = engine.search(query)

    assert len(results) == 2
    assert all(r.entry.severity == FailureSeverity.HIGH for r in results)


def test_search_with_multiple_filters(search_engine_with_data):
    """複数フィルタの組み合わせ"""
    engine = search_engine_with_data

    # KAIROS + port_conflict
    query = SearchQuery(
        source=SourceSystem.KAIROS,
        failure_type="port_conflict"
    )
    results = engine.search(query)

    assert len(results) == 2
    assert all(r.entry.source == SourceSystem.KAIROS for r in results)
    assert all(r.entry.failure_type == "port_conflict" for r in results)


def test_search_and_operator(search_engine_with_data):
    """AND演算子での検索"""
    engine = search_engine_with_data

    # "port" AND "8000"
    query = SearchQuery(
        text="port 8000",
        operator=QueryOperator.AND
    )
    results = engine.search(query)

    assert len(results) >= 1
    # Both keywords must be present
    for result in results:
        text = result.entry.description.lower()
        assert "port" in text
        assert "8000" in text


def test_search_or_operator(search_engine_with_data):
    """OR演算子での検索"""
    engine = search_engine_with_data

    # "port" OR "service"
    query = SearchQuery(
        text="port service",
        operator=QueryOperator.OR
    )
    results = engine.search(query)

    # Should find port_conflict AND service_failure
    assert len(results) >= 3


def test_search_with_min_score(search_engine_with_data):
    """最小スコアフィルタ付き検索"""
    engine = search_engine_with_data

    query = SearchQuery(
        text="port",
        min_score=0.3
    )
    results = engine.search(query)

    # すべての結果がmin_score以上
    assert all(r.score >= 0.3 for r in results)


def test_search_result_scoring(search_engine_with_data):
    """検索結果のスコアリング"""
    engine = search_engine_with_data

    query = SearchQuery(text="port network")
    results = engine.search(query)

    # スコアは降順にソートされている
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)

    # スコアは0.0-1.0の範囲
    assert all(0.0 <= score <= 1.0 for score in scores)


def test_search_result_highlights(search_engine_with_data):
    """検索結果のハイライト"""
    engine = search_engine_with_data

    query = SearchQuery(text="port")
    results = engine.search(query, limit=1)

    assert len(results) > 0
    result = results[0]

    # ハイライトが存在
    assert "text" in result.highlights
    # キーワードがハイライトされている
    assert "**port**" in result.highlights["text"].lower()


def test_find_similar(search_engine_with_data):
    """類似失敗検索"""
    engine = search_engine_with_data

    # まず "port_conflict" の失敗を取得
    query = SearchQuery(failure_type="port_conflict")
    results = engine.search(query, limit=1)

    assert len(results) > 0
    base_failure_id = results[0].entry.id

    # 類似失敗を検索
    similar = engine.find_similar(base_failure_id, top_n=3)

    # 類似失敗が見つかる（自分自身を除く）
    assert len(similar) > 0

    # 類似度スコアは降順
    scores = [r.score for r in similar]
    assert scores == sorted(scores, reverse=True)

    # 最も類似しているのは同じfailure_typeの可能性が高い
    if similar:
        assert similar[0].entry.failure_type == "port_conflict"


def test_search_by_keywords(search_engine_with_data):
    """キーワード検索"""
    engine = search_engine_with_data

    # OR検索
    results = engine.search_by_keywords(
        keywords=["port", "service"],
        operator=QueryOperator.OR
    )

    assert len(results) >= 3


def test_search_by_context(search_engine_with_data):
    """コンテキスト検索"""
    engine = search_engine_with_data

    # まずコンテキスト付きの失敗を追加
    database = engine.database
    database.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="test_failure",
        description="Test failure with context",
        severity=FailureSeverity.LOW,
        context={"environment": "production", "server": "web-01"},
    )

    # インデックス再構築
    engine.rebuild_index()

    # コンテキストで検索
    results = engine.search_by_context(
        context_key="environment",
        context_value="production"
    )

    assert len(results) == 1
    assert results[0].entry.context["environment"] == "production"


def test_get_search_suggestions(search_engine_with_data):
    """検索候補取得"""
    engine = search_engine_with_data

    # "port" の候補
    suggestions = engine.get_search_suggestions("port")

    # "port_conflict" が候補に含まれる
    assert "port_conflict" in suggestions


def test_rebuild_index(search_engine_with_data):
    """インデックス再構築"""
    engine = search_engine_with_data

    # 新しい失敗を追加
    database = engine.database
    database.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="new_failure_type",
        description="This is a new failure for testing index rebuild",
        severity=FailureSeverity.LOW,
    )

    # インデックス再構築
    engine.rebuild_index()

    # 新しい失敗が検索できる
    query = SearchQuery(text="new failure")
    results = engine.search(query)

    assert len(results) >= 1
    assert any("new failure" in r.entry.description.lower() for r in results)


def test_empty_search_query(search_engine_with_data):
    """空のクエリ"""
    engine = search_engine_with_data

    # テキストなし、フィルタなし
    query = SearchQuery()
    results = engine.search(query)

    # すべての失敗が返される
    assert len(results) == 5


def test_no_results_search(search_engine_with_data):
    """結果が見つからない検索"""
    engine = search_engine_with_data

    # 存在しないキーワード
    query = SearchQuery(text="nonexistent_keyword_xyz")
    results = engine.search(query)

    assert len(results) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
