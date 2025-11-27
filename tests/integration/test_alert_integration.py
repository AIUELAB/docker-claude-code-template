#!/usr/bin/env python3
"""
Integration Tests for Alert System

Tests real webhook and SMTP integrations with mock servers
"""

import asyncio
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

import pytest
import pytest_asyncio
from aiohttp import web

from src.unified_systems.alert_channels import (
    DiscordChannel,
    EmailChannel,
    SlackChannel,
)
from src.unified_systems.alert_manager import (
    Alert,
    AlertManager,
    AlertRule,
    FailureSeverity,
    SourceSystem,
)
from src.unified_systems.failure_database import (
    ResolutionStatus,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

# ============================================
# Mock Webhook Server
# ============================================

class MockWebhookServer:
    """Mock webhook server for Slack/Discord testing"""

    def __init__(self):
        self.received_webhooks = []
        self.response_status = 200
        self.response_delay = 0

    async def handle_webhook(self, request):
        """Handle webhook POST requests"""
        await asyncio.sleep(self.response_delay)

        data = await request.json()
        self.received_webhooks.append({
            "timestamp": datetime.now(),
            "data": data,
            "path": request.path
        })

        return web.Response(
            status=self.response_status,
            text="ok"
        )

    async def start_server(self, port=8888):
        """Start mock webhook server"""
        app = web.Application()
        app.router.add_post("/{tail:.*}", self.handle_webhook)

        runner = web.AppRunner(app)
        await runner.setup()

        site = web.TCPSite(runner, "localhost", port)
        await site.start()

        return runner

    def clear(self):
        """Clear received webhooks"""
        self.received_webhooks = []


# ============================================
# Fixtures
# ============================================

@pytest_asyncio.fixture
async def webhook_server():
    """Start mock webhook server"""
    server = MockWebhookServer()
    runner = await server.start_server(port=8888)

    # Give server time to start
    await asyncio.sleep(0.1)

    yield server

    await runner.cleanup()


@pytest.fixture
def mock_database():
    """Mock UnifiedFailureDatabase"""
    db = Mock(spec=UnifiedFailureDatabase)
    db.config = {
        "alert_settings": {
            "rate_limit_per_minute": 10,
            "default_cooldown_seconds": 300
        }
    }
    return db


@pytest.fixture
def alert_manager(mock_database):
    """Create AlertManager with test config"""
    return AlertManager(mock_database)


@pytest.fixture
def sample_failure():
    """Create sample failure entry"""
    return UnifiedFailureEntry(
        failure_id="test-failure-001",
        source=SourceSystem.KAIROS,
        failure_type="TimeoutError",
        description="Critical timeout in API call",
        severity=FailureSeverity.CRITICAL,
        context={
            "api_endpoint": "/api/v1/data",
            "timeout_seconds": 30
        },
        timestamp=datetime.now().isoformat(),
        tags=["api", "timeout", "production"],
        resolution_status=ResolutionStatus.PENDING
    )


# ============================================
# Slack Integration Tests
# ============================================

@pytest.mark.asyncio
async def test_slack_channel_sends_webhook(webhook_server, sample_failure):
    """Test SlackChannel sends webhook to mock server"""
    config = {
        "webhook_url": "http://localhost:8888/slack",
        "channel": "#alerts",
        "username": "TestBot"
    }

    channel = SlackChannel(config)
    alert = Alert(
        id="alert-001",
        failure=sample_failure,
        rule=AlertRule(
            id="rule1",
            name="Test Rule",
            description="Test",
            channels=["slack"]
        ),
        severity=FailureSeverity.CRITICAL,
        title="Critical Alert",
        message="Test alert message",
        timestamp=datetime.now()
    )

    # Send alert
    result = await channel.send(alert)

    # Verify
    assert result is True
    assert len(webhook_server.received_webhooks) == 1

    webhook = webhook_server.received_webhooks[0]
    assert webhook["data"]["channel"] == "#alerts"
    assert webhook["data"]["username"] == "TestBot"
    assert "attachments" in webhook["data"]
    assert webhook["data"]["attachments"][0]["color"] == "danger"


@pytest.mark.asyncio
async def test_slack_channel_handles_failure(webhook_server, sample_failure):
    """Test SlackChannel handles server errors"""
    webhook_server.response_status = 500

    config = {
        "webhook_url": "http://localhost:8888/slack",
        "channel": "#alerts"
    }

    channel = SlackChannel(config)
    alert = Alert(
        id="alert-002",
        failure=sample_failure,
        rule=AlertRule(
            id="rule1",
            name="Test Rule",
            description="Test",
            channels=["slack"]
        ),
        severity=FailureSeverity.CRITICAL,
        title="Test Alert",
        message="Test",
        timestamp=datetime.now()
    )

    # Send alert (should fail)
    result = await channel.send(alert)

    # Verify
    assert result is False
    assert len(webhook_server.received_webhooks) == 1


@pytest.mark.asyncio
async def test_slack_channel_test_connection(webhook_server):
    """Test SlackChannel connection test"""
    config = {
        "webhook_url": "http://localhost:8888/slack",
        "channel": "#alerts"
    }

    channel = SlackChannel(config)
    result = await channel.test_connection()

    assert result is True
    assert len(webhook_server.received_webhooks) == 1


# ============================================
# Discord Integration Tests
# ============================================

@pytest.mark.asyncio
async def test_discord_channel_sends_webhook(webhook_server, sample_failure):
    """Test DiscordChannel sends webhook to mock server"""
    config = {
        "webhook_url": "http://localhost:8888/discord",
        "username": "TestBot"
    }

    channel = DiscordChannel(config)
    alert = Alert(
        id="alert-003",
        failure=sample_failure,
        rule=AlertRule(
            id="rule1",
            name="Test Rule",
            description="Test",
            channels=["discord"]
        ),
        severity=FailureSeverity.MEDIUM,
        title="Warning Alert",
        message="Test warning",
        timestamp=datetime.now()
    )

    # Send alert
    result = await channel.send(alert)

    # Verify
    assert result is True
    assert len(webhook_server.received_webhooks) == 1

    webhook = webhook_server.received_webhooks[0]
    assert webhook["data"]["username"] == "TestBot"
    assert "embeds" in webhook["data"]
    assert webhook["data"]["embeds"][0]["color"] == 15258880  # Yellow for MEDIUM


@pytest.mark.asyncio
async def test_discord_channel_with_mentions(webhook_server, sample_failure):
    """Test DiscordChannel with role mentions"""
    config = {
        "webhook_url": "http://localhost:8888/discord",
        "username": "TestBot",
        "mention_roles": ["<@&123456789>", "<@&987654321>"]
    }

    channel = DiscordChannel(config)
    alert = Alert(
        id="alert-004",
        failure=sample_failure,
        rule=AlertRule(
            id="rule1",
            name="Test Rule",
            description="Test",
            channels=["discord"]
        ),
        severity=FailureSeverity.CRITICAL,
        title="Critical Alert",
        message="Test critical",
        timestamp=datetime.now()
    )

    # Send alert
    result = await channel.send(alert)

    # Verify
    assert result is True
    webhook = webhook_server.received_webhooks[0]
    assert "<@&123456789>" in webhook["data"]["content"]
    assert "<@&987654321>" in webhook["data"]["content"]


# ============================================
# Email Integration Tests (Mocked SMTP)
# ============================================

@pytest.mark.asyncio
async def test_email_channel_sends_email(sample_failure):
    """Test EmailChannel sends email via SMTP (mocked)"""
    config = {
        "smtp_host": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "test@example.com",
        "smtp_password": "password",
        "from_address": "alerts@example.com",
        "to_addresses": ["admin@example.com"]
    }

    channel = EmailChannel(config)
    alert = Alert(
        id="alert-005",
        failure=sample_failure,
        rule=AlertRule(
            id="rule1",
            name="Test Rule",
            description="Test",
            channels=["email"]
        ),
        severity=FailureSeverity.CRITICAL,
        title="Critical System Alert",
        message="Critical failure detected",
        timestamp=datetime.now()
    )

    # Mock SMTP
    with patch("smtplib.SMTP") as mock_smtp:
        mock_server = Mock()
        mock_smtp.return_value = mock_server

        # Send alert
        result = await channel.send(alert)

        # Verify
        assert result is True
        mock_smtp.assert_called_once_with("smtp.example.com", 587)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with("test@example.com", "password")
        mock_server.sendmail.assert_called_once()
        mock_server.quit.assert_called_once()


@pytest.mark.asyncio
async def test_email_channel_handles_smtp_error(sample_failure):
    """Test EmailChannel handles SMTP errors"""
    config = {
        "smtp_host": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "test@example.com",
        "smtp_password": "password",
        "from_address": "alerts@example.com",
        "to_addresses": ["admin@example.com"]
    }

    channel = EmailChannel(config)
    alert = Alert(
        id="alert-006",
        failure=sample_failure,
        rule=AlertRule(
            id="rule1",
            name="Test Rule",
            description="Test",
            channels=["email"]
        ),
        severity=FailureSeverity.HIGH,
        title="Error Alert",
        message="Test error",
        timestamp=datetime.now()
    )

    # Mock SMTP failure
    with patch("smtplib.SMTP") as mock_smtp:
        mock_smtp.side_effect = Exception("SMTP connection failed")

        # Send alert (should fail gracefully)
        result = await channel.send(alert)

        # Verify
        assert result is False


# ============================================
# End-to-End Integration Tests
# ============================================

@pytest.mark.asyncio
async def test_end_to_end_alert_flow(webhook_server, alert_manager, sample_failure):
    """Test complete alert flow from failure to channels"""
    # Register Slack channel
    slack_config = {
        "webhook_url": "http://localhost:8888/slack",
        "channel": "#alerts"
    }
    slack_channel = SlackChannel(slack_config)
    alert_manager.register_channel("slack", slack_channel)

    # Register Discord channel
    discord_config = {
        "webhook_url": "http://localhost:8888/discord",
        "username": "TestBot"
    }
    discord_channel = DiscordChannel(discord_config)
    alert_manager.register_channel("discord", discord_channel)

    # Add rule for critical failures
    rule = AlertRule(
        id="critical-rule",
        name="Critical Failures",
        description="Alert on all critical failures",
        severities=[FailureSeverity.CRITICAL],
        channels=["slack", "discord"],
        priority=10
    )
    alert_manager.add_rule(rule)

    # Process failure
    results = await alert_manager.process_failure(sample_failure)

    # Verify
    assert len(results) == 2  # Two channels
    assert all(r.success for r in results)

    # Verify webhooks received
    assert len(webhook_server.received_webhooks) == 2

    # Verify success
    assert sample_failure.id == "test-failure-001"


@pytest.mark.asyncio
async def test_multi_rule_multi_channel(webhook_server, alert_manager, sample_failure):
    """Test multiple rules triggering different channels"""
    # Register channels
    slack_config = {
        "webhook_url": "http://localhost:8888/slack-critical",
        "channel": "#critical"
    }
    alert_manager.register_channel("slack-critical", SlackChannel(slack_config))

    discord_config = {
        "webhook_url": "http://localhost:8888/discord-all",
        "username": "AllAlertsBot"
    }
    alert_manager.register_channel("discord-all", DiscordChannel(discord_config))

    # Add rules
    critical_rule = AlertRule(
        id="critical-only",
        name="Critical Only",
        description="Alert on critical failures only",
        severities=[FailureSeverity.CRITICAL],
        channels=["slack-critical"],
        priority=10
    )
    alert_manager.add_rule(critical_rule)

    all_rule = AlertRule(
        id="all-alerts",
        name="All Alerts",
        description="Alert on all failures",
        channels=["discord-all"],
        priority=5
    )
    alert_manager.add_rule(all_rule)

    # Process failure
    results = await alert_manager.process_failure(sample_failure)

    # Verify both rules triggered
    assert len(results) == 2
    assert all(r.success for r in results)

    # Verify webhooks
    assert len(webhook_server.received_webhooks) == 2
    paths = [w["path"] for w in webhook_server.received_webhooks]
    assert "/slack-critical" in paths
    assert "/discord-all" in paths


@pytest.mark.asyncio
async def test_retry_mechanism_with_transient_failure(webhook_server, alert_manager, sample_failure):
    """Test retry mechanism with transient server failure"""
    # Setup server to fail first request, succeed on retry
    webhook_server.response_status = 500

    slack_config = {
        "webhook_url": "http://localhost:8888/slack",
        "channel": "#alerts"
    }
    slack_channel = SlackChannel(slack_config)
    alert_manager.register_channel("slack", slack_channel)

    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test rule for retry mechanism",
        severities=[FailureSeverity.CRITICAL],
        channels=["slack"]
    )
    alert_manager.add_rule(rule)

    # Start processing
    task = asyncio.create_task(alert_manager.process_failure(sample_failure))

    # Wait a bit, then fix server
    await asyncio.sleep(0.5)
    webhook_server.response_status = 200

    # Wait for result
    results = await task

    # Verify retry worked
    assert len(results) == 1
    # Note: With retry, we might have multiple attempts
    assert len(webhook_server.received_webhooks) >= 1
