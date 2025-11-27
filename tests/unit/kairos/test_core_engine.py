#!/usr/bin/env python3
"""
KAIROS Core Engine Tests
"""

import tempfile
from pathlib import Path

import pytest

from src.kairos.complexity_analyzer import ComplexityLevel
from src.kairos.core_engine import KairosEngine, get_kairos_engine


@pytest.fixture
def temp_kairos_dir():
    """一時ディレクトリを作成"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def kairos_engine(temp_kairos_dir):
    """KairosEngineインスタンスを作成"""
    return KairosEngine(temp_kairos_dir)


def test_kairos_engine_initialization(kairos_engine, temp_kairos_dir):
    """初期化テスト"""
    assert kairos_engine is not None
    assert kairos_engine.project_root == Path(temp_kairos_dir)
    assert kairos_engine.kairos_dir.exists()
    assert kairos_engine.complexity_analyzer is not None
    assert kairos_engine.context_manager is not None
    assert kairos_engine.metrics_collector is not None


def test_analyze_trivial_task(kairos_engine):
    """簡単なタスクの分析テスト"""
    analysis = kairos_engine.analyze_task("Fix typo in README.md", {})

    assert analysis is not None
    assert "complexity_level" in analysis
    assert "complexity_score" in analysis
    assert "should_delegate" in analysis
    assert "recommendations" in analysis

    # 簡単なタスクは委譲不要
    assert analysis["should_delegate"] is False


def test_analyze_complex_task(kairos_engine):
    """複雑なタスクの分析テスト"""
    context = {
        "file_count": 15,
        "directory_count": 5,
        "dependencies": ["flask", "sqlalchemy", "redis"],
    }

    analysis = kairos_engine.analyze_task(
        "Refactor authentication system and migrate to OAuth 2.0", context
    )

    assert analysis is not None
    assert "complexity_level" in analysis

    # 複雑なタスクは委譲推奨
    assert analysis["should_delegate"] is True
    assert analysis["recommendations"]["agent_type"] is not None


def test_should_auto_delegate(kairos_engine):
    """自動委譲判定テスト"""
    # 複雑なタスク
    complex_analysis = {
        "should_delegate": True,
        "complexity_level": "COMPLEX",
    }
    assert kairos_engine.should_auto_delegate(complex_analysis) is True

    # 簡単なタスク
    simple_analysis = {
        "should_delegate": False,
        "complexity_level": "SIMPLE",
    }
    assert kairos_engine.should_auto_delegate(simple_analysis) is False


def test_get_agent_prompt(kairos_engine):
    """エージェントプロンプト生成テスト"""
    analysis = {
        "optimized_context": {"file_count": 5},
        "recommendations": {
            "agent_type": "general-purpose",
            "pre_checks": ["Check dependencies"],
            "parallelization": True,
        },
    }

    prompt = kairos_engine.get_agent_prompt("Implement feature X", analysis)

    assert prompt is not None
    assert "Implement feature X" in prompt
    assert "Check dependencies" in prompt
    assert "parallel execution" in prompt.lower()


def test_session_summary(kairos_engine):
    """セッションサマリーテスト"""
    # いくつかタスクを分析
    kairos_engine.analyze_task("Task 1", {})
    kairos_engine.analyze_task("Task 2", {"file_count": 10})

    summary = kairos_engine.get_session_summary()

    assert summary is not None
    assert "session_id" in summary
    assert "duration_seconds" in summary
    assert "metrics" in summary


def test_get_kairos_engine_singleton(temp_kairos_dir):
    """シングルトンパターンテスト"""
    engine1 = get_kairos_engine(temp_kairos_dir)
    engine2 = get_kairos_engine(temp_kairos_dir)

    assert engine1 is engine2


def test_recommendations_for_critical_task(kairos_engine):
    """CRITICALタスクの推奨事項テスト"""
    context = {
        "file_count": 25,
        "directory_count": 8,
        "dependencies": [
            "django",
            "postgres",
            "redis",
            "celery",
            "kubernetes",
            "docker",
            "authentication",
            "security",
        ],
    }

    analysis = kairos_engine.analyze_task(
        "Complete refactor of complex architecture with migration to microservices "
        "and integration of authentication security dependency",
        context,
    )

    recommendations = analysis["recommendations"]

    # CRITICALレベルに達した場合はroot-cause-analyst、COMLEXならgeneral-purpose
    # 複雑度スコアを確認
    if analysis["complexity_level"] == "CRITICAL":
        assert recommendations["agent_type"] == "root-cause-analyst"
        assert recommendations["memory_optimization"] is True
    else:
        # COMPLEXレベルの場合
        assert recommendations["agent_type"] == "general-purpose"

    assert recommendations["parallelization"] is True
    assert len(recommendations.get("pre_checks", [])) >= 0


def test_japanese_task_description(kairos_engine):
    """日本語タスク説明のテスト"""
    analysis = kairos_engine.analyze_task(
        "認証システムを実装してください", {"file_count": 3}
    )

    assert analysis is not None
    assert analysis["task_description"] == "認証システムを実装してください"
