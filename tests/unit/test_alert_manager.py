#!/usr/bin/env python3
"""
AlertManager Unit Tests

AlertManagerコアシステムのユニットテスト
"""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

import pytest

from src.unified_systems.alert_manager import (
    Alert,
    AlertChannel,
    AlertConfig,
    AlertManager,
    AlertRule,
    AlertStatus,
    TimeRange,
)
from src.unified_systems.failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureEntry,
)

# ============================================
# Mock Classes
# ============================================

class MockAlertChannel(AlertChannel):
    """モックアラートチャネル"""

    def __init__(self, config: dict, should_succeed: bool = True):
        super().__init__(config)
        self.should_succeed = should_succeed
        self.sent_alerts = []
        self.test_connection_called = False

    async def send(self, alert: Alert) -> bool:
        self.sent_alerts.append(alert)
        await asyncio.sleep(0.01)  # Simulate network delay
        return self.should_succeed

    async def test_connection(self) -> bool:
        self.test_connection_called = True
        return self.should_succeed

    def format_message(self, alert: Alert):
        return {"message": alert.message}


@pytest.fixture
def mock_database():
    """モックデータベース"""
    return Mock()


@pytest.fixture
def alert_manager(mock_database):
    """AlertManagerインスタンス"""
    config = AlertConfig(
        enabled=True,
        cooldown_seconds=10,
        max_retries=3,
        retry_delay_seconds=0.1,  # Fast for testing
        rate_limit_per_minute=10
    )
    return AlertManager(mock_database, config)


@pytest.fixture
def sample_failure():
    """サンプル失敗エントリー"""
    return UnifiedFailureEntry(
        failure_id="test-failure-001",
        source=SourceSystem.KAIROS,
        failure_type="port_conflict",
        description="Port 8000 is already in use",
        severity=FailureSeverity.CRITICAL,
        tags=["port", "network"],
        timestamp=datetime.now().isoformat(),
        context={"port": 8000},
        resolution_status=ResolutionStatus.PENDING
    )


# ============================================
# AlertRule Tests
# ============================================

def test_alert_rule_matches_severity(sample_failure):
    """重要度フィルタのテスト"""
    # CRITICAL のみマッチ
    rule = AlertRule(
        id="rule1",
        name="Critical Only",
        description="Critical failures only",
        severities=[FailureSeverity.CRITICAL],
        channels=["slack"]
    )

    assert rule.matches(sample_failure) is True

    # HIGH のみマッチ（失敗はCRITICAL）
    rule2 = AlertRule(
        id="rule2",
        name="High Only",
        description="High failures only",
        severities=[FailureSeverity.HIGH],
        channels=["slack"]
    )

    assert rule2.matches(sample_failure) is False


def test_alert_rule_matches_source(sample_failure):
    """ソースフィルタのテスト"""
    # KAIROS のみマッチ
    rule = AlertRule(
        id="rule1",
        name="KAIROS Only",
        description="KAIROS failures only",
        sources=[SourceSystem.KAIROS],
        channels=["slack"]
    )

    assert rule.matches(sample_failure) is True

    # RCA_KAIZEN のみマッチ（失敗はKAIROS）
    rule2 = AlertRule(
        id="rule2",
        name="RCA Only",
        description="RCA failures only",
        sources=[SourceSystem.RCA_KAIZEN],
        channels=["slack"]
    )

    assert rule2.matches(sample_failure) is False


def test_alert_rule_matches_failure_type(sample_failure):
    """失敗タイプフィルタのテスト"""
    rule = AlertRule(
        id="rule1",
        name="Port Conflicts",
        description="Port conflict failures",
        failure_types=["port_conflict"],
        channels=["slack"]
    )

    assert rule.matches(sample_failure) is True

    rule2 = AlertRule(
        id="rule2",
        name="Timeouts",
        description="Timeout failures",
        failure_types=["timeout"],
        channels=["slack"]
    )

    assert rule2.matches(sample_failure) is False


def test_alert_rule_matches_tags(sample_failure):
    """タグフィルタのテスト"""
    rule = AlertRule(
        id="rule1",
        name="Network Issues",
        description="Network-related failures",
        tag_patterns=["network"],
        channels=["slack"]
    )

    assert rule.matches(sample_failure) is True

    rule2 = AlertRule(
        id="rule2",
        name="Security Issues",
        description="Security-related failures",
        tag_patterns=["security"],
        channels=["slack"]
    )

    assert rule2.matches(sample_failure) is False


def test_alert_rule_disabled():
    """無効化されたルールはマッチしない"""
    rule = AlertRule(
        id="rule1",
        name="Disabled Rule",
        description="This rule is disabled",
        severities=[FailureSeverity.CRITICAL],
        channels=["slack"],
        enabled=False
    )

    failure = UnifiedFailureEntry(
        failure_id="test-001",
        source=SourceSystem.KAIROS,
        failure_type="test",
        description="Test",
        severity=FailureSeverity.CRITICAL,
        tags=[],
        timestamp=datetime.now().isoformat(),
        context={},
        resolution_status=ResolutionStatus.PENDING
    )

    assert rule.matches(failure) is False


def test_alert_rule_multiple_conditions(sample_failure):
    """複数条件の組み合わせ"""
    # すべての条件を満たす
    rule = AlertRule(
        id="rule1",
        name="Specific Rule",
        description="Specific failure pattern",
        sources=[SourceSystem.KAIROS],
        severities=[FailureSeverity.CRITICAL],
        failure_types=["port_conflict"],
        channels=["slack"]
    )

    assert rule.matches(sample_failure) is True

    # 1つでも満たさない
    rule2 = AlertRule(
        id="rule2",
        name="Different Source",
        description="Different source",
        sources=[SourceSystem.RCA_KAIZEN],  # 異なるソース
        severities=[FailureSeverity.CRITICAL],
        failure_types=["port_conflict"],
        channels=["slack"]
    )

    assert rule2.matches(sample_failure) is False


# ============================================
# TimeRange Tests
# ============================================

def test_time_range_in_range():
    """時間範囲内の判定"""
    time_range = TimeRange(start="09:00", end="18:00")

    # 10:00 は範囲内
    dt = datetime.strptime("10:00", "%H:%M")
    assert time_range.is_in_range(dt) is True

    # 08:00 は範囲外
    dt2 = datetime.strptime("08:00", "%H:%M")
    assert time_range.is_in_range(dt2) is False

    # 19:00 は範囲外
    dt3 = datetime.strptime("19:00", "%H:%M")
    assert time_range.is_in_range(dt3) is False


# ============================================
# AlertManager Basic Tests
# ============================================

def test_alert_manager_initialization(alert_manager):
    """AlertManager初期化テスト"""
    assert alert_manager is not None
    assert alert_manager.config.enabled is True
    assert len(alert_manager.rules) == 0
    assert len(alert_manager.channels) == 0


def test_alert_manager_register_channel(alert_manager):
    """チャネル登録テスト"""
    channel = MockAlertChannel({"enabled": True})
    alert_manager.register_channel("test", channel)

    assert "test" in alert_manager.channels
    assert alert_manager.channels["test"] == channel


def test_alert_manager_add_rule(alert_manager):
    """ルール追加テスト"""
    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"],
        priority=10
    )

    alert_manager.add_rule(rule)

    assert len(alert_manager.rules) == 1
    assert alert_manager.rules[0] == rule


def test_alert_manager_add_multiple_rules_sorted(alert_manager):
    """複数ルール追加と優先度ソート"""
    rule1 = AlertRule(
        id="rule1",
        name="Low Priority",
        description="Test",
        channels=["test"],
        priority=10
    )

    rule2 = AlertRule(
        id="rule2",
        name="High Priority",
        description="Test",
        channels=["test"],
        priority=100
    )

    rule3 = AlertRule(
        id="rule3",
        name="Medium Priority",
        description="Test",
        channels=["test"],
        priority=50
    )

    alert_manager.add_rule(rule1)
    alert_manager.add_rule(rule2)
    alert_manager.add_rule(rule3)

    # 優先度順にソートされている
    assert alert_manager.rules[0].id == "rule2"  # priority=100
    assert alert_manager.rules[1].id == "rule3"  # priority=50
    assert alert_manager.rules[2].id == "rule1"  # priority=10


def test_alert_manager_remove_rule(alert_manager):
    """ルール削除テスト"""
    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        channels=["test"]
    )

    alert_manager.add_rule(rule)
    assert len(alert_manager.rules) == 1

    result = alert_manager.remove_rule("rule1")
    assert result is True
    assert len(alert_manager.rules) == 0

    # 存在しないルールの削除
    result2 = alert_manager.remove_rule("nonexistent")
    assert result2 is False


# ============================================
# AlertManager Process Failure Tests
# ============================================

@pytest.mark.asyncio
async def test_process_failure_no_matching_rules(alert_manager, sample_failure):
    """マッチするルールがない場合"""
    # HIGH のみのルール（失敗はCRITICAL）
    rule = AlertRule(
        id="rule1",
        name="High Only",
        description="Test",
        severities=[FailureSeverity.HIGH],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    results = await alert_manager.process_failure(sample_failure)

    assert len(results) == 0


@pytest.mark.asyncio
async def test_process_failure_with_matching_rule(alert_manager, sample_failure):
    """マッチするルールがある場合"""
    # チャネル登録
    channel = MockAlertChannel({"enabled": True}, should_succeed=True)
    alert_manager.register_channel("test", channel)

    # ルール追加
    rule = AlertRule(
        id="rule1",
        name="Critical Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    results = await alert_manager.process_failure(sample_failure)

    assert len(results) == 1
    assert results[0].channel == "test"
    assert results[0].success is True
    assert len(channel.sent_alerts) == 1


@pytest.mark.asyncio
async def test_process_failure_multiple_channels(alert_manager, sample_failure):
    """複数チャネルへの送信"""
    # 2つのチャネル登録
    channel1 = MockAlertChannel({"enabled": True})
    channel2 = MockAlertChannel({"enabled": True})
    alert_manager.register_channel("channel1", channel1)
    alert_manager.register_channel("channel2", channel2)

    # 両方のチャネルに送信するルール
    rule = AlertRule(
        id="rule1",
        name="Multi-Channel",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["channel1", "channel2"]
    )
    alert_manager.add_rule(rule)

    results = await alert_manager.process_failure(sample_failure)

    assert len(results) == 2
    assert len(channel1.sent_alerts) == 1
    assert len(channel2.sent_alerts) == 1


@pytest.mark.asyncio
async def test_process_failure_channel_failure(alert_manager, sample_failure):
    """チャネル送信失敗時のリトライ"""
    # 失敗するチャネル
    channel = MockAlertChannel({"enabled": True}, should_succeed=False)
    alert_manager.register_channel("test", channel)

    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    results = await alert_manager.process_failure(sample_failure)

    assert len(results) == 1
    assert results[0].success is False
    assert results[0].retry_count == alert_manager.config.max_retries


# ============================================
# Cooldown Tests
# ============================================

@pytest.mark.asyncio
async def test_cooldown_prevents_duplicate_alerts(alert_manager, sample_failure):
    """クールダウンで重複アラートを防止"""
    channel = MockAlertChannel({"enabled": True})
    alert_manager.register_channel("test", channel)

    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    # 1回目の送信
    results1 = await alert_manager.process_failure(sample_failure)
    assert len(results1) == 1
    assert len(channel.sent_alerts) == 1

    # 2回目の送信（クールダウン中）
    results2 = await alert_manager.process_failure(sample_failure)
    assert len(results2) == 0
    assert len(channel.sent_alerts) == 1  # 増えていない


@pytest.mark.asyncio
async def test_cooldown_expires(alert_manager, sample_failure):
    """クールダウン期間経過後は再送可能"""
    # クールダウン期間を短く設定
    alert_manager.config.cooldown_seconds = 0.1

    channel = MockAlertChannel({"enabled": True})
    alert_manager.register_channel("test", channel)

    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    # 1回目の送信
    results1 = await alert_manager.process_failure(sample_failure)
    assert len(results1) == 1

    # クールダウン期間待機
    await asyncio.sleep(0.15)

    # 2回目の送信（クールダウン期間経過）
    results2 = await alert_manager.process_failure(sample_failure)
    assert len(results2) == 1
    assert len(channel.sent_alerts) == 2  # 2回送信された


# ============================================
# Rate Limit Tests
# ============================================

@pytest.mark.asyncio
async def test_rate_limit_enforcement(alert_manager):
    """レート制限の強制"""
    channel = MockAlertChannel({"enabled": True})
    alert_manager.register_channel("test", channel)

    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    # レート制限を超える送信を試みる
    sent_count = 0
    for i in range(15):
        failure = UnifiedFailureEntry(
            failure_id=f"test-{i}",
            source=SourceSystem.KAIROS,
            failure_type="test",
            description=f"Test {i}",
            severity=FailureSeverity.CRITICAL,
            tags=[],
            timestamp=datetime.now().isoformat(),
            context={},
            resolution_status=ResolutionStatus.PENDING
        )

        results = await alert_manager.process_failure(failure)
        if results:
            sent_count += len(results)

    # レート制限（10件/分）により、10件までしか送信されない
    assert sent_count == 10
    assert len(channel.sent_alerts) == 10


# ============================================
# Alert History Tests
# ============================================

@pytest.mark.asyncio
async def test_alert_history_recorded(alert_manager, sample_failure):
    """アラート履歴が記録される"""
    channel = MockAlertChannel({"enabled": True})
    alert_manager.register_channel("test", channel)

    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        severities=[FailureSeverity.CRITICAL],
        channels=["test"]
    )
    alert_manager.add_rule(rule)

    await alert_manager.process_failure(sample_failure)

    history = alert_manager.get_history()
    assert len(history) == 1
    assert history[0].failure_id == sample_failure.id
    assert history[0].rule_id == "rule1"
    assert history[0].channel == "test"
    assert history[0].status == AlertStatus.SUCCESS


# ============================================
# Alert Format Tests
# ============================================

def test_alert_to_slack_format(sample_failure):
    """Slackフォーマット変換"""
    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        channels=["slack"]
    )

    alert = Alert(
        id="alert-001",
        failure=sample_failure,
        rule=rule,
        severity=sample_failure.severity,
        title="Test Alert",
        message=sample_failure.description,
        timestamp=datetime.now()
    )

    slack_format = alert.to_slack_format()

    assert "username" in slack_format
    assert "attachments" in slack_format
    assert len(slack_format["attachments"]) == 1
    assert slack_format["attachments"][0]["color"] == "danger"  # CRITICAL = danger


def test_alert_to_discord_format(sample_failure):
    """Discordフォーマット変換"""
    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        channels=["discord"]
    )

    alert = Alert(
        id="alert-001",
        failure=sample_failure,
        rule=rule,
        severity=sample_failure.severity,
        title="Test Alert",
        message=sample_failure.description,
        timestamp=datetime.now()
    )

    discord_format = alert.to_discord_format()

    assert "username" in discord_format
    assert "embeds" in discord_format
    assert len(discord_format["embeds"]) == 1
    assert discord_format["embeds"][0]["color"] == 15158332  # Red


def test_alert_to_email_format(sample_failure):
    """Emailフォーマット変換"""
    rule = AlertRule(
        id="rule1",
        name="Test Rule",
        description="Test",
        channels=["email"]
    )

    alert = Alert(
        id="alert-001",
        failure=sample_failure,
        rule=rule,
        severity=sample_failure.severity,
        title="Test Alert",
        message=sample_failure.description,
        timestamp=datetime.now()
    )

    subject, html_body = alert.to_email_format()

    assert "[CRITICAL]" in subject
    assert "<!DOCTYPE html>" in html_body
    assert sample_failure.description in html_body
    assert "KAIROS" in html_body


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
