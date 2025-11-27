#!/usr/bin/env python3
"""
UnifiedFailureDatabase Migration Tests

移行スクリプトの動作を検証するテスト。
"""

import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from scripts.migrate_to_unified_db import MigrationStats, UnifiedDBMigrator
from src.unified_systems import SourceSystem, get_database


@pytest.fixture
def temp_project_with_data():
    """サンプルデータを持つ一時プロジェクト"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    # KAIROS learning_data.json作成
    kairos_dir = temp_path / ".kairos"
    kairos_dir.mkdir()
    kairos_data = {
        "failure_patterns": {
            "task_1_error_1": {
                "task_id": "task_1_error_1",
                "task_description": "Deploy service",
                "failure_type": "port_conflict",
                "error_details": "Port 8000 in use",
                "context": {"port": 8000},
                "timestamp": "2024-01-01T10:00:00",
                "resolved": False,
            },
            "task_2_error_2": {
                "task_id": "task_2_error_2",
                "task_description": "Start database",
                "failure_type": "connection_error",
                "error_details": "Connection refused",
                "context": {"host": "localhost"},
                "timestamp": "2024-01-02T11:00:00",
                "resolved": True,
            },
        }
    }
    with open(kairos_dir / "learning_data.json", "w") as f:
        json.dump(kairos_data, f)

    # RCA-Kaizen startup_issues.json作成
    rca_dir = temp_path / ".rca_kaizen"
    rca_dir.mkdir()
    rca_data = [
        {
            "timestamp": "2024-01-03T12:00:00",
            "issue_type": "service_failure",
            "service_name": "serena",
            "description": "Service failed to start",
            "severity": "ERROR",
            "resolution": "Restarted service",
            "metadata": {"exit_code": 1},
        },
        {
            "timestamp": "2024-01-04T13:00:00",
            "issue_type": "port_conflict",
            "service_name": "codex",
            "description": "Port 8765 already in use",
            "severity": "WARNING",
            "resolution": "Changed to port 8766",
            "metadata": {"port": 8765},
        },
    ]
    with open(rca_dir / "startup_issues.json", "w") as f:
        json.dump(rca_data, f)

    # PDCA Guardian project_memory.json作成
    pdca_data = {
        "metadata": {
            "version": "1.0.0",
            "created": "2024-01-01T00:00:00",
            "last_updated": "2024-01-05T14:00:00"
        },
        "permanent_rules": [],
        "failed_patterns": [
            {
                "id": "FAIL_001",
                "date": "2024-01-05T14:00:00",
                "pattern": "API未使用",
                "description": "APIを使用しない実装が検出されました",
                "consequence": "品質問題発生",
                "prevention": "APIを必ず使用する",
            },
            {
                "id": "FAIL_002",
                "date": "2024-01-05T15:00:00",
                "pattern": "ダミーデータ返却",
                "description": "ダミーデータを返却するコードが検出されました",
                "consequence": "品質問題発生",
                "prevention": "エラーを発生させる",
            },
        ],
        "success_patterns": [],
        "pdca_history": [],
        "improvement_log": []
    }
    with open(temp_path / "project_memory.json", "w") as f:
        json.dump(pdca_data, f)

    yield temp_dir

    # Cleanup - reset singleton
    from src.unified_systems import failure_database
    failure_database._database = None

    shutil.rmtree(temp_dir)


def test_migration_stats():
    """MigrationStatsの動作テスト"""
    stats = MigrationStats()

    assert stats.total_migrated() == 0
    assert stats.total_skipped() == 0

    stats.kairos_migrated = 5
    stats.rca_migrated = 3
    stats.pdca_migrated = 2

    assert stats.total_migrated() == 10

    stats.kairos_skipped = 1
    stats.rca_skipped = 2

    assert stats.total_skipped() == 3

    # レポート生成
    report = stats.report()
    assert "10件移行" in report
    assert "3件スキップ" in report


def test_dry_run_migration(temp_project_with_data):
    """ドライランモードでの移行テスト"""
    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=True,
        create_backup=False,
    )

    # 全システム移行（ドライラン）
    success = migrator.migrate_all()

    # ドライランなので実際にはデータは移行されない
    assert success is True

    # 統計確認
    assert migrator.stats.kairos_migrated == 2
    assert migrator.stats.rca_migrated == 2
    assert migrator.stats.pdca_migrated == 2
    assert migrator.stats.total_migrated() == 6

    # UnifiedDBは空のまま（ドライランのため）
    # ※ ドライランでは実際には書き込まないため確認不要


def test_actual_migration_kairos_only(temp_project_with_data):
    """KAIROSのみの実際の移行テスト"""
    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=False,
        create_backup=False,
    )

    # KAIROSのみ移行
    success = migrator.migrate_all(systems=['kairos'])

    assert success is True
    assert migrator.stats.kairos_migrated == 2

    # UnifiedDBにデータが記録されているか確認
    db = get_database(str(Path(temp_project_with_data) / ".unified_db"))
    failures = db.query_failures(source=SourceSystem.KAIROS)

    assert len(failures) == 2

    # 内容確認
    failure_types = [f.failure_type for f in failures]
    assert "port_conflict" in failure_types
    assert "connection_error" in failure_types


def test_actual_migration_rca_only(temp_project_with_data):
    """RCA-Kaizenのみの実際の移行テスト"""
    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=False,
        create_backup=False,
    )

    # RCA-Kaizenのみ移行
    success = migrator.migrate_all(systems=['rca'])

    assert success is True
    assert migrator.stats.rca_migrated == 2

    # UnifiedDBにデータが記録されているか確認
    db = get_database(str(Path(temp_project_with_data) / ".unified_db"))
    failures = db.query_failures(source=SourceSystem.RCA_KAIZEN)

    assert len(failures) == 2

    # RCA adapterは "{issue_type}:{service_name}" フォーマット
    failure_types = [f.failure_type for f in failures]
    assert "service_failure:serena" in failure_types
    assert "port_conflict:codex" in failure_types


def test_actual_migration_pdca_only(temp_project_with_data):
    """PDCA Guardianのみの実際の移行テスト"""
    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=False,
        create_backup=False,
    )

    # PDCA Guardianのみ移行
    success = migrator.migrate_all(systems=['pdca'])

    assert success is True
    assert migrator.stats.pdca_migrated == 2

    # UnifiedDBにデータが記録されているか確認
    db = get_database(str(Path(temp_project_with_data) / ".unified_db"))
    failures = db.query_failures(source=SourceSystem.PDCA_GUARDIAN)

    assert len(failures) == 2

    # PDCA adapterは "rule_violation:{rule_id}" フォーマット
    failure_types = [f.failure_type for f in failures]
    assert "rule_violation:FAIL_001" in failure_types
    assert "rule_violation:FAIL_002" in failure_types


def test_full_migration(temp_project_with_data):
    """全システムの実際の移行テスト"""
    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=False,
        create_backup=True,  # バックアップも作成
    )

    # 全システム移行
    success = migrator.migrate_all()

    assert success is True

    # 統計確認
    assert migrator.stats.kairos_migrated == 2
    assert migrator.stats.rca_migrated == 2
    assert migrator.stats.pdca_migrated == 2
    assert migrator.stats.total_migrated() == 6

    # UnifiedDBに全データが記録されているか確認
    db = get_database(str(Path(temp_project_with_data) / ".unified_db"))

    kairos_failures = db.query_failures(source=SourceSystem.KAIROS)
    assert len(kairos_failures) == 2

    rca_failures = db.query_failures(source=SourceSystem.RCA_KAIZEN)
    assert len(rca_failures) == 2

    pdca_failures = db.query_failures(source=SourceSystem.PDCA_GUARDIAN)
    assert len(pdca_failures) == 2

    # バックアップが作成されているか確認
    backup_dirs = list(Path(temp_project_with_data).glob(".backup_*"))
    assert len(backup_dirs) == 1

    backup_dir = backup_dirs[0]
    assert (backup_dir / "learning_data.json").exists()
    assert (backup_dir / "startup_issues.json").exists()
    assert (backup_dir / "project_memory.json").exists()


def test_migration_with_missing_files(temp_project_with_data):
    """一部のファイルが存在しない場合の移行テスト"""
    # KAIROSファイルを削除
    kairos_file = Path(temp_project_with_data) / ".kairos" / "learning_data.json"
    kairos_file.unlink()

    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=False,
        create_backup=False,
    )

    # 全システム移行（KAIROSは失敗するはず）
    success = migrator.migrate_all()

    # エラーがあっても他のシステムは移行される
    assert migrator.stats.kairos_migrated == 0
    assert migrator.stats.rca_migrated == 2
    assert migrator.stats.pdca_migrated == 2


def test_migration_report_format(temp_project_with_data):
    """移行レポートのフォーマットテスト"""
    migrator = UnifiedDBMigrator(
        project_root=temp_project_with_data,
        dry_run=True,
        create_backup=False,
    )

    migrator.migrate_all()

    report = migrator.stats.report()

    # レポートに必要な情報が含まれているか確認
    assert "Migration Report" in report
    assert "KAIROS" in report
    assert "RCA-Kaizen" in report
    assert "PDCA Guardian" in report
    assert "合計" in report


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
