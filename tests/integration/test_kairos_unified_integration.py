#!/usr/bin/env python3
"""
KAIROS LearningEngine UnifiedFailureDatabase Integration Tests

Tests the dual-write functionality and cross-system issue detection.
"""

import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.kairos.learning_engine import LearningEngine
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
    kairos_dir = Path(temp_dir) / ".kairos"
    kairos_dir.mkdir()
    unified_db_dir = Path(temp_dir) / ".unified_db"
    # Don't create .unified_db - let the engine create it

    yield temp_dir, kairos_dir, unified_db_dir

    # Cleanup - reset singleton
    from src.unified_systems import failure_database
    failure_database._database = None

    shutil.rmtree(temp_dir)


@pytest.fixture
def learning_engine(temp_project):
    """Create LearningEngine instance"""
    temp_dir, kairos_dir, _ = temp_project
    return LearningEngine(str(kairos_dir), str(temp_dir))


def test_dual_write_functionality(learning_engine, temp_project):
    """Test that failures are written to both legacy and unified systems"""
    temp_dir, kairos_dir, unified_db_dir = temp_project

    # Record a failure
    learning_engine.learn_from_failure(
        task_description="Deploy Serena MCP",
        error_type="port_conflict",
        error_details="Port 8000 already in use",
        context={"port": 8000, "service": "serena"},
    )

    # Verify legacy storage
    legacy_file = kairos_dir / "learning_data.json"
    assert legacy_file.exists(), "Legacy learning_data.json should exist"

    import json

    with open(legacy_file) as f:
        legacy_data = json.load(f)

    assert "failure_patterns" in legacy_data
    assert len(legacy_data["failure_patterns"]) == 1

    # Verify UnifiedFailureDatabase storage
    if learning_engine.unified_db:
        failures = learning_engine.unified_db.query_failures(
            source=SourceSystem.KAIROS, failure_type="port_conflict"
        )
        assert len(failures) > 0, "Failure should be recorded in UnifiedDB"
        assert failures[0].description.startswith("Deploy Serena MCP")


def test_cross_system_issue_detection(learning_engine, temp_project):
    """Test that check_for_known_issues detects issues from other systems"""
    temp_dir, _, _ = temp_project

    if not learning_engine.unified_db:
        pytest.skip("UnifiedFailureDatabase not available")

    # Simulate a failure from RCA-Kaizen system
    learning_engine.unified_db.record_failure(
        source_system=SourceSystem.RCA_KAIZEN,
        failure_type="service_startup_failure",
        description="Serena MCP failed to start due to port conflict",
        severity=FailureSeverity.HIGH,
        context={"service": "serena", "port": 8000},
        tags=["port_issue", "serena"],
    )

    # Now check for known issues with a similar task
    result = learning_engine.check_for_known_issues(
        task_description="Start Serena MCP service",
        context={"service": "serena"},
    )

    # Should detect the cross-system issue
    assert result["has_warnings"] is True
    assert len(result["warnings"]) > 0

    # Find the cross-system warning
    cross_system_warnings = [
        w for w in result["warnings"] if w.get("source") == "rca_kaizen"
    ]
    assert len(cross_system_warnings) > 0, "Should detect RCA-Kaizen issue"


def test_backward_compatibility_without_unified_db(temp_project):
    """Test that LearningEngine works without UnifiedFailureDatabase"""
    temp_dir, kairos_dir, _ = temp_project

    # Remove UnifiedDB directory to simulate unavailable state
    unified_db_dir = Path(temp_dir) / ".unified_db"
    if unified_db_dir.exists():
        shutil.rmtree(unified_db_dir)

    # Create engine - should work without UnifiedDB
    engine = LearningEngine(str(kairos_dir), str(temp_dir))

    # Record failure - should work with legacy system only
    engine.learn_from_failure(
        task_description="Test task",
        error_type="test_error",
        error_details="Test error details",
    )

    # Verify legacy storage works
    legacy_file = kairos_dir / "learning_data.json"
    assert legacy_file.exists()

    import json

    with open(legacy_file) as f:
        legacy_data = json.load(f)

    assert "failure_patterns" in legacy_data


def test_recurring_failure_tracking(learning_engine):
    """Test that recurring failures are tracked correctly in both systems"""

    # Record same failure multiple times
    for i in range(3):
        learning_engine.learn_from_failure(
            task_description="Start service",
            error_type="timeout",
            error_details=f"Service timeout attempt {i+1}",
        )

    # Check legacy system
    pattern_key = learning_engine._generate_pattern_key("Start service", "timeout")
    assert pattern_key in learning_engine.learning_data["failure_patterns"]
    pattern = learning_engine.learning_data["failure_patterns"][pattern_key]
    assert pattern["occurrence_count"] == 3

    # Check UnifiedDB (all 3 entries should be recorded)
    if learning_engine.unified_db:
        failures = learning_engine.unified_db.query_failures(
            source=SourceSystem.KAIROS, failure_type="timeout"
        )
        assert (
            len(failures) == 3
        ), "All 3 failures should be recorded separately in UnifiedDB"


def test_statistics_integration(learning_engine):
    """Test that statistics are correctly updated"""

    initial_stats = learning_engine.get_stats()
    initial_patterns = initial_stats["patterns_learned"]

    # Record some failures
    learning_engine.learn_from_failure(
        task_description="Task 1", error_type="error1", error_details="Details 1"
    )
    learning_engine.learn_from_failure(
        task_description="Task 2", error_type="error2", error_details="Details 2"
    )

    # Check updated stats
    updated_stats = learning_engine.get_stats()
    assert updated_stats["patterns_learned"] == initial_patterns + 2
    assert updated_stats["rca_enabled"] == learning_engine.rca_available


def test_graceful_degradation_on_unified_db_error(learning_engine, monkeypatch):
    """Test that errors in UnifiedDB don't break LearningEngine"""

    if not learning_engine.unified_adapter:
        pytest.skip("UnifiedDB adapter not available")

    # Monkeypatch the adapter to raise an error
    def mock_record_failure(*args, **kwargs):
        raise Exception("Simulated UnifiedDB error")

    monkeypatch.setattr(
        learning_engine.unified_adapter, "record_failure", mock_record_failure
    )

    # Should not raise exception, should log warning instead
    try:
        learning_engine.learn_from_failure(
            task_description="Test task",
            error_type="test_error",
            error_details="Test details",
        )
    except Exception as e:
        pytest.fail(f"Should not raise exception on UnifiedDB error: {e}")

    # Verify legacy system still works
    assert len(learning_engine.learning_data["failure_patterns"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
