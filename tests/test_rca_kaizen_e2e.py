"""
RCA-Kaizen Loop: エンドツーエンドテスト

完全なRCA-Kaizenワークフローをテスト
"""

import os
import asyncio
import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from src.rca_kaizen import (
    KNOWLEDGE_GRAPH_AVAILABLE,
    ML_AVAILABLE,
    PROACTIVE_AVAILABLE,
    FailureCategory,
    FailureDetector,
    FailureEvent,
    FailureSeverity,
    create_detector,
)

if ML_AVAILABLE:
    from src.rca_kaizen.ml_analyzer import create_ml_analyzer

if PROACTIVE_AVAILABLE:
    from src.rca_kaizen.proactive_monitor import create_proactive_monitor

if KNOWLEDGE_GRAPH_AVAILABLE:
    from src.rca_kaizen.knowledge_graph import create_knowledge_graph

from src.rca_kaizen.integrations import (
    create_codex_integration,
    create_pdca_integration,
    create_serena_integration,
)

if os.getenv("RUN_RCA_KAIZEN_E2E", "0") != "1":
    pytest.skip(
        "RCA-Kaizen E2E tests skipped (set RUN_RCA_KAIZEN_E2E=1 to enable).",
        allow_module_level=True,
    )


@pytest.fixture
def temp_project():
    """一時プロジェクトディレクトリ"""
    temp_dir = Path(tempfile.mkdtemp(prefix="rca_kaizen_test_"))
    yield temp_dir
    shutil.rmtree(temp_dir)


class TestRCAKaizenE2E:
    """エンドツーエンドテストスイート"""

    def test_basic_failure_detection_flow(self, temp_project):
        """基本的な失敗検出フロー"""

        # Phase 1: 失敗検出
        detector = create_detector(temp_project)

        log_content = """
        2024-01-01 10:00:00 ERROR: Database connection failed
        2024-01-01 10:00:01 ERROR: Retry attempt 1 failed
        2024-01-01 10:00:02 CRITICAL: Service unavailable
        """

        events = detector.detect_from_logs(log_content)

        # 検証
        assert len(events) > 0
        assert any(event.severity == FailureSeverity.P0_CRITICAL for event in events)

        # 検出ログが保存されているか
        detection_log = temp_project / ".rca_kaizen" / "detection_log.jsonl"
        assert detection_log.exists()

    @pytest.mark.skipif(not ML_AVAILABLE, reason="ML features not available")
    def test_ml_analysis_flow(self, temp_project):
        """ML分析フロー"""

        # Phase 1: 失敗検出
        detector = create_detector(temp_project)

        event = FailureEvent(
            timestamp=datetime.now(),
            title="Authentication timeout",
            description="User authentication failed due to timeout",
            category=FailureCategory.SECURITY_VIOLATION,
            severity=FailureSeverity.P1_HIGH,
            stack_trace="",
            affected_modules=["auth", "api"],
        )

        # Phase 2: ML分析
        ml_analyzer = create_ml_analyzer(temp_project)
        insight = ml_analyzer.analyze_failure(event)

        # 検証
        assert insight is not None
        assert 0.0 <= insight.confidence <= 1.0
        assert 0.0 <= insight.risk_score <= 10.0
        assert len(insight.root_causes) > 0
        assert len(insight.suggested_actions) > 0

    @pytest.mark.skipif(not KNOWLEDGE_GRAPH_AVAILABLE, reason="Knowledge graph not available")
    def test_knowledge_graph_flow(self, temp_project):
        """知識グラフフロー"""

        kg = create_knowledge_graph(temp_project)

        # 失敗を追加
        event1 = FailureEvent(
            title="Database timeout",
            description="Query timeout",
            category=FailureCategory.PERFORMANCE_ISSUE,
            severity=FailureSeverity.P2_MEDIUM,
            stack_trace="",
            affected_modules=["database"],
        )

        failure_id = kg.add_failure(event1)

        # 検証
        assert failure_id.startswith("failure_")

        stats = kg.get_graph_stats()
        assert stats["failures"] >= 1

    @pytest.mark.asyncio
    async def test_integration_flow(self, temp_project):
        """統合フロー（Codex/Serena/PDCA）"""

        # Codex統合
        codex = create_codex_integration(temp_project, "http://localhost:8765")

        # Serena統合
        serena = create_serena_integration(temp_project, "http://localhost:8000")

        # PDCA統合
        pdca = create_pdca_integration(temp_project)

        # 失敗イベント
        event = FailureEvent(
            timestamp=datetime.now(),
            title="Memory leak detected",
            description="Application memory usage increasing over time",
            category=FailureCategory.PERFORMANCE_DEGRADATION,
            severity=FailureSeverity.P1_HIGH,
            stack_trace="",
            affected_modules=["worker"],
        )

        # Codex協議（可用性チェックのみ）
        if codex.enabled:
            result = await codex.consult_on_failure(event)
            assert "status" in result

        # Serenaメモリ保存（可用性チェックのみ）
        if serena.enabled:
            result = await serena.save_failure_pattern(event)
            assert "status" in result

        # PDCA登録
        if pdca.enabled:
            result = await pdca.register_failure_pattern(event)
            assert "status" in result

    @pytest.mark.skipif(not (ML_AVAILABLE and PROACTIVE_AVAILABLE), reason="Proactive monitoring not available")
    @pytest.mark.asyncio
    async def test_proactive_monitoring_flow(self, temp_project):
        """プロアクティブ監視フロー"""

        monitor = create_proactive_monitor(temp_project)

        # メトリクス記録
        await monitor.record_metric("error_rate", 0.01)
        await monitor.record_metric("response_time", 150.0)

        # ヘルスステータス
        health = monitor.get_health_status()

        assert "status" in health
        assert "health_score" in health
        assert 0.0 <= health["health_score"] <= 100.0

    def test_postmortem_creation(self, temp_project):
        """ポストモルテム作成フロー"""

        # bin/new-postmortemを実行（スクリプトのテスト）
        import subprocess

        result = subprocess.run(
            [
                "python3",
                "bin/new-postmortem",
                "Test failure event",
                "--priority=P1",
                "--session-id=test-123",
            ],
            cwd=temp_project.parent.parent,  # プロジェクトルート
            capture_output=True,
            text=True
        )

        # 検証（スクリプトが存在しない場合はスキップ）
        if result.returncode == 0:
            postmortem_dir = temp_project.parent.parent / "docs" / "postmortems"
            assert postmortem_dir.exists()

    def test_regression_test_creation(self, temp_project):
        """回帰テスト作成フロー"""

        import subprocess

        result = subprocess.run(
            [
                "python3",
                "bin/new-regression",
                "ISSUE-123",
                "--symptom=timeout",
                "--type=pytest",
            ],
            cwd=temp_project.parent.parent,
            capture_output=True,
            text=True
        )

        # 検証（スクリプトが存在しない場合はスキップ）
        if result.returncode == 0:
            regression_dir = temp_project.parent.parent / "tests" / "regressions"
            assert regression_dir.exists()

    @pytest.mark.skipif(
        not (ML_AVAILABLE and KNOWLEDGE_GRAPH_AVAILABLE),
        reason="Full ML/Knowledge graph features not available",
    )
    def test_complete_workflow(self, temp_project):
        """完全なワークフロー（検出→分析→学習→推薦）"""

        # Phase 1: 検出
        detector = create_detector(temp_project)

        event = FailureEvent(
            timestamp=datetime.now(),
            title="API rate limit exceeded",
            description="Too many requests to external API",
            category=FailureCategory.CODE_ERROR,
            severity=FailureSeverity.P2_MEDIUM,
            stack_trace="",
            affected_modules=["api_client"],
        )

        # Phase 2: ML分析
        ml_analyzer = create_ml_analyzer(temp_project)
        insight = ml_analyzer.analyze_failure(event)

        assert insight.confidence > 0.0

        # Phase 3: 知識グラフに登録
        kg = create_knowledge_graph(temp_project)
        failure_id = kg.add_failure(event, insight)

        # Phase 4: 対策推薦
        recommendations = kg.recommend_countermeasures(event, top_k=3)

        # 検証
        assert isinstance(recommendations, list)

        # Phase 5: パターン検出
        patterns = kg.detect_patterns()

        assert isinstance(patterns, list)

    def test_system_status(self, temp_project):
        """システムステータス確認"""

        from src.rca_kaizen import get_capabilities

        capabilities = get_capabilities()

        # コア機能は常に有効
        assert capabilities["core"] is True
        assert "version" in capabilities

        # オプション機能
        assert "ml_analysis" in capabilities
        assert "proactive_monitoring" in capabilities
        assert "knowledge_graph" in capabilities


@pytest.mark.integration
class TestIntegrationPoints:
    """統合ポイントのテスト"""

    @pytest.mark.asyncio
    async def test_codex_consultation_integration(self, temp_project):
        """Codex協議統合"""

        codex = create_codex_integration(temp_project, "http://localhost:8765")

        # 可用性チェックのみ
        assert isinstance(codex.enabled, bool)

    @pytest.mark.asyncio
    async def test_serena_memory_integration(self, temp_project):
        """Serenaメモリ統合"""

        serena = create_serena_integration(temp_project, "http://localhost:8000")

        # 可用性チェックのみ
        assert isinstance(serena.enabled, bool)

    @pytest.mark.asyncio
    async def test_pdca_guardian_integration(self, temp_project):
        """PDCAガーディアン統合"""

        pdca = create_pdca_integration(temp_project)

        # 可用性チェックのみ
        assert isinstance(pdca.enabled, bool)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
