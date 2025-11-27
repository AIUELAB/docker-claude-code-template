#!/usr/bin/env python3
"""
RCA分析結果をUnifiedFailureDatabaseに記録

このスクリプトは、特定された根本原因をデータベースに永続化し、
将来の同様の問題を自動検出・防止できるようにします。
"""

import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.unified_systems.failure_database import (
    FailureSeverity,
    SourceSystem,
    get_database,
)


def record_rc1_project_port_conflict():
    """RC-1: プロジェクト間のポート競合を記録"""
    db = get_database()

    failure_id = db.record_failure(
        source_system=SourceSystem.UNIFIED_MCP,
        failure_type="cross_project_port_conflict",
        description="別プロジェクトのCodex MCP Server (PID 45423) がポート8765を占有中。"
        "プロジェクト分離機能が既存プロセスのプロジェクト所属を検証していない。",
        severity=FailureSeverity.CRITICAL,
        context={
            "conflicting_pid": 45423,
            "conflicting_project": "/Users/admin/Documents/AIUELAB/000-claude-code-template-mcp",
            "current_project": "/Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up",
            "port": 8765,
            "service_name": "codex",
            "root_cause": "ProjectIsolatorが既存プロセスのプロジェクト所属を検証していない",
            "permanent_fix": "プロセス所属検証システムの実装",
        },
        tags=["port_conflict", "project_isolation", "codex", "critical"],
    )

    print(f"✅ RC-1 recorded: {failure_id}")
    return failure_id


def record_rc2_config_port_mismatch():
    """RC-2: 設定ファイルのポート二重管理を記録"""
    db = get_database()

    failure_id = db.record_failure(
        source_system=SourceSystem.UNIFIED_MCP,
        failure_type="config_port_mismatch",
        description="mcp_unified_config.yamlでportフィールドとhealth_check URLのポートが不一致。"
        "DRY原則違反により設定の整合性が保たれていない。",
        severity=FailureSeverity.HIGH,
        context={
            "serena_port_config": 8300,
            "serena_health_port": 8000,
            "codex_port_config": 8400,
            "codex_health_port": 8765,
            "root_cause": "同じポート情報が2箇所に記載され、検証機構がない",
            "permanent_fix": "設定検証スクリプトの作成と自動実行",
        },
        tags=["config_validation", "port_mismatch", "dry_violation"],
    )

    print(f"✅ RC-2 recorded: {failure_id}")
    return failure_id


def record_rc3_health_endpoint_missing():
    """RC-3: ヘルスチェックエンドポイント未実装を記録"""
    db = get_database()

    failure_id = db.record_failure(
        source_system=SourceSystem.UNIFIED_MCP,
        failure_type="health_endpoint_missing",
        description="Serena MCPサーバーが /health エンドポイントを実装していないが、"
        "ヘルスチェック設定がこれを前提としている。",
        severity=FailureSeverity.MEDIUM,
        context={
            "service_name": "serena",
            "missing_endpoint": "/health",
            "root_cause": "前提条件の誤りとGraceful Degradation の欠如",
            "permanent_fix": "段階的フォールバック戦略の実装",
        },
        tags=["health_check", "endpoint_missing", "serena", "graceful_degradation"],
    )

    print(f"✅ RC-3 recorded: {failure_id}")
    return failure_id


def record_rc4_pid_process_mismatch():
    """RC-4: PIDファイルと実プロセスの不一致を記録"""
    db = get_database()

    failure_id = db.record_failure(
        source_system=SourceSystem.UNIFIED_MCP,
        failure_type="pid_process_mismatch",
        description="PIDファイルに記録されたプロセス(88828)が既に死亡しているが、"
        "クリーンアップされず、別プロセス(45423)がポートを使用中。",
        severity=FailureSeverity.HIGH,
        context={
            "pid_file_value": 88828,
            "actual_pid": 45423,
            "service_name": "codex",
            "root_cause": "プロセス死亡時のクリーンアップ不完全",
            "permanent_fix": "自動PID同期システムの実装",
        },
        tags=["pid_management", "cleanup", "codex", "process_tracking"],
    )

    print(f"✅ RC-4 recorded: {failure_id}")
    return failure_id


def link_related_failures(failure_ids: list[str]) -> None:
    """関連する失敗をリンク"""
    db = get_database()
    success = db.link_related_failures(failure_ids)

    if success:
        print(f"✅ Linked {len(failure_ids)} related failures")
    else:
        print("❌ Failed to link failures")


def main() -> None:
    """メイン処理"""
    print("=" * 70)
    print("RCA Analysis -> UnifiedFailureDatabase")
    print("=" * 70)
    print()

    # 各根本原因を記録
    rc1_id = record_rc1_project_port_conflict()
    rc2_id = record_rc2_config_port_mismatch()
    rc3_id = record_rc3_health_endpoint_missing()
    rc4_id = record_rc4_pid_process_mismatch()

    # 関連する失敗としてリンク
    link_related_failures([rc1_id, rc2_id, rc3_id, rc4_id])

    # 統計情報表示
    print()
    print("=" * 70)
    print("Database Statistics")
    print("=" * 70)

    db = get_database()
    stats = db.get_statistics()

    print(f"Total Failures: {stats['total_failures']}")
    print(f"By Source: {stats['by_source']}")
    print(f"By Severity: {stats['by_severity']}")
    print(f"By Status: {stats['by_status']}")
    print(f"Top Failure Types: {stats['top_failure_types']}")
    print()
    print(f"💾 Storage: {stats['storage_path']}")
    print()
    print("✨ All RCA findings recorded successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
