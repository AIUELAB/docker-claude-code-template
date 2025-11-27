#!/usr/bin/env python3
"""
RCA-Kaizen StartupIssueTracker UnifiedFailureDatabase Integration Tests

Tests the dual-write functionality and cross-system resolution suggestions.
"""

import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.rca_kaizen.startup_issue_tracker import StartupIssueTracker, get_tracker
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
    rca_dir = Path(temp_dir) / ".rca_kaizen"
    rca_dir.mkdir()
    unified_db_dir = Path(temp_dir) / ".unified_db"
    # Don't create .unified_db - let the tracker create it

    yield temp_dir, rca_dir, unified_db_dir

    # Cleanup - reset singleton
    from src.unified_systems import failure_database
    failure_database._database = None

    shutil.rmtree(temp_dir)


@pytest.fixture
def issue_tracker(temp_project):
    """Create StartupIssueTracker instance"""
    temp_dir, _, _ = temp_project
    return StartupIssueTracker(str(temp_dir))


def test_dual_write_functionality(issue_tracker, temp_project):
    """Test that issues are written to both legacy and unified systems"""
    temp_dir, rca_dir, _ = temp_project

    # Record an issue
    issue_tracker.record_issue(
        issue_type="port_conflict",
        service_name="serena",
        description="Port 8000 already in use by another process",
        severity="ERROR",
        metadata={"port": 8000, "process_id": 12345},
    )

    # Verify legacy storage
    legacy_file = rca_dir / "startup_issues.json"
    assert legacy_file.exists(), "Legacy startup_issues.json should exist"

    import json

    with open(legacy_file) as f:
        legacy_data = json.load(f)

    assert len(legacy_data) == 1
    assert legacy_data[0]["issue_type"] == "port_conflict"
    assert legacy_data[0]["service_name"] == "serena"

    # Verify UnifiedFailureDatabase storage
    if issue_tracker.unified_db:
        # RCA adapter creates failure_type as "{issue_type}:{service_name}"
        failures = issue_tracker.unified_db.query_failures(
            source=SourceSystem.RCA_KAIZEN, failure_type="port_conflict:serena"
        )
        assert len(failures) > 0, "Issue should be recorded in UnifiedDB"
        assert "serena" in failures[0].description.lower() or "serena" in failures[0].failure_type


def test_cross_system_resolution_suggestions(issue_tracker, temp_project):
    """Test that get_suggested_resolutions includes cross-system suggestions"""
    temp_dir, _, _ = temp_project

    if not issue_tracker.unified_db:
        pytest.skip("UnifiedFailureDatabase not available")

    # Simulate a resolved failure from KAIROS system
    failure_id = issue_tracker.unified_db.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="port_conflict",
        description="Port conflict resolved by changing port number",
        severity=FailureSeverity.HIGH,
        context={"port": 8000},
        tags=["port_issue", "service:serena"],
    )

    # Update to resolved status with resolution details
    issue_tracker.unified_db.update_resolution_status(
        failure_id,
        ResolutionStatus.RESOLVED,
        "Changed port from 8000 to 8001 in configuration",
    )

    # Now get suggested resolutions for similar issue
    suggestions = issue_tracker.get_suggested_resolutions(
        issue_type="port_conflict", service_name="serena"
    )

    # Should include both legacy and cross-system suggestions
    assert len(suggestions) > 0

    # Find cross-system suggestion from KAIROS
    kairos_suggestions = [s for s in suggestions if "[kairos]" in s.lower()]
    assert len(kairos_suggestions) > 0, "Should have suggestion from KAIROS"


def test_backward_compatibility_without_unified_db(temp_project):
    """Test that StartupIssueTracker works without UnifiedFailureDatabase"""
    temp_dir, rca_dir, _ = temp_project

    # Remove UnifiedDB directory
    unified_db_dir = Path(temp_dir) / ".unified_db"
    if unified_db_dir.exists():
        shutil.rmtree(unified_db_dir)

    # Create tracker - should work without UnifiedDB
    tracker = StartupIssueTracker(str(temp_dir))

    # Record issue - should work with legacy system only
    tracker.record_issue(
        issue_type="test_issue",
        service_name="test_service",
        description="Test description",
    )

    # Verify legacy storage works
    legacy_file = rca_dir / "startup_issues.json"
    assert legacy_file.exists()

    import json

    with open(legacy_file) as f:
        legacy_data = json.load(f)

    assert len(legacy_data) == 1


def test_pattern_learning_with_unified_db(issue_tracker):
    """Test that pattern learning works with UnifiedDB integration"""

    # Record same issue multiple times
    for i in range(3):
        issue_tracker.record_issue(
            issue_type="service_failure",
            service_name="codex",
            description=f"Service failed to start attempt {i+1}",
            severity="WARNING",
        )

    # Check legacy pattern learning
    pattern_key = "service_failure:codex"
    assert pattern_key in issue_tracker.patterns
    assert issue_tracker.patterns[pattern_key]["count"] == 3

    # Check UnifiedDB (all 3 should be recorded)
    if issue_tracker.unified_db:
        # RCA adapter creates failure_type as "{issue_type}:{service_name}"
        failures = issue_tracker.unified_db.query_failures(
            source=SourceSystem.RCA_KAIZEN,
            failure_type="service_failure:codex",
        )
        assert len(failures) == 3


def test_recurring_issue_detection(issue_tracker):
    """Test that recurring issues are detected correctly"""

    # Record same issue 5 times to trigger recurring detection
    for i in range(5):
        issue_tracker.record_issue(
            issue_type="timeout",
            service_name="pdca",
            description=f"Service timeout occurrence {i+1}",
        )

    # Should detect as recurring (threshold default is 3)
    is_recurring = issue_tracker.check_recurring_issue(
        issue_type="timeout", service_name="pdca", threshold=3
    )
    assert is_recurring is True


def test_graceful_degradation_on_unified_db_error(issue_tracker, monkeypatch):
    """Test that errors in UnifiedDB don't break StartupIssueTracker"""

    if not issue_tracker.unified_adapter:
        pytest.skip("UnifiedDB adapter not available")

    # Monkeypatch the adapter to raise an error
    def mock_record_startup_issue(*args, **kwargs):
        raise Exception("Simulated UnifiedDB error")

    monkeypatch.setattr(
        issue_tracker.unified_adapter,
        "record_startup_issue",
        mock_record_startup_issue,
    )

    # Should not raise exception
    try:
        issue_tracker.record_issue(
            issue_type="test_issue",
            service_name="test_service",
            description="Test description",
        )
    except Exception as e:
        pytest.fail(f"Should not raise exception on UnifiedDB error: {e}")

    # Verify legacy system still works
    assert len(issue_tracker.issues) > 0


def test_resolution_tracking_integration(issue_tracker):
    """Test that resolutions are tracked in both systems"""

    resolution_text = "Fixed by restarting the service"

    # Record issue with resolution
    issue_tracker.record_issue(
        issue_type="service_hang",
        service_name="serena",
        description="Service became unresponsive",
        severity="ERROR",
        resolution=resolution_text,
    )

    # Check legacy pattern learning includes resolution
    pattern_key = "service_hang:serena"
    assert pattern_key in issue_tracker.patterns
    assert resolution_text in issue_tracker.patterns[pattern_key]["resolutions"]

    # Check UnifiedDB has the failure recorded
    if issue_tracker.unified_db:
        # RCA adapter creates failure_type as "{issue_type}:{service_name}"
        failures = issue_tracker.unified_db.query_failures(
            source=SourceSystem.RCA_KAIZEN, failure_type="service_hang:serena"
        )
        assert len(failures) > 0


def test_global_tracker_singleton(temp_project):
    """Test that get_tracker returns singleton instance"""
    temp_dir, _, _ = temp_project

    tracker1 = get_tracker(str(temp_dir))
    tracker2 = get_tracker(str(temp_dir))

    # Should be the same instance
    assert tracker1 is tracker2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
