#!/usr/bin/env python3
"""
Unit Tests: Unified System Adapters

統一システムアダプターのテスト
"""

import tempfile

import pytest

from src.unified_systems import (
    UnifiedFailureDatabase,
    create_kairos_adapter,
    create_pdca_adapter,
    create_rca_adapter,
)
from src.unified_systems.failure_database import (
    FailureSeverity,
    SourceSystem,
)


@pytest.fixture
def temp_db():
    """一時データベースを作成"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield UnifiedFailureDatabase(storage_path=tmpdir)


class TestKAIROSAdapter:
    """KAIROSアダプターのテスト"""

    def test_convert_to_unified_format(self, temp_db):
        """KAIROSフォーマット → 統一フォーマット"""
        adapter = create_kairos_adapter(temp_db)

        # KAIROSのfailure_history.jsonフォーマット
        kairos_data = {
            "task_id": "task-001",
            "task_description": "Deploy application",
            "failure_type": "deployment_error",
            "error_details": "Port 8000 already in use",
            "context": {
                "complexity": "COMPLEX",
                "service": "serena",
            },
            "timestamp": "2025-10-11T10:00:00",
            "resolved": False,
        }

        unified_data = adapter.convert_to_unified_format(kairos_data)

        assert unified_data["failure_type"] == "deployment_error"
        assert "Deploy application" in unified_data["description"]
        assert "Port 8000 already in use" in unified_data["description"]
        assert unified_data["severity"] == FailureSeverity.HIGH  # COMPLEXからの推測
        assert unified_data["context"]["task_id"] == "task-001"

    def test_convert_from_unified_format(self, temp_db):
        """統一フォーマット → KAIROSフォーマット"""
        adapter = create_kairos_adapter(temp_db)

        # レコード作成
        kairos_data = {
            "task_id": "task-002",
            "task_description": "Start service",
            "failure_type": "service_failure",
            "error_details": "Service timeout",
            "context": {},
            "timestamp": "2025-10-11T11:00:00",
            "resolved": True,
            "resolution": "Restarted service",
        }

        failure_id = adapter.record_failure(kairos_data)

        # 取得して変換
        entry = temp_db.get_failure(failure_id)
        legacy_data = adapter.convert_from_unified_format(entry)

        assert legacy_data["task_id"] == "task-002"
        assert legacy_data["failure_type"] == "service_failure"
        assert legacy_data["task_description"] == "Start service"
        assert legacy_data["error_details"] == "Service timeout"

    def test_record_failure(self, temp_db):
        """KAIROS形式で失敗記録"""
        adapter = create_kairos_adapter(temp_db)

        kairos_data = {
            "task_id": "task-003",
            "task_description": "Test task",
            "failure_type": "test_failure",
            "error_details": "Test error",
            "context": {},
        }

        failure_id = adapter.record_failure(kairos_data)
        assert failure_id is not None

        entry = temp_db.get_failure(failure_id)
        assert entry.source == SourceSystem.KAIROS
        assert entry.failure_type == "test_failure"

    def test_query_failures(self, temp_db):
        """KAIROS形式で検索"""
        adapter = create_kairos_adapter(temp_db)

        # 複数記録
        for i in range(3):
            adapter.record_failure({
                "task_id": f"task-{i}",
                "task_description": f"Task {i}",
                "failure_type": "test",
                "error_details": f"Error {i}",
                "context": {},
            })

        # レガシーフォーマットで検索
        results = adapter.query_failures()
        assert len(results) == 3
        assert all("task_id" in r for r in results)


class TestRCAAdapter:
    """RCA-Kaizenアダプターのテスト"""

    def test_convert_to_unified_format(self, temp_db):
        """RCA-Kaizenフォーマット → 統一フォーマット"""
        adapter = create_rca_adapter(temp_db)

        # RCA-Kaizenのstartup_issues.jsonフォーマット
        rca_data = {
            "timestamp": "2025-10-11T12:00:00",
            "issue_type": "port_conflict",
            "service_name": "codex",
            "description": "Port 8765 conflict with existing process",
            "severity": "ERROR",
            "resolution": "Changed port to 8766",
            "metadata": {
                "port": 8765,
                "process_id": 12345,
            },
        }

        unified_data = adapter.convert_to_unified_format(rca_data)

        assert unified_data["failure_type"] == "port_conflict:codex"
        assert unified_data["description"] == rca_data["description"]
        assert unified_data["severity"] == FailureSeverity.HIGH  # ERROR → HIGH
        assert unified_data["context"]["service_name"] == "codex"
        assert "service:codex" in unified_data["tags"]

    def test_convert_from_unified_format(self, temp_db):
        """統一フォーマット → RCA-Kaizenフォーマット"""
        adapter = create_rca_adapter(temp_db)

        # レコード作成
        rca_data = {
            "issue_type": "service_failure",
            "service_name": "serena",
            "description": "Serena startup timeout",
            "severity": "CRITICAL",
        }

        failure_id = adapter.record_failure(rca_data)

        # 取得して変換
        entry = temp_db.get_failure(failure_id)
        legacy_data = adapter.convert_from_unified_format(entry)

        assert legacy_data["issue_type"] == "service_failure"
        assert legacy_data["service_name"] == "serena"
        assert legacy_data["description"] == "Serena startup timeout"
        assert legacy_data["severity"] == "CRITICAL"

    def test_record_startup_issue(self, temp_db):
        """起動時問題を記録（RCA-Kaizen互換インターフェース）"""
        adapter = create_rca_adapter(temp_db)

        failure_id = adapter.record_startup_issue(
            issue_type="port_conflict",
            service_name="consultation_api",
            description="Port 8001 already in use",
            severity="WARNING",
            resolution="Used alternative port 8002",
            metadata={"port": 8001},
        )

        assert failure_id is not None

        entry = temp_db.get_failure(failure_id)
        assert entry.source == SourceSystem.RCA_KAIZEN
        assert "port_conflict" in entry.failure_type
        assert "consultation_api" in entry.failure_type


class TestPDCAAdapter:
    """PDCA Guardianアダプターのテスト"""

    def test_convert_to_unified_format(self, temp_db):
        """PDCA Guardianフォーマット → 統一フォーマット"""
        adapter = create_pdca_adapter(temp_db)

        # PDCA Guardianのfailed_patternsフォーマット
        pdca_data = {
            "pattern": "no_tests_pattern",
            "description": "Code changes without tests",
            "rule_violated": "RULE_103",
            "count": 5,
            "last_occurrence": "2025-10-11T13:00:00",
            "severity": "high",
            "context": {
                "file_path": "src/main.py",
            },
        }

        unified_data = adapter.convert_to_unified_format(pdca_data)

        assert unified_data["failure_type"] == "rule_violation:RULE_103"
        assert "[no_tests_pattern]" in unified_data["description"]
        assert unified_data["severity"] == FailureSeverity.HIGH
        assert unified_data["context"]["pattern"] == "no_tests_pattern"
        assert unified_data["context"]["count"] == 5
        assert "recurring" in unified_data["tags"]
        assert "rule:RULE_103" in unified_data["tags"]

    def test_convert_from_unified_format(self, temp_db):
        """統一フォーマット → PDCA Guardianフォーマット"""
        adapter = create_pdca_adapter(temp_db)

        # レコード作成
        pdca_data = {
            "pattern": "missing_docstring",
            "description": "Function without docstring",
            "rule_violated": "RULE_105",
            "count": 3,
            "severity": "medium",
        }

        failure_id = adapter.record_failure(pdca_data)

        # 取得して変換
        entry = temp_db.get_failure(failure_id)
        legacy_data = adapter.convert_from_unified_format(entry)

        assert legacy_data["pattern"] == "missing_docstring"
        assert legacy_data["rule_violated"] == "RULE_105"
        assert legacy_data["description"] == "Function without docstring"
        assert legacy_data["count"] == 3

    def test_record_rule_violation(self, temp_db):
        """ルール違反を記録（PDCA Guardian互換インターフェース）"""
        adapter = create_pdca_adapter(temp_db)

        failure_id = adapter.record_rule_violation(
            rule_violated="RULE_101",
            pattern="hardcoded_credentials",
            description="API key in source code",
            severity="critical",
            context={"file": "config.py", "line": 42},
        )

        assert failure_id is not None

        entry = temp_db.get_failure(failure_id)
        assert entry.source == SourceSystem.PDCA_GUARDIAN
        assert "RULE_101" in entry.failure_type
        assert entry.severity == FailureSeverity.CRITICAL


class TestAdapterIntegration:
    """アダプター統合テスト"""

    def test_cross_system_query(self, temp_db):
        """複数システム間のクエリ"""
        kairos_adapter = create_kairos_adapter(temp_db)
        rca_adapter = create_rca_adapter(temp_db)
        pdca_adapter = create_pdca_adapter(temp_db)

        # 各システムから記録
        kairos_adapter.record_failure({
            "task_id": "task-001",
            "task_description": "Task",
            "failure_type": "test",
            "error_details": "Error",
            "context": {},
        })

        rca_adapter.record_startup_issue(
            issue_type="test",
            service_name="test_service",
            description="Test issue",
        )

        pdca_adapter.record_rule_violation(
            rule_violated="TEST_RULE",
            pattern="test_pattern",
            description="Test violation",
        )

        # 統一DBから全件検索
        all_failures = temp_db.query_failures()
        assert len(all_failures) == 3

        # ソースシステムが異なることを確認
        sources = {f.source for f in all_failures}
        assert len(sources) == 3
        assert SourceSystem.KAIROS in sources
        assert SourceSystem.RCA_KAIZEN in sources
        assert SourceSystem.PDCA_GUARDIAN in sources

    def test_backward_compatibility(self, temp_db):
        """後方互換性テスト"""
        # 各アダプター作成
        kairos_adapter = create_kairos_adapter(temp_db)
        rca_adapter = create_rca_adapter(temp_db)
        pdca_adapter = create_pdca_adapter(temp_db)

        # レガシーフォーマットで記録
        kairos_id = kairos_adapter.record_failure({
            "task_id": "compat-test",
            "task_description": "Compatibility test",
            "failure_type": "test",
            "error_details": "Error",
            "context": {},
        })

        rca_id = rca_adapter.record_startup_issue(
            issue_type="test",
            service_name="test",
            description="Test",
        )

        pdca_id = pdca_adapter.record_rule_violation(
            rule_violated="TEST",
            pattern="test",
            description="Test",
        )

        # レガシーフォーマットで取得可能か確認
        kairos_entry = temp_db.get_failure(kairos_id)
        kairos_legacy = kairos_adapter.convert_from_unified_format(kairos_entry)
        assert "task_id" in kairos_legacy

        rca_entry = temp_db.get_failure(rca_id)
        rca_legacy = rca_adapter.convert_from_unified_format(rca_entry)
        assert "service_name" in rca_legacy

        pdca_entry = temp_db.get_failure(pdca_id)
        pdca_legacy = pdca_adapter.convert_from_unified_format(pdca_entry)
        assert "pattern" in pdca_legacy

    def test_linked_failures_across_systems(self, temp_db):
        """システム間の関連失敗リンク"""
        kairos_adapter = create_kairos_adapter(temp_db)
        rca_adapter = create_rca_adapter(temp_db)

        # 同じ問題を複数システムから記録
        kairos_id = kairos_adapter.record_failure({
            "task_id": "port-issue",
            "task_description": "Start service",
            "failure_type": "port_conflict",
            "error_details": "Port 8000 in use",
            "context": {},
        })

        rca_id = rca_adapter.record_startup_issue(
            issue_type="port_conflict",
            service_name="serena",
            description="Port 8000 conflict",
        )

        # リンク
        success = temp_db.link_related_failures([kairos_id, rca_id])
        assert success is True

        # 両方からリンクを確認
        kairos_entry = temp_db.get_failure(kairos_id)
        assert rca_id in kairos_entry.linked_records

        rca_entry = temp_db.get_failure(rca_id)
        assert kairos_id in rca_entry.linked_records


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
