#!/usr/bin/env python3
"""
ML Classifier Test Suite

ML-based failure pattern classifierのテスト
"""

import tempfile
from pathlib import Path

import numpy as np
import pytest

from src.unified_systems.failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
)
from src.unified_systems.ml_classifier import (
    ClassificationResult,
    FailureCluster,
    FailurePatternClassifier,
)


@pytest.fixture
def temp_db_path():
    """一時DBパス"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_db(temp_db_path):
    """サンプルデータが投入されたデータベース"""
    db = UnifiedFailureDatabase(storage_path=temp_db_path)

    # テストデータ（15件 - min_samples=10を超える）
    test_data = [
        # クラスタ1: ポート関連（5件）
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
            "description": "Port 8765 occupied by codex server",
            "severity": FailureSeverity.HIGH,
            "tags": ["network", "port", "codex"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "port_unavailable",
            "description": "Cannot bind to port 9000",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["network", "port", "bind"],
        },
        {
            "source_system": SourceSystem.UNIFIED_MCP,
            "failure_type": "port_conflict",
            "description": "Port 8001 already in use",
            "severity": FailureSeverity.HIGH,
            "tags": ["network", "port"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "port_timeout",
            "description": "Timeout connecting to port 8888",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["network", "port", "timeout"],
        },
        # クラスタ2: メモリ関連（5件）
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "memory_leak",
            "description": "Memory usage exceeded 90% threshold",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["memory", "resource", "threshold"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "out_of_memory",
            "description": "Process killed due to OOM",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["memory", "oom", "crash"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "memory_leak",
            "description": "Gradual memory leak detected in worker process",
            "severity": FailureSeverity.HIGH,
            "tags": ["memory", "leak", "worker"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "memory_warning",
            "description": "High memory consumption warning",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["memory", "warning"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "memory_allocation",
            "description": "Failed to allocate memory buffer",
            "severity": FailureSeverity.HIGH,
            "tags": ["memory", "allocation"],
        },
        # クラスタ3: ファイル関連（5件）
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "file_not_found",
            "description": "Configuration file config.yaml not found",
            "severity": FailureSeverity.HIGH,
            "tags": ["file", "config", "missing"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "permission_denied",
            "description": "Cannot read file /var/log/app.log - permission denied",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["file", "permission", "log"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "file_corrupted",
            "description": "Database file corrupted or invalid format",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["file", "database", "corrupted"],
        },
        {
            "source_system": SourceSystem.KAIROS,
            "failure_type": "file_lock",
            "description": "File lock timeout on data.json",
            "severity": FailureSeverity.MEDIUM,
            "tags": ["file", "lock", "timeout"],
        },
        {
            "source_system": SourceSystem.PDCA_GUARDIAN,
            "failure_type": "disk_full",
            "description": "Disk full - cannot write to /tmp/output.txt",
            "severity": FailureSeverity.CRITICAL,
            "tags": ["file", "disk", "full"],
        },
    ]

    for data in test_data:
        db.record_failure(**data)

    return db


@pytest.fixture
def classifier(sample_db):
    """初期化済みクラス分類器"""
    return FailurePatternClassifier(
        database=sample_db,
        n_clusters=3,  # 3つのクラスタに分類
        min_samples=10,
    )


class TestFailureCluster:
    """FailureCluster データクラステスト"""

    def test_cluster_creation(self):
        """クラスタ作成テスト"""
        cluster = FailureCluster(
            cluster_id=0,
            size=5,
            centroid=np.array([0.1, 0.2, 0.3]),
            common_keywords=["port", "network", "conflict"],
            representative_failure_id="test-001",
            suggested_tags=["network", "port"],
        )

        assert cluster.cluster_id == 0
        assert cluster.size == 5
        assert len(cluster.centroid) == 3
        assert len(cluster.common_keywords) == 3
        assert cluster.representative_failure_id == "test-001"
        assert len(cluster.suggested_tags) == 2


class TestClassificationResult:
    """ClassificationResult データクラステスト"""

    def test_result_creation(self):
        """分類結果作成テスト"""
        result = ClassificationResult(
            failure_id="test-001",
            cluster_id=0,
            confidence=0.85,
            similar_failures=["test-002", "test-003"],
            suggested_tags=["network", "port"],
        )

        assert result.failure_id == "test-001"
        assert result.cluster_id == 0
        assert 0.0 <= result.confidence <= 1.0
        assert len(result.similar_failures) == 2
        assert len(result.suggested_tags) == 2


class TestFailurePatternClassifier:
    """FailurePatternClassifier テスト"""

    def test_initialization(self, sample_db):
        """初期化テスト"""
        classifier = FailurePatternClassifier(
            database=sample_db, n_clusters=3, min_samples=10
        )

        assert classifier.database == sample_db
        assert classifier.n_clusters == 3
        assert classifier.min_samples == 10
        assert classifier.kmeans is None  # 学習前
        assert len(classifier.clusters) == 0

    def test_fit_success(self, classifier):
        """学習成功テスト"""
        result = classifier.fit()

        assert result["status"] == "success"
        assert result["sample_count"] == 15
        assert result["n_clusters"] == 3
        assert "silhouette_score" in result
        assert classifier.kmeans is not None
        assert len(classifier.clusters) == 3

    def test_fit_insufficient_samples(self, temp_db_path):
        """サンプル不足テスト"""
        db = UnifiedFailureDatabase(storage_path=temp_db_path)

        # 5件のみ追加（min_samples=10未満）
        for i in range(5):
            db.record_failure(
                source_system=SourceSystem.KAIROS,
                failure_type="test_failure",
                description=f"Test failure {i}",
                severity=FailureSeverity.MEDIUM,
            )

        classifier = FailurePatternClassifier(database=db, min_samples=10)
        result = classifier.fit()

        assert result["status"] == "insufficient_samples"
        assert result["sample_count"] == 5
        assert result["min_samples"] == 10
        assert classifier.kmeans is None

    def test_text_extraction(self, classifier, sample_db):
        """テキスト抽出テスト"""
        # ポート関連の失敗を取得
        failures = sample_db.query_failures()
        port_failure = next(f for f in failures if "port" in f.description.lower())

        text = classifier._extract_text(port_failure)

        # failure_type, description, tagsが含まれることを確認
        assert "port" in text.lower()
        assert "network" in text.lower()

    def test_predict_before_fit(self, classifier, sample_db):
        """学習前の予測テスト（エラー処理）"""
        failures = sample_db.query_failures()
        failure_id = failures[0].id

        result = classifier.predict(failure_id)

        assert result is None  # 学習前はNone

    def test_predict_success(self, classifier, sample_db):
        """予測成功テスト"""
        # 学習
        classifier.fit()

        # 最初の失敗を予測
        failures = sample_db.query_failures()
        failure_id = failures[0].id

        result = classifier.predict(failure_id)

        assert result is not None
        assert result.failure_id == failure_id
        assert 0 <= result.cluster_id < 3
        assert 0.0 <= result.confidence <= 1.0
        assert isinstance(result.similar_failures, list)
        assert isinstance(result.suggested_tags, list)

    def test_predict_nonexistent_failure(self, classifier):
        """存在しない失敗の予測テスト"""
        classifier.fit()

        result = classifier.predict("nonexistent-id")

        assert result is None

    def test_predict_batch(self, classifier, sample_db):
        """バッチ予測テスト"""
        classifier.fit()

        failures = sample_db.query_failures()
        failure_ids = [f.id for f in failures[:5]]

        results = classifier.predict_batch(failure_ids)

        assert len(results) == 5
        assert all(isinstance(r, ClassificationResult) for r in results)
        assert all(r.failure_id in failure_ids for r in results)

    def test_get_cluster_summary(self, classifier):
        """クラスタサマリー取得テスト"""
        classifier.fit()

        summary = classifier.get_cluster_summary(cluster_id=0)

        assert summary is not None
        assert summary["cluster_id"] == 0
        assert summary["size"] > 0
        assert isinstance(summary["common_keywords"], list)
        assert isinstance(summary["suggested_tags"], list)
        assert "representative_failure" in summary

    def test_get_nonexistent_cluster_summary(self, classifier):
        """存在しないクラスタのサマリー取得テスト"""
        classifier.fit()

        summary = classifier.get_cluster_summary(cluster_id=999)

        assert summary is None

    def test_get_all_cluster_summaries(self, classifier):
        """全クラスタサマリー取得テスト"""
        classifier.fit()

        summaries = classifier.get_all_cluster_summaries()

        assert len(summaries) == 3  # n_clusters=3
        assert all("cluster_id" in s for s in summaries)
        assert all("size" in s for s in summaries)
        assert summaries[0]["cluster_id"] < summaries[1]["cluster_id"]  # ソート済み

    def test_auto_tag_failures(self, classifier):
        """自動タグ付けテスト"""
        classifier.fit()

        auto_tagged = classifier.auto_tag_failures(min_confidence=0.3)

        assert isinstance(auto_tagged, dict)
        # いくつかの失敗が自動タグ付けされているはず
        assert len(auto_tagged) >= 0
        for failure_id, tags in auto_tagged.items():
            assert isinstance(tags, list)
            assert all(isinstance(tag, str) for tag in tags)

    def test_auto_tag_before_fit(self, classifier):
        """学習前の自動タグ付けテスト"""
        auto_tagged = classifier.auto_tag_failures()

        assert auto_tagged == {}  # 学習前は空辞書

    def test_find_frequent_patterns(self, classifier, sample_db):
        """頻出パターン検出テスト"""
        patterns = classifier.find_frequent_patterns(min_support=3)

        assert isinstance(patterns, list)
        assert len(patterns) > 0

        # パターンの構造確認
        for pattern in patterns:
            assert "type" in pattern
            assert pattern["type"] in ["failure_type", "tag_combination"]
            assert "pattern" in pattern
            assert "support" in pattern
            assert "frequency" in pattern
            assert pattern["support"] >= 3

        # サポート順にソートされていることを確認
        supports = [p["support"] for p in patterns]
        assert supports == sorted(supports, reverse=True)

    def test_frequent_patterns_with_high_support(self, classifier):
        """高いサポート値での頻出パターン検出テスト"""
        patterns = classifier.find_frequent_patterns(min_support=100)

        # サポート100以上のパターンはないはず（サンプル15件）
        assert len(patterns) == 0

    def test_cluster_keywords_extraction(self, classifier):
        """クラスタキーワード抽出テスト"""
        classifier.fit()

        # すべてのクラスタにキーワードがあることを確認
        for cluster in classifier.clusters.values():
            assert len(cluster.common_keywords) > 0
            assert all(isinstance(kw, str) for kw in cluster.common_keywords)

    def test_similar_failures_in_same_cluster(self, classifier, sample_db):
        """同じクラスタ内の類似失敗テスト"""
        classifier.fit()

        # ポート関連の失敗（最初の5件）を取得
        failures = sample_db.query_failures()
        port_failures = [f for f in failures if "port" in f.description.lower()][:2]

        # 両方を予測
        result1 = classifier.predict(port_failures[0].id)
        result2 = classifier.predict(port_failures[1].id)

        # 同じクラスタに分類されるべき
        assert result1.cluster_id == result2.cluster_id

    def test_different_clusters_for_different_types(self, classifier, sample_db):
        """異なるタイプの失敗は異なるクラスタに分類されるテスト"""
        classifier.fit()

        failures = sample_db.query_failures()

        # ポート関連とメモリ関連を取得
        port_failure = next(f for f in failures if "port" in f.description.lower())
        memory_failure = next(f for f in failures if "memory" in f.description.lower())

        result_port = classifier.predict(port_failure.id)
        result_memory = classifier.predict(memory_failure.id)

        # 異なるクラスタに分類されるべき
        assert result_port.cluster_id != result_memory.cluster_id

    def test_confidence_score_range(self, classifier, sample_db):
        """信頼度スコアの範囲テスト"""
        classifier.fit()

        failures = sample_db.query_failures()

        for failure in failures[:5]:
            result = classifier.predict(failure.id)
            assert 0.0 <= result.confidence <= 1.0

    def test_optimal_clusters_determination(self, temp_db_path):
        """最適クラスタ数決定テスト（n_clusters=None）"""
        db = UnifiedFailureDatabase(storage_path=temp_db_path)

        # 30件のテストデータ（十分なサンプル数）
        for i in range(30):
            db.record_failure(
                source_system=SourceSystem.KAIROS,
                failure_type=f"type_{i % 5}",  # 5種類のタイプ
                description=f"Test failure {i}",
                severity=FailureSeverity.MEDIUM,
                tags=[f"tag_{i % 3}"],  # 3種類のタグ
            )

        # n_clusters=Noneで自動決定
        classifier = FailurePatternClassifier(database=db, n_clusters=None, min_samples=10)
        result = classifier.fit()

        assert result["status"] == "success"
        assert classifier.n_clusters >= 2  # 最低2クラスタ
        assert classifier.n_clusters <= 10  # 最大10クラスタ


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
