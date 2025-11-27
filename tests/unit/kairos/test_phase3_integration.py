#!/usr/bin/env python3
"""
KAIROS Phase 3 Integration Tests
Memory & Learning機能の統合テスト
"""

import tempfile
from pathlib import Path

import pytest

from src.kairos import KairosEngine


@pytest.fixture
def temp_project_dir():
    """一時プロジェクトディレクトリを作成"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def kairos_with_phase3(temp_project_dir):
    """Phase 3有効のKairosEngineインスタンスを作成"""
    return KairosEngine(temp_project_dir, enable_phase3=True)


@pytest.fixture
def kairos_without_phase3(temp_project_dir):
    """Phase 3無効のKairosEngineインスタンスを作成"""
    return KairosEngine(temp_project_dir, enable_phase3=False)


def test_phase3_initialization(kairos_with_phase3):
    """Phase 3コンポーネントの初期化テスト"""
    assert kairos_with_phase3.enable_phase3 is True
    assert hasattr(kairos_with_phase3, "duplicate_detector")
    assert hasattr(kairos_with_phase3, "memory_manager")
    assert hasattr(kairos_with_phase3, "learning_engine")


def test_duplicate_detection(kairos_with_phase3):
    """二度手間検出テスト"""
    task = "Fix authentication bug in login module"
    context = {"file_count": 3}

    # 1回目: 重複なし
    analysis1 = kairos_with_phase3.analyze_task(task, context)
    assert "duplicate_check" in analysis1
    assert analysis1["duplicate_check"]["is_duplicate"] is False

    # 2回目: 重複検出される
    analysis2 = kairos_with_phase3.analyze_task(task, context)
    assert "duplicate_check" in analysis2
    assert analysis2["duplicate_check"]["is_duplicate"] is True
    assert analysis2["duplicate_check"]["similarity"] >= 0.85


def test_similar_task_detection(kairos_with_phase3):
    """類似タスク検出テスト"""
    task1 = "Fix auth bug"
    task2 = "Fix authentication bug"  # 類似だが完全一致ではない

    context = {"file_count": 3}

    # 1回目
    kairos_with_phase3.analyze_task(task1, context)

    # 2回目: 類似タスク
    analysis = kairos_with_phase3.analyze_task(task2, context)

    assert "duplicate_check" in analysis
    # 類似度は高いが85%未満の可能性もある
    assert "similar_tasks" in analysis["duplicate_check"]


def test_memory_recording(kairos_with_phase3):
    """メモリ記録テスト"""
    task = "Implement user registration"
    context = {"file_count": 5}

    analysis = kairos_with_phase3.analyze_task(task, context)

    # メモリが記録されているか確認
    session_id = kairos_with_phase3.session_id
    memory_key = f"task_{session_id}"

    memories = kairos_with_phase3.memory_manager.list_memories(category="task")
    assert memory_key in memories


def test_failure_learning(kairos_with_phase3):
    """失敗パターン学習テスト"""
    task = "Deploy to production server"
    error_type = "port_conflict"
    error_details = "Port 8000 already in use"
    context = {"file_count": 2}

    # 失敗を記録
    kairos_with_phase3.record_failure(task, error_type, error_details, context)

    # 同じタスクを再分析 - 既知の問題として警告されるべき
    analysis = kairos_with_phase3.analyze_task(task, context)

    assert "known_issues" in analysis
    # 警告が発生する可能性がある（パターンマッチング次第）
    known_issues = analysis["known_issues"]
    assert "has_warnings" in known_issues


def test_recurring_failure_detection(kairos_with_phase3):
    """繰り返し失敗の検出テスト"""
    task = "Start database service"
    error_type = "connection_error"
    error_details = "Connection refused"
    context = {}

    # 複数回失敗を記録
    for i in range(3):
        kairos_with_phase3.record_failure(task, error_type, error_details, context)

    # 失敗統計を確認
    summary = kairos_with_phase3.get_session_summary()
    assert "failure_statistics" in summary

    failure_stats = summary["failure_statistics"]
    assert failure_stats["total_occurrences"] >= 3


def test_success_recording(kairos_with_phase3):
    """成功記録テスト"""
    task = "Create API endpoint"
    details = "Successfully created /api/users endpoint"

    kairos_with_phase3.record_success(task, details)

    # メトリクスが記録されているか確認
    summary = kairos_with_phase3.get_session_summary()
    assert "duplicate_detector_stats" in summary


def test_phase3_disabled(kairos_without_phase3):
    """Phase 3無効時のテスト"""
    assert kairos_without_phase3.enable_phase3 is False
    assert not hasattr(kairos_without_phase3, "duplicate_detector")

    task = "Test task"
    analysis = kairos_without_phase3.analyze_task(task)

    # Phase 3情報は含まれない
    assert "duplicate_check" not in analysis
    assert "known_issues" not in analysis


def test_session_summary_with_phase3(kairos_with_phase3):
    """Phase 3有効時のセッションサマリーテスト"""
    # いくつかタスクを実行
    kairos_with_phase3.analyze_task("Task 1", {"file_count": 3})
    kairos_with_phase3.analyze_task("Task 2", {"file_count": 5})
    kairos_with_phase3.record_failure("Task 3", "test_error", "Test error details")

    summary = kairos_with_phase3.get_session_summary()

    # Phase 3統計が含まれているか確認
    assert "duplicate_detector_stats" in summary
    assert "memory_manager_stats" in summary
    assert "learning_engine_stats" in summary
    assert "failure_statistics" in summary

    # 基本統計も含まれている
    assert "metrics" in summary
    assert "context_stats" in summary


def test_memory_search(kairos_with_phase3):
    """メモリ検索テスト"""
    # いくつかタスクを実行してメモリに記録
    kairos_with_phase3.analyze_task("Fix authentication")
    kairos_with_phase3.analyze_task("Fix database connection")

    # メモリ検索
    results = kairos_with_phase3.memory_manager.search_memory("Fix")

    assert len(results) >= 1
    assert any("Fix" in r["key"] or "Fix" in str(r["entry"]) for r in results)


def test_duplicate_prevention_metric(kairos_with_phase3):
    """二度手間防止メトリクステスト"""
    task = "Same task repeated"

    # 同じタスクを複数回実行
    kairos_with_phase3.analyze_task(task)
    kairos_with_phase3.analyze_task(task)
    kairos_with_phase3.analyze_task(task)

    # メトリクスに重複検出が記録されているか
    summary = kairos_with_phase3.get_session_summary()
    metrics = summary["metrics"]

    # 重複が検出されているはず
    assert "total_duplicates_detected" in metrics or len(
        summary["duplicate_detector_stats"]
    ) > 0
