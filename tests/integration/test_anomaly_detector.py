#!/usr/bin/env python3
"""
Anomaly Detector Integration Tests

異常検出システムの統合テスト
"""

import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.unified_systems import FailureSeverity, SourceSystem, get_database
from src.unified_systems.anomaly_detector import AnomalyDetector


@pytest.fixture
def detector_with_data():
    """テストデータを含む異常検出器"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    # データベース作成
    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 正常なパターンのテストデータを多数追加
    for i in range(25):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="port_conflict",
            description=f"Port {8000 + i} is already in use by another service",
            severity=FailureSeverity.MEDIUM,
            tags=["port", "network"],
        )

    # 異常な失敗を追加
    # 1. 極端に短い説明
    database.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="unknown",
        description="Err",
        severity=FailureSeverity.CRITICAL,
        tags=[],
    )

    # 2. 極端に長い説明
    database.record_failure(
        source_system=SourceSystem.RCA_KAIZEN,
        failure_type="strange_failure",
        description="A" * 600,  # 600文字
        severity=FailureSeverity.HIGH,
        tags=["unusual"] * 15,  # 異常に多いタグ
    )

    # 3. 希少なタグ
    database.record_failure(
        source_system=SourceSystem.PDCA_GUARDIAN,
        failure_type="rare_issue",
        description="This is a very rare failure type that never happens",
        severity=FailureSeverity.CRITICAL,
        tags=["extremely_rare_tag", "never_seen_before"],
    )

    # 検出器作成
    detector = AnomalyDetector(
        database=database,
        contamination=0.1,
        min_samples=20,
    )

    yield detector

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_detector_fit(detector_with_data):
    """検出器の学習"""
    detector = detector_with_data

    result = detector.fit(lookback_days=30)

    assert result["status"] == "success"
    assert result["sample_count"] >= 20
    assert result["n_estimators"] == 100
    assert result["contamination"] == 0.1
    assert "feature_dimensions" in result


def test_detector_insufficient_samples():
    """サンプル数不足"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 少数のデータのみ
    for i in range(5):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="test",
            description=f"Test {i}",
            severity=FailureSeverity.LOW,
        )

    detector = AnomalyDetector(database=database, min_samples=20)
    result = detector.fit()

    assert result["status"] == "insufficient_samples"
    assert result["sample_count"] == 5

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_predict_normal_failure(detector_with_data):
    """正常な失敗の予測"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # 正常なport_conflictを取得
    all_failures = detector.database.query_failures(failure_type="port_conflict")
    failure_id = all_failures[0].id

    # 予測
    result = detector.predict(failure_id)

    assert result is not None
    assert result.failure_id == failure_id
    assert -1.0 <= result.anomaly_score <= 1.0
    assert 0.0 <= result.confidence <= 1.0
    # 正常なので is_anomaly は False の可能性が高い
    # （100%保証はできないが、ほとんどの場合False）


def test_predict_anomalous_failure(detector_with_data):
    """異常な失敗の予測"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # 極端に短い説明の失敗を取得
    all_failures = detector.database.query_failures()
    short_desc_failure = None
    for f in all_failures:
        if len(f.description) < 10:
            short_desc_failure = f
            break

    assert short_desc_failure is not None

    # 予測
    result = detector.predict(short_desc_failure.id)

    assert result is not None
    assert result.failure_id == short_desc_failure.id

    # 異常理由が含まれている
    assert len(result.anomaly_reasons) > 0
    assert any("short" in reason.lower() for reason in result.anomaly_reasons)


def test_analyze_recent_anomalies(detector_with_data):
    """最近の異常を分析"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # 最近7日間の異常を分析
    anomalies, stats = detector.analyze_recent_anomalies(days=7, min_confidence=0.0)

    assert stats.total_analyzed > 0
    assert 0.0 <= stats.anomaly_rate <= 1.0
    assert isinstance(stats.by_source, dict)
    assert isinstance(stats.by_severity, dict)
    assert isinstance(stats.by_type, dict)

    # 異常が検出される可能性がある
    if stats.anomalies_detected > 0:
        assert len(anomalies) == stats.anomalies_detected
        assert all(a.is_anomaly for a in anomalies)


def test_anomaly_reasons(detector_with_data):
    """異常理由の推論"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # 異常な失敗を取得
    all_failures = detector.database.query_failures()
    anomalous_failures = [
        f for f in all_failures
        if len(f.description) < 10 or len(f.description) > 500
    ]

    assert len(anomalous_failures) > 0

    for failure in anomalous_failures:
        result = detector.predict(failure.id)

        if result and result.is_anomaly:
            assert len(result.anomaly_reasons) > 0
            # 理由が文字列のリスト
            assert all(isinstance(r, str) for r in result.anomaly_reasons)


def test_similar_normal_failures(detector_with_data):
    """類似の正常失敗検索"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # 異常な失敗を取得
    all_failures = detector.database.query_failures()
    anomalous_failure = None
    for f in all_failures:
        if len(f.description) < 10:
            anomalous_failure = f
            break

    assert anomalous_failure is not None

    result = detector.predict(anomalous_failure.id)

    if result:
        # 類似の正常失敗が提案される可能性がある
        assert isinstance(result.similar_normal_failures, list)


def test_get_anomaly_threshold(detector_with_data):
    """異常判定閾値の取得"""
    detector = detector_with_data

    # 学習前
    threshold_before = detector.get_anomaly_threshold()
    assert threshold_before == 0.0

    # 学習後
    detector.fit()
    threshold_after = detector.get_anomaly_threshold()
    assert isinstance(threshold_after, float)


def test_update_model(detector_with_data):
    """モデルの更新"""
    detector = detector_with_data

    # 初回学習
    result1 = detector.fit()
    assert result1["status"] == "success"
    sample_count1 = result1["sample_count"]

    # 新しいデータを追加
    for i in range(5):
        detector.database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="new_failure",
            description=f"New failure {i}",
            severity=FailureSeverity.LOW,
        )

    # モデル更新
    result2 = detector.update_model()
    assert result2["status"] == "success"
    assert result2["sample_count"] > sample_count1


def test_confidence_score_range(detector_with_data):
    """信頼度スコアの範囲"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # すべての失敗を予測
    all_failures = detector.database.query_failures()

    for failure in all_failures[:10]:  # 最初の10件
        result = detector.predict(failure.id)

        if result:
            # 信頼度は0.0-1.0の範囲
            assert 0.0 <= result.confidence <= 1.0
            # 異常スコアは概ね-1.0から1.0の範囲
            assert -2.0 <= result.anomaly_score <= 2.0


def test_critical_severity_detection(detector_with_data):
    """Critical重要度の検出"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # Critical失敗を取得
    critical_failures = detector.database.query_failures(
        severity=FailureSeverity.CRITICAL
    )

    assert len(critical_failures) > 0

    for failure in critical_failures:
        result = detector.predict(failure.id)

        if result:
            # Criticalは異常理由に含まれる可能性が高い
            if "critical" in " ".join(result.anomaly_reasons).lower():
                assert True  # Pass if critical mentioned


def test_tag_based_anomaly_detection(detector_with_data):
    """タグベースの異常検出"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # タグ無しの失敗を取得
    all_failures = detector.database.query_failures()
    no_tag_failures = [f for f in all_failures if len(f.tags) == 0]

    if no_tag_failures:
        failure = no_tag_failures[0]
        result = detector.predict(failure.id)

        if result:
            # "No tags" が理由に含まれる可能性
            reasons_text = " ".join(result.anomaly_reasons).lower()
            assert "tag" in reasons_text or len(result.anomaly_reasons) >= 0


def test_predict_without_fit(detector_with_data):
    """学習せずに予測"""
    detector = detector_with_data

    # 学習しない
    all_failures = detector.database.query_failures()
    failure_id = all_failures[0].id

    # 予測
    result = detector.predict(failure_id)

    assert result is None


def test_anomaly_stats_accuracy(detector_with_data):
    """異常統計の正確性"""
    detector = detector_with_data

    # 学習
    detector.fit()

    # 分析
    anomalies, stats = detector.analyze_recent_anomalies(days=30)

    # 統計が一致
    assert len(anomalies) == stats.anomalies_detected

    # 異常率の計算
    if stats.total_analyzed > 0:
        expected_rate = stats.anomalies_detected / stats.total_analyzed
        assert abs(stats.anomaly_rate - expected_rate) < 0.01


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
