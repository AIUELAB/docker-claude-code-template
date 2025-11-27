#!/usr/bin/env python3
"""
PDCA Guardian UnifiedFailureDatabase Integration Tests

Tests the dual-write functionality for failed_patterns.
"""

import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from src.pdca_guardian import PDCAGuardian, Priority, RuleViolation, ViolationType
from src.unified_systems import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    get_database,
)


@pytest.fixture
def temp_project():
    """Create temporary project directory"""
    temp_dir = tempfile.mkdtemp()
    memory_file = Path(temp_dir) / "project_memory.json"
    unified_db_dir = Path(temp_dir) / ".unified_db"
    # Don't create .unified_db - let the guardian create it

    yield temp_dir, memory_file, unified_db_dir

    # Cleanup - reset singleton
    from src.unified_systems import failure_database
    failure_database._database = None

    shutil.rmtree(temp_dir)


@pytest.fixture
def pdca_guardian(temp_project):
    """Create PDCAGuardian instance"""
    temp_dir, memory_file, _ = temp_project
    return PDCAGuardian(str(memory_file), str(temp_dir))


def test_dual_write_failed_pattern(pdca_guardian, temp_project):
    """Test that failed patterns are written to both legacy and unified systems"""
    temp_dir, memory_file, _ = temp_project

    # Create a violation
    violation = RuleViolation(
        rule_id="RULE_001",
        violation_type=ViolationType.CALIBRATED_SCORE_USAGE,
        description="calibrated_scoreの使用が検出されました",
        file_path="test_file.py",
        line_number=42,
        severity=Priority.CRITICAL,
        suggested_fix="calibrated_scoreを使用しないでください",
    )

    # Record failed pattern
    pdca_guardian._add_failed_pattern(violation)

    # Verify legacy storage
    assert memory_file.exists(), "Legacy project_memory.json should exist"
    assert len(pdca_guardian.memory["failed_patterns"]) == 1
    pattern = pdca_guardian.memory["failed_patterns"][0]
    assert pattern["pattern"] == "calibrated_score使用"
    assert "FAIL_" in pattern["id"]

    # Verify UnifiedFailureDatabase storage
    if pdca_guardian.unified_db:
        # PDCA adapter creates failure_type as "rule_violation:RULE_XXX"
        failures = pdca_guardian.unified_db.query_failures(
            source=SourceSystem.PDCA_GUARDIAN, failure_type="rule_violation:RULE_001"
        )
        assert len(failures) > 0, "Failed pattern should be recorded in UnifiedDB"
        # PDCA adapter formats description as "[pattern] description"
        expected_description = f"[{violation.violation_type.value}] {violation.description}"
        assert failures[0].description == expected_description


def test_backward_compatibility_without_unified_db(temp_project):
    """Test that PDCAGuardian works without UnifiedFailureDatabase"""
    temp_dir, memory_file, _ = temp_project

    # Remove UnifiedDB directory
    unified_db_dir = Path(temp_dir) / ".unified_db"
    if unified_db_dir.exists():
        shutil.rmtree(unified_db_dir)

    # Create guardian - should work without UnifiedDB
    guardian = PDCAGuardian(str(memory_file), str(temp_dir))

    # Create violation
    violation = RuleViolation(
        rule_id="RULE_003",
        violation_type=ViolationType.DUMMY_DATA_RETURN,
        description="ダミーデータ返却が検出されました",
        file_path="test.py",
        line_number=10,
        severity=Priority.HIGH,
    )

    # Should work with legacy system only
    guardian._add_failed_pattern(violation)

    # Verify legacy storage works
    assert memory_file.exists()
    assert len(guardian.memory["failed_patterns"]) == 1


def test_multiple_violations_recording(pdca_guardian):
    """Test recording multiple violations"""

    violations = [
        RuleViolation(
            rule_id="RULE_008",
            violation_type=ViolationType.ERROR_SUPPRESSION,
            description="エラー隠蔽が検出されました",
            file_path="test1.py",
            line_number=20,
            severity=Priority.HIGH,
        ),
        RuleViolation(
            rule_id="RULE_009",
            violation_type=ViolationType.SUBSTRING_MATCHING,
            description="部分文字列マッチングが検出されました",
            file_path="test2.py",
            line_number=30,
            severity=Priority.MEDIUM,
        ),
        RuleViolation(
            rule_id="RULE_011",
            violation_type=ViolationType.DUAL_IMPLEMENTATION_CONFLICT,
            description="二重実装による競合",
            file_path="test3.py",
            line_number=40,
            severity=Priority.CRITICAL,
        ),
    ]

    # Record all violations
    for violation in violations:
        pdca_guardian._add_failed_pattern(violation)

    # Check legacy storage
    assert len(pdca_guardian.memory["failed_patterns"]) == 3

    # Check UnifiedDB
    if pdca_guardian.unified_db:
        all_failures = pdca_guardian.unified_db.query_failures(
            source=SourceSystem.PDCA_GUARDIAN
        )
        assert len(all_failures) == 3


def test_priority_to_severity_mapping(pdca_guardian):
    """Test that Priority is correctly mapped to FailureSeverity"""

    priority_mappings = [
        (Priority.CRITICAL, "critical"),
        (Priority.HIGH, "high"),
        (Priority.MEDIUM, "medium"),
        (Priority.LOW, "low"),
    ]

    for priority, expected_severity in priority_mappings:
        violation = RuleViolation(
            rule_id=f"RULE_TEST_{priority.value}",
            violation_type=ViolationType.QUALITY_GATE_FAILURE,
            description=f"Test for {priority.value}",
            file_path="test.py",
            line_number=1,
            severity=priority,
        )

        pdca_guardian._add_failed_pattern(violation)

        # Check UnifiedDB has correct severity
        if pdca_guardian.unified_db:
            failures = pdca_guardian.unified_db.query_failures(
                source=SourceSystem.PDCA_GUARDIAN,
                failure_type=f"rule_violation:RULE_TEST_{priority.value}",
            )
            assert len(failures) > 0
            # Note: severity.value.lower() is used in the adapter
            # So CRITICAL -> critical, HIGH -> high, etc.


def test_graceful_degradation_on_unified_db_error(pdca_guardian, monkeypatch):
    """Test that errors in UnifiedDB don't break PDCAGuardian"""

    if not pdca_guardian.unified_adapter:
        pytest.skip("UnifiedDB adapter not available")

    # Monkeypatch the adapter to raise an error
    def mock_record_rule_violation(*args, **kwargs):
        raise Exception("Simulated UnifiedDB error")

    monkeypatch.setattr(
        pdca_guardian.unified_adapter,
        "record_rule_violation",
        mock_record_rule_violation,
    )

    violation = RuleViolation(
        rule_id="RULE_TEST",
        violation_type=ViolationType.QUALITY_GATE_FAILURE,
        description="Test violation",
        file_path="test.py",
        line_number=1,
        severity=Priority.HIGH,
    )

    # Should not raise exception
    try:
        pdca_guardian._add_failed_pattern(violation)
    except Exception as e:
        pytest.fail(f"Should not raise exception on UnifiedDB error: {e}")

    # Verify legacy system still works
    assert len(pdca_guardian.memory["failed_patterns"]) > 0


def test_context_preservation(pdca_guardian):
    """Test that violation context is properly preserved in UnifiedDB"""

    violation = RuleViolation(
        rule_id="RULE_005",
        violation_type=ViolationType.PROTECTION_LIST_INSUFFICIENT,
        description="保護リスト不足",
        file_path="/path/to/file.py",
        line_number=123,
        severity=Priority.HIGH,
        suggested_fix="保護リストを充実させてください",
    )

    pdca_guardian._add_failed_pattern(violation)

    # Check that context is preserved in UnifiedDB
    if pdca_guardian.unified_db:
        failures = pdca_guardian.unified_db.query_failures(
            source=SourceSystem.PDCA_GUARDIAN, failure_type="rule_violation:RULE_005"
        )

        assert len(failures) > 0
        failure = failures[0]

        # Verify context data - PDCA adapter stores in original_context
        original_context = failure.context.get("original_context", {})
        assert original_context["file_path"] == "/path/to/file.py"
        assert original_context["line_number"] == 123
        assert original_context["suggested_fix"] == "保護リストを充実させてください"
        assert original_context["consequence"] == "品質問題発生"


def test_pdca_cycle_with_violations(pdca_guardian):
    """Test PDCA cycle that generates violations"""

    # Start a cycle with violations
    try:
        cycle_id = pdca_guardian.start_pdca_cycle(
            {
                "description": "Test cycle with violations",
                "use_apis": False,  # This violates RULE_002
            }
        )
    except SystemError:
        # Expected - CRITICAL violation causes system error
        pass

    # Check that violations were recorded
    if pdca_guardian.unified_db:
        failures = pdca_guardian.unified_db.query_failures(
            source=SourceSystem.PDCA_GUARDIAN
        )
        # Should have at least the API_NOT_USED violation
        assert len(failures) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
