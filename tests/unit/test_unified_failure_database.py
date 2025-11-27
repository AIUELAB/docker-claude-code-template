#!/usr/bin/env python3
"""
Unified Failure Database ユニットテスト

統一失敗記録システムの包括的テスト
- UnifiedFailureEntry: エントリーデータモデル
- UnifiedFailureDatabase: データベース操作
- CRUD操作、クエリ、検索機能
"""

import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.unified_systems.failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)


@pytest.fixture
def temp_db_path():
    """一時データベースパス"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def failure_db(temp_db_path):
    """テスト用データベースインスタンス"""
    return UnifiedFailureDatabase(storage_path=temp_db_path)


@pytest.fixture
def sample_entry():
    """サンプル失敗エントリー"""
    return UnifiedFailureEntry(
        failure_id="test-001",
        source=SourceSystem.KAIROS,
        failure_type="port_conflict",
        description="Port 8000 already in use",
        severity=FailureSeverity.HIGH,
        context={"port": 8000, "service": "serena"},
        tags=["network", "port"],
    )


class TestUnifiedFailureEntry:
    """UnifiedFailureEntryのテストクラス"""

    def test_init_with_defaults(self):
        """デフォルト値での初期化テスト"""
        entry = UnifiedFailureEntry(
            failure_id="test-001",
            source=SourceSystem.KAIROS,
            failure_type="test_failure",
            description="Test description",
        )

        assert entry.id == "test-001"
        assert entry.source == SourceSystem.KAIROS
        assert entry.failure_type == "test_failure"
        assert entry.description == "Test description"
        assert entry.severity == FailureSeverity.MEDIUM
        assert entry.context == {}
        assert entry.resolution_status == ResolutionStatus.PENDING
        assert entry.linked_records == []
        assert entry.tags == []
        assert entry.timestamp is not None
        assert entry.created_at == entry.timestamp
        assert entry.updated_at == entry.timestamp

    def test_init_with_custom_values(self, sample_entry):
        """カスタム値での初期化テスト"""
        assert sample_entry.id == "test-001"
        assert sample_entry.source == SourceSystem.KAIROS
        assert sample_entry.severity == FailureSeverity.HIGH
        assert sample_entry.context == {"port": 8000, "service": "serena"}
        assert sample_entry.tags == ["network", "port"]

    def test_to_dict(self, sample_entry):
        """辞書変換テスト"""
        data = sample_entry.to_dict()

        assert data["id"] == "test-001"
        assert data["source"] == "kairos"
        assert data["failure_type"] == "port_conflict"
        assert data["description"] == "Port 8000 already in use"
        assert data["severity"] == "high"
        assert data["context"] == {"port": 8000, "service": "serena"}
        assert data["resolution_status"] == "pending"
        assert data["tags"] == ["network", "port"]
        assert "timestamp" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_from_dict(self):
        """辞書からの復元テスト"""
        data = {
            "id": "test-002",
            "source": "pdca_guardian",
            "failure_type": "rule_violation",
            "description": "Test violation",
            "severity": "critical",
            "context": {"rule": "RULE_101"},
            "timestamp": "2025-10-18T10:00:00",
            "resolution_status": "investigating",
            "linked_records": ["test-001"],
            "tags": ["pdca", "critical"],
            "created_at": "2025-10-18T10:00:00",
            "updated_at": "2025-10-18T11:00:00",
            "resolved_at": None,
            "resolution_details": None,
        }

        entry = UnifiedFailureEntry.from_dict(data)

        assert entry.id == "test-002"
        assert entry.source == SourceSystem.PDCA_GUARDIAN
        assert entry.failure_type == "rule_violation"
        assert entry.severity == FailureSeverity.CRITICAL
        assert entry.context == {"rule": "RULE_101"}
        assert entry.resolution_status == ResolutionStatus.INVESTIGATING
        assert entry.linked_records == ["test-001"]
        assert entry.tags == ["pdca", "critical"]

    def test_roundtrip_conversion(self, sample_entry):
        """to_dict → from_dict ラウンドトリップテスト"""
        data = sample_entry.to_dict()
        restored = UnifiedFailureEntry.from_dict(data)

        assert restored.id == sample_entry.id
        assert restored.source == sample_entry.source
        assert restored.failure_type == sample_entry.failure_type
        assert restored.description == sample_entry.description
        assert restored.severity == sample_entry.severity
        assert restored.context == sample_entry.context
        assert restored.resolution_status == sample_entry.resolution_status
        assert restored.tags == sample_entry.tags


class TestUnifiedFailureDatabase:
    """UnifiedFailureDatabaseのテストクラス"""

    def test_init_creates_directory(self, temp_db_path):
        """初期化時のディレクトリ作成テスト"""
        db_path = Path(temp_db_path) / "test_db"
        db = UnifiedFailureDatabase(storage_path=str(db_path))

        assert db_path.exists()
        assert db_path.is_dir()
        assert len(db._cache) >= 0  # キャッシュ初期化確認

    def test_record_and_get_failure(self, failure_db):
        """失敗記録と取得テスト"""
        failure_id = failure_db.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="port_conflict",
            description="Port 8000 in use",
            severity=FailureSeverity.HIGH,
            context={"port": 8000},
            tags=["network"],
        )

        assert failure_id is not None
        entry = failure_db.get_failure(failure_id)
        assert entry is not None
        assert entry.source == SourceSystem.KAIROS
        assert entry.failure_type == "port_conflict"
        assert entry.severity == FailureSeverity.HIGH

    def test_get_nonexistent_failure(self, failure_db):
        """存在しない失敗の取得テスト"""
        entry = failure_db.get_failure("nonexistent-id")
        assert entry is None

    def test_persistence(self, temp_db_path):
        """永続化テスト"""
        # データベース作成と記録
        db1 = UnifiedFailureDatabase(storage_path=temp_db_path)
        failure_id = db1.record_failure(
            source_system=SourceSystem.PDCA_GUARDIAN,
            failure_type="rule_violation",
            description="RULE_101 violated",
            severity=FailureSeverity.CRITICAL,
        )

        # 新しいインスタンスでロード
        db2 = UnifiedFailureDatabase(storage_path=temp_db_path)

        entry = db2.get_failure(failure_id)
        assert entry is not None
        assert entry.source == SourceSystem.PDCA_GUARDIAN
        assert entry.failure_type == "rule_violation"
        assert entry.severity == FailureSeverity.CRITICAL
