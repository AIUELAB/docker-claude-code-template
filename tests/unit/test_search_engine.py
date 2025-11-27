#!/usr/bin/env python3
"""
Unified Search Engine ユニットテスト

統一検索エンジンの包括的テスト
- 全文検索機能
- TF-IDF類似度検索
- フィルタリングとランキング
- 複合クエリ（AND/OR）
"""

import tempfile

import pytest

from src.unified_systems.failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
)
from src.unified_systems.search_engine import (
    QueryOperator,
    SearchQuery,
    UnifiedSearchEngine,
)


@pytest.fixture
def temp_db_path():
    """一時データベースパス"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def populated_db(temp_db_path):
    """テストデータが投入されたデータベース"""
    db = UnifiedFailureDatabase(storage_path=temp_db_path)

    # テストデータ作成
    test_data = [
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "port_conflict",
            "description": "Port 8000 already in use by serena service",
            "severity": FailureSeverity.HIGH,
            "tags": ["network", "port", "serena"],
        },
        {
            "source_system": SourceSystem.UNIFIED_MCP,
            "failure_type": "port_conflict",
            "description": "Port 8401 conflict detected for codex",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["network", "port", "codex"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "rule_violation",
            "description": "RULE_101 violated: missing type hints",
            "severity": FailureSeverity.LOW,
            "tags": ["pdca", "code_quality"],
        },
        {
            "source_system": SourceSystem.RCA_KAIZEN,
            "failure_type": "service_failure",
            "description": "Serena MCP server failed to start",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["service", "serena", "crash"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "timeout",
            "description": "API request timeout after 30 seconds",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["network", "timeout"],
        },
    ]

    for data in test_data:
        db.record_failure(**data)

    return db


@pytest.fixture
def search_engine(populated_db):
    """検索エンジンインスタンス"""
    return UnifiedSearchEngine(database=populated_db)


class TestSearchQuery:
    """SearchQueryのテストクラス"""

    def test_init_with_defaults(self):
        """デフォルト値での初期化テスト"""
        query = SearchQuery()

        assert query.text is None
        assert query.source is None
        assert query.failure_type is None
        assert query.severity is None
        assert query.resolution_status is None
        assert query.tags == []
        assert query.operator == QueryOperator.AND
        assert query.min_score == 0.0

    def test_init_with_text_query(self):
        """テキストクエリでの初期化テスト"""
        query = SearchQuery(text="port conflict")

        assert query.text == "port conflict"
        assert query.operator == QueryOperator.AND

    def test_init_with_filters(self):
        """フィルタ付き初期化テスト"""
        query = SearchQuery(
            source=SourceSystem.KAIROS,
            severity=FailureSeverity.HIGH,
            tags=["network"],
            operator=QueryOperator.OR,
            min_score=0.5,
        )

        assert query.source == SourceSystem.KAIROS
        assert query.severity == FailureSeverity.HIGH
        assert query.tags == ["network"]
        assert query.operator == QueryOperator.OR
        assert query.min_score == 0.5


class TestUnifiedSearchEngine:
    """UnifiedSearchEngineのテストクラス"""

    def test_init_builds_index(self, search_engine):
        """初期化時のインデックス構築テスト"""
        assert search_engine is not None
        assert len(search_engine._corpus_ids) == 5
        assert len(search_engine._corpus_texts) == 5
        assert search_engine._tfidf_matrix is not None

    def test_text_search_simple(self, search_engine):
        """シンプルなテキスト検索テスト"""
        query = SearchQuery(text="port")
        results = search_engine.search(query)

        # "port"を含む結果が2件
        assert len(results) >= 2
        assert all("port" in r.entry.description.lower() for r in results[:2])

    def test_text_search_specific_term(self, search_engine):
        """特定用語での検索テスト"""
        query = SearchQuery(text="serena")
        results = search_engine.search(query)

        # "serena"を含む結果
        assert len(results) >= 2
        assert any("serena" in r.entry.description.lower() for r in results)

    def test_filter_by_source(self, search_engine):
        """ソースフィルタテスト"""
        query = SearchQuery(source=SourceSystem.KAIROS)
        results = search_engine.search(query)

        assert len(results) >= 2
        assert all(r.entry.source == SourceSystem.KAIROS for r in results)

    def test_filter_by_severity(self, search_engine):
        """重要度フィルタテスト"""
        query = SearchQuery(severity=FailureSeverity.HIGH)
        results = search_engine.search(query)

        assert len(results) >= 1
        assert all(r.entry.severity == FailureSeverity.HIGH for r in results)

    def test_filter_by_failure_type(self, search_engine):
        """失敗タイプフィルタテスト"""
        query = SearchQuery(failure_type="port_conflict")
        results = search_engine.search(query)

        assert len(results) == 2
        assert all(r.entry.failure_type == "port_conflict" for r in results)

    def test_filter_by_tags(self, search_engine):
        """タグフィルタテスト"""
        query = SearchQuery(tags=["network"])
        results = search_engine.search(query)

        assert len(results) >= 3
        assert all("network" in r.entry.tags for r in results)

    def test_combined_filters_and(self, search_engine):
        """AND条件での複合フィルタテスト"""
        query = SearchQuery(
            failure_type="port_conflict",
            severity=FailureSeverity.HIGH,
            operator=QueryOperator.AND,
        )
        results = search_engine.search(query)

        assert len(results) == 1
        assert results[0].entry.failure_type == "port_conflict"
        assert results[0].entry.severity == FailureSeverity.HIGH

    def test_text_and_filter_combined(self, search_engine):
        """テキスト検索とフィルタの組み合わせテスト"""
        query = SearchQuery(
            text="port",
            source=SourceSystem.KAIROS,
        )
        results = search_engine.search(query)

        assert len(results) >= 1
        assert results[0].entry.source == SourceSystem.KAIROS
        assert "port" in results[0].entry.description.lower()

    def test_min_score_filter(self, search_engine):
        """最小スコアフィルタテスト"""
        query = SearchQuery(
            text="port conflict",
            min_score=0.3,
        )
        results = search_engine.search(query)

        # スコアが0.3以上の結果のみ
        assert all(r.score >= 0.3 for r in results)
