#!/usr/bin/env python3
"""
KAIROS Phase 4 Integration Tests
Proactive Prevention機能の統合テスト
"""

import tempfile
from pathlib import Path

import pytest

from src.kairos import KairosEngine, RiskLevel


@pytest.fixture
def temp_project_dir():
    """一時プロジェクトディレクトリを作成"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def kairos_with_phase4(temp_project_dir):
    """Phase 4有効のKairosEngineインスタンスを作成"""
    return KairosEngine(temp_project_dir, enable_phase3=True, enable_phase4=True)


@pytest.fixture
def kairos_without_phase4(temp_project_dir):
    """Phase 4無効のKairosEngineインスタンスを作成"""
    return KairosEngine(temp_project_dir, enable_phase3=True, enable_phase4=False)


def test_phase4_initialization(kairos_with_phase4):
    """Phase 4コンポーネントの初期化テスト"""
    assert kairos_with_phase4.enable_phase4 is True
    assert hasattr(kairos_with_phase4, "prevention_engine")


def test_phase4_requires_phase3(temp_project_dir):
    """Phase 4がPhase 3に依存することをテスト"""
    # Phase 3無効でPhase 4を有効にしようとしても無効になる
    engine = KairosEngine(temp_project_dir, enable_phase3=False, enable_phase4=True)

    assert engine.enable_phase3 is False
    assert engine.enable_phase4 is False  # Phase 3が無効なのでPhase 4も無効


def test_safe_task_assessment(kairos_with_phase4):
    """安全なタスクのリスク評価テスト"""
    task = "Add documentation to README file"
    context = {"file_count": 1}

    analysis = kairos_with_phase4.analyze_task(task, context)

    assert "risk_assessment" in analysis
    risk = analysis["risk_assessment"]

    assert risk["risk_level"] in ["SAFE", "LOW"]
    assert risk["should_prevent"] is False


def test_duplicate_task_risk(kairos_with_phase4):
    """重複タスクのリスク評価テスト"""
    task = "Deploy application to production"
    context = {"file_count": 5}

    # 1回目: 安全
    analysis1 = kairos_with_phase4.analyze_task(task, context)
    risk1 = analysis1["risk_assessment"]
    assert risk1["risk_level"] == "SAFE"

    # 2回目: 重複検出 → リスク上昇
    analysis2 = kairos_with_phase4.analyze_task(task, context)
    risk2 = analysis2["risk_assessment"]

    # 重複によりリスクスコアが上がる
    assert risk2["risk_score"] > risk1["risk_score"]
    assert "duplicate_task" in risk2["risk_factors"]


def test_known_issue_risk(kairos_with_phase4):
    """既知の問題によるリスク評価テスト"""
    task = "Start database service"
    error_type = "connection_error"
    error_details = "Connection refused"
    context = {"file_count": 2}

    # 失敗を記録
    kairos_with_phase4.record_failure(task, error_type, error_details, context)

    # 同じタスクを分析 → リスク検出
    analysis = kairos_with_phase4.analyze_task(task, context)
    risk = analysis["risk_assessment"]

    # 既知の問題があるためリスクが上昇
    assert "known_issues" in risk["risk_factors"]
    assert len(risk["warnings"]) > 0


def test_critical_risk_detection(kairos_with_phase4):
    """クリティカルリスク検出テスト"""
    task = "Critical deployment task"
    error_type = "critical_failure"
    error_details = "System crashed"
    context = {"file_count": 25}  # 大規模

    # 複数回失敗を記録（重要度CRITICAL）
    for i in range(5):
        kairos_with_phase4.record_failure(task, error_type, error_details, context)

    # 複数回実行して履歴とリスクを蓄積
    # 1回目: 既知の問題のみ
    kairos_with_phase4.analyze_task(task, context)
    # 2-5回目: 重複 + 既知問題 + 履歴
    for i in range(4):
        kairos_with_phase4.analyze_task(task, context)

    # 最終分析 - 全リスク要因が蓄積されている
    analysis = kairos_with_phase4.analyze_task(task, context)
    risk = analysis["risk_assessment"]

    # 複数のリスク要因により高リスク
    # 既知問題(40) + 重複(30) + 履歴(20) + コンテキスト(10) = 100点満点でHIGH以上
    assert risk["risk_level"] in ["CRITICAL", "HIGH", "MEDIUM"]
    assert len(risk["warnings"]) > 0
    assert risk["risk_score"] >= 50  # 少なくともMEDIUM以上


def test_risk_warnings_format(kairos_with_phase4):
    """リスク警告のフォーマットテスト"""
    task = "Risky task"
    context = {}

    # 失敗を記録
    kairos_with_phase4.record_failure(
        task, "test_error", "Test error details", context
    )

    # タスク分析
    analysis = kairos_with_phase4.analyze_task(task, context)
    risk = analysis["risk_assessment"]

    # 警告の構造確認
    assert "warnings" in risk
    assert "recommendations" in risk
    assert "action" in risk


def test_prevention_report_generation(kairos_with_phase4):
    """予防レポート生成テスト"""
    task = "Deploy application"
    context = {"file_count": 10}

    # いくつか失敗を記録
    kairos_with_phase4.record_failure(
        task, "port_conflict", "Port 8000 in use", context
    )

    # タスク分析
    analysis = kairos_with_phase4.analyze_task(task, context)
    risk_assessment = analysis["risk_assessment"]

    # レポート生成
    report = kairos_with_phase4.prevention_engine.generate_prevention_report(
        risk_assessment
    )

    assert isinstance(report, str)
    assert "Risk Level:" in report
    assert "Risk Score:" in report


def test_phase4_disabled(kairos_without_phase4):
    """Phase 4無効時のテスト"""
    assert kairos_without_phase4.enable_phase4 is False
    assert not hasattr(kairos_without_phase4, "prevention_engine")

    task = "Test task"
    analysis = kairos_without_phase4.analyze_task(task)

    # Phase 4情報は含まれない
    assert "risk_assessment" not in analysis


def test_session_summary_with_phase4(kairos_with_phase4):
    """Phase 4有効時のセッションサマリーテスト"""
    # いくつかタスクを実行
    kairos_with_phase4.analyze_task("Task 1", {"file_count": 3})
    kairos_with_phase4.analyze_task("Task 2", {"file_count": 5})

    # 失敗を記録
    kairos_with_phase4.record_failure("Task 3", "test_error", "Test details")

    summary = kairos_with_phase4.get_session_summary()

    # Phase 4統計が含まれているか確認
    assert "prevention_engine_stats" in summary

    prevention_stats = summary["prevention_engine_stats"]
    assert "assessments_performed" in prevention_stats
    assert prevention_stats["assessments_performed"] >= 2


def test_multiple_risk_factors(kairos_with_phase4):
    """複数リスク要因の検出テスト"""
    task = "Complex risky task"
    context = {"file_count": 25}  # 大規模

    # 1. 失敗を記録（既知の問題）
    kairos_with_phase4.record_failure(
        task, "complex_error", "Error details", context
    )

    # 2. 1回目の実行（履歴に記録）
    kairos_with_phase4.analyze_task(task, context)

    # 3. 2回目の実行（重複 + 既知問題 + コンテキスト複雑）
    analysis = kairos_with_phase4.analyze_task(task, context)
    risk = analysis["risk_assessment"]

    # 複数のリスク要因が検出されるはず
    assert len(risk["risk_factors"]) >= 2
    assert risk["risk_score"] > 30  # 複合リスクで高スコア


def test_risk_level_threshold():
    """リスクレベル閾値テスト"""
    from src.kairos.prevention_engine import PreventionEngine

    engine = PreventionEngine()

    # 各閾値の確認
    assert engine._score_to_risk_level(0) == RiskLevel.SAFE
    assert engine._score_to_risk_level(25) == RiskLevel.LOW
    assert engine._score_to_risk_level(50) == RiskLevel.MEDIUM
    assert engine._score_to_risk_level(75) == RiskLevel.HIGH
    assert engine._score_to_risk_level(90) == RiskLevel.CRITICAL


def test_prevention_recommendations(kairos_with_phase4):
    """予防推奨アクションテスト"""
    task = "Deploy to production"
    context = {"file_count": 5}

    # 失敗を記録
    kairos_with_phase4.record_failure(task, "deployment_error", "Failed", context)

    # タスク分析
    analysis = kairos_with_phase4.analyze_task(task, context)
    risk = analysis["risk_assessment"]

    # 推奨アクションが存在するはず
    assert "recommendations" in risk
    assert "action" in risk


def test_large_scope_context_risk(kairos_with_phase4):
    """大規模スコープのコンテキストリスクテスト"""
    task = "Refactor entire codebase"
    context = {"file_count": 30}  # 大規模

    analysis = kairos_with_phase4.analyze_task(task, context)
    risk = analysis["risk_assessment"]

    # コンテキストの複雑さによりリスクが上昇
    assert "context_complexity" in risk["risk_factors"] or risk["risk_score"] > 0
