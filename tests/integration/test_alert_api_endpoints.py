#!/usr/bin/env python3
"""
Integration Tests for Alert API Endpoints

Tests the REST API endpoints for alert management
"""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from src.unified_systems.api_server import app
from src.unified_systems.failure_database import FailureSeverity, SourceSystem


@pytest.fixture
def client():
    """Create FastAPI test client"""
    return TestClient(app)


@pytest.fixture
def sample_alert_rule():
    """Sample alert rule data"""
    return {
        "name": "Critical Failures",
        "description": "Alert on all critical failures",
        "sources": ["KAIROS"],
        "severities": ["CRITICAL"],
        "channels": ["slack"],
        "priority": 10,
        "enabled": True,
    }


# ============================================
# Alert Rule Management Tests
# ============================================

def test_list_alert_rules_empty(client):
    """Test listing alert rules when none exist"""
    response = client.get("/api/alerts/rules")

    assert response.status_code == 200
    rules = response.json()
    assert isinstance(rules, list)
    # May be empty or have default rules


def test_create_alert_rule(client, sample_alert_rule):
    """Test creating a new alert rule"""
    response = client.post("/api/alerts/rules", json=sample_alert_rule)

    assert response.status_code == 200
    rule = response.json()

    # Verify returned data
    assert rule["name"] == sample_alert_rule["name"]
    assert rule["description"] == sample_alert_rule["description"]
    assert rule["sources"] == sample_alert_rule["sources"]
    assert rule["severities"] == sample_alert_rule["severities"]
    assert rule["channels"] == sample_alert_rule["channels"]
    assert rule["priority"] == sample_alert_rule["priority"]
    assert rule["enabled"] == sample_alert_rule["enabled"]
    assert "id" in rule


def test_create_alert_rule_with_invalid_source(client):
    """Test creating alert rule with invalid source"""
    rule_data = {
        "name": "Test Rule",
        "description": "Test",
        "sources": ["INVALID_SOURCE"],
        "channels": ["slack"],
    }

    response = client.post("/api/alerts/rules", json=rule_data)
    assert response.status_code == 400


def test_create_alert_rule_with_invalid_severity(client):
    """Test creating alert rule with invalid severity"""
    rule_data = {
        "name": "Test Rule",
        "description": "Test",
        "severities": ["INVALID_SEVERITY"],
        "channels": ["slack"],
    }

    response = client.post("/api/alerts/rules", json=rule_data)
    assert response.status_code == 400


def test_get_alert_rules_after_creation(client, sample_alert_rule):
    """Test listing alert rules after creating one"""
    # Create rule
    create_response = client.post("/api/alerts/rules", json=sample_alert_rule)
    assert create_response.status_code == 200
    created_rule = create_response.json()

    # List rules
    list_response = client.get("/api/alerts/rules")
    assert list_response.status_code == 200
    rules = list_response.json()

    # Verify created rule is in list
    rule_ids = [r["id"] for r in rules]
    assert created_rule["id"] in rule_ids


def test_update_alert_rule(client, sample_alert_rule):
    """Test updating an alert rule"""
    # Create rule
    create_response = client.post("/api/alerts/rules", json=sample_alert_rule)
    rule = create_response.json()
    rule_id = rule["id"]

    # Update rule
    update_data = {
        "name": "Updated Name",
        "priority": 20,
        "enabled": False,
    }

    update_response = client.put(f"/api/alerts/rules/{rule_id}", json=update_data)
    assert update_response.status_code == 200

    updated_rule = update_response.json()
    assert updated_rule["name"] == "Updated Name"
    assert updated_rule["priority"] == 20
    assert updated_rule["enabled"] is False
    # Other fields should remain unchanged
    assert updated_rule["description"] == sample_alert_rule["description"]


def test_update_nonexistent_alert_rule(client):
    """Test updating a rule that doesn't exist"""
    update_data = {"name": "Updated"}

    response = client.put("/api/alerts/rules/nonexistent-id", json=update_data)
    assert response.status_code == 404


def test_toggle_alert_rule(client, sample_alert_rule):
    """Test toggling alert rule enabled status"""
    # Create rule (enabled by default)
    create_response = client.post("/api/alerts/rules", json=sample_alert_rule)
    rule = create_response.json()
    rule_id = rule["id"]
    assert rule["enabled"] is True

    # Toggle to disabled
    toggle_response = client.patch(f"/api/alerts/rules/{rule_id}/toggle")
    assert toggle_response.status_code == 200
    toggled_rule = toggle_response.json()
    assert toggled_rule["enabled"] is False

    # Toggle back to enabled
    toggle_response2 = client.patch(f"/api/alerts/rules/{rule_id}/toggle")
    assert toggle_response2.status_code == 200
    toggled_rule2 = toggle_response2.json()
    assert toggled_rule2["enabled"] is True


def test_delete_alert_rule(client, sample_alert_rule):
    """Test deleting an alert rule"""
    # Create rule
    create_response = client.post("/api/alerts/rules", json=sample_alert_rule)
    rule = create_response.json()
    rule_id = rule["id"]

    # Delete rule
    delete_response = client.delete(f"/api/alerts/rules/{rule_id}")
    assert delete_response.status_code == 200

    result = delete_response.json()
    assert result["message"] == "Alert rule deleted successfully"
    assert result["rule_id"] == rule_id

    # Verify rule is gone
    list_response = client.get("/api/alerts/rules")
    rules = list_response.json()
    rule_ids = [r["id"] for r in rules]
    assert rule_id not in rule_ids


def test_delete_nonexistent_alert_rule(client):
    """Test deleting a rule that doesn't exist"""
    response = client.delete("/api/alerts/rules/nonexistent-id")
    assert response.status_code == 404


# ============================================
# Alert History Tests
# ============================================

def test_get_alert_history_empty(client):
    """Test getting alert history when none exists"""
    response = client.get("/api/alerts/history")

    assert response.status_code == 200
    history = response.json()
    assert isinstance(history, list)
    # May be empty initially


def test_get_alert_history_with_limit(client):
    """Test getting alert history with limit parameter"""
    response = client.get("/api/alerts/history?limit=10")

    assert response.status_code == 200
    history = response.json()
    assert isinstance(history, list)
    assert len(history) <= 10


def test_get_alert_history_with_failure_id_filter(client):
    """Test getting alert history filtered by failure_id"""
    # Create a failure first
    failure_data = {
        "source_system": "KAIROS",
        "failure_type": "TestFailure",
        "description": "Test failure for history",
        "severity": "CRITICAL",
    }

    failure_response = client.post("/api/failures", json=failure_data)
    assert failure_response.status_code == 200
    failure = failure_response.json()
    failure_id = failure["id"]

    # Get history for this specific failure
    response = client.get(f"/api/alerts/history?failure_id={failure_id}")

    assert response.status_code == 200
    history = response.json()
    assert isinstance(history, list)

    # All returned history entries should match the failure_id
    for entry in history:
        assert entry["failure_id"] == failure_id


# ============================================
# Alert Statistics Tests
# ============================================

def test_get_alert_statistics(client):
    """Test getting alert statistics"""
    response = client.get("/api/alerts/statistics")

    assert response.status_code == 200
    stats = response.json()

    # Verify structure
    assert "total_alerts_sent" in stats
    assert "success_rate" in stats
    assert "by_channel" in stats
    assert "by_severity" in stats
    assert "recent_alerts" in stats

    # Verify types
    assert isinstance(stats["total_alerts_sent"], int)
    assert isinstance(stats["success_rate"], (int, float))
    assert isinstance(stats["by_channel"], dict)
    assert isinstance(stats["by_severity"], dict)
    assert isinstance(stats["recent_alerts"], int)

    # Verify ranges
    assert 0 <= stats["success_rate"] <= 100


# ============================================
# Test Alert Endpoint Tests
# ============================================

def test_send_test_alert_channel_not_found(client):
    """Test sending test alert to non-existent channel"""
    test_data = {
        "channel": "nonexistent-channel",
        "message": "Test message",
    }

    response = client.post("/api/alerts/test", json=test_data)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_send_test_alert_without_message(client):
    """Test sending test alert without message (should use default)"""
    test_data = {
        "channel": "slack",  # May not exist, but tests default message
    }

    response = client.post("/api/alerts/test", json=test_data)

    # Will fail because channel doesn't exist, but validates request format
    assert response.status_code in [404, 500]


# ============================================
# End-to-End Workflow Tests
# ============================================

def test_complete_alert_rule_lifecycle(client):
    """Test complete lifecycle: create, update, toggle, delete"""
    # 1. Create
    rule_data = {
        "name": "Lifecycle Test Rule",
        "description": "Testing complete lifecycle",
        "severities": ["HIGH", "CRITICAL"],
        "channels": ["slack"],
        "priority": 5,
    }

    create_response = client.post("/api/alerts/rules", json=rule_data)
    assert create_response.status_code == 200
    rule = create_response.json()
    rule_id = rule["id"]

    # 2. Verify it's in the list
    list_response = client.get("/api/alerts/rules")
    rules = list_response.json()
    assert any(r["id"] == rule_id for r in rules)

    # 3. Update
    update_response = client.put(
        f"/api/alerts/rules/{rule_id}",
        json={"priority": 10}
    )
    assert update_response.status_code == 200
    assert update_response.json()["priority"] == 10

    # 4. Toggle
    toggle_response = client.patch(f"/api/alerts/rules/{rule_id}/toggle")
    assert toggle_response.status_code == 200
    assert toggle_response.json()["enabled"] is False

    # 5. Delete
    delete_response = client.delete(f"/api/alerts/rules/{rule_id}")
    assert delete_response.status_code == 200

    # 6. Verify it's gone
    list_response2 = client.get("/api/alerts/rules")
    rules2 = list_response2.json()
    assert not any(r["id"] == rule_id for r in rules2)


def test_alert_rule_filtering(client):
    """Test creating rules with different filters"""
    # Rule 1: Source filter
    rule1 = client.post("/api/alerts/rules", json={
        "name": "KAIROS Only",
        "description": "Only KAIROS failures",
        "sources": ["KAIROS"],
        "channels": ["slack"],
    })
    assert rule1.status_code == 200

    # Rule 2: Severity filter
    rule2 = client.post("/api/alerts/rules", json={
        "name": "Critical Only",
        "description": "Only CRITICAL failures",
        "severities": ["CRITICAL"],
        "channels": ["discord"],
    })
    assert rule2.status_code == 200

    # Rule 3: Multiple filters
    rule3 = client.post("/api/alerts/rules", json={
        "name": "KAIROS Critical",
        "description": "KAIROS CRITICAL failures",
        "sources": ["KAIROS"],
        "severities": ["CRITICAL"],
        "channels": ["slack", "discord"],
        "priority": 20,
    })
    assert rule3.status_code == 200

    # Verify all created
    list_response = client.get("/api/alerts/rules")
    rules = list_response.json()
    assert len(rules) >= 3


# ============================================
# Input Validation Tests
# ============================================

def test_create_rule_missing_required_fields(client):
    """Test creating rule without required fields"""
    # Missing 'name'
    response1 = client.post("/api/alerts/rules", json={
        "description": "Test",
        "channels": ["slack"],
    })
    assert response1.status_code == 422  # Validation error

    # Missing 'description'
    response2 = client.post("/api/alerts/rules", json={
        "name": "Test",
        "channels": ["slack"],
    })
    assert response2.status_code == 422


def test_create_rule_with_cooldown(client):
    """Test creating rule with cooldown setting"""
    rule_data = {
        "name": "Cooldown Rule",
        "description": "Rule with cooldown",
        "channels": ["slack"],
        "cooldown_seconds": 300,  # 5 minutes
    }

    response = client.post("/api/alerts/rules", json=rule_data)
    assert response.status_code == 200

    rule = response.json()
    assert rule["cooldown_seconds"] == 300


def test_create_rule_with_tag_patterns(client):
    """Test creating rule with tag patterns"""
    rule_data = {
        "name": "Tag Pattern Rule",
        "description": "Rule with tag patterns",
        "tag_patterns": ["production", "api-*", "critical-*"],
        "channels": ["slack"],
    }

    response = client.post("/api/alerts/rules", json=rule_data)
    assert response.status_code == 200

    rule = response.json()
    assert rule["tag_patterns"] == rule_data["tag_patterns"]
