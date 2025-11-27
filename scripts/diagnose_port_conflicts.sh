#!/usr/bin/env bash
# ポート競合診断スクリプト
# Port Conflict Diagnosis Script

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# カラー定義
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${BLUE}======================================================================${NC}"
echo -e "${BLUE}ポート競合診断システム - Port Conflict Diagnostic${NC}"
echo -e "${BLUE}======================================================================${NC}"
echo ""

cd "$PROJECT_ROOT"

# Python診断スクリプトを実行
python3 - <<'PYTHON_SCRIPT'
import sys
import os
sys.path.insert(0, os.getcwd())

from src.unified_mcp.manager import UnifiedMCPManager
from src.unified_mcp.port_conflict_detector import PortConflictDetector

# マネージャー初期化
manager = UnifiedMCPManager(".")
detector = manager.conflict_detector

# 1. システム全体のポートスキャン
print("🔍 Step 1: システム全体のポートスキャン")
print("=" * 70)
port_usage = detector.scan_system_ports(port_range=(8000, 9999))
print(f"検出されたポート使用: {len(port_usage)}件\n")

# MCP関連プロセスを抽出
mcp_processes = {port: info for port, info in port_usage.items() if info.is_mcp_related}
if mcp_processes:
    print(f"📦 MCP関連プロセス: {len(mcp_processes)}件")
    for port, info in sorted(mcp_processes.items()):
        print(f"  - Port {port}: {info.name} (PID {info.pid})")
    print()

# 2. 競合検出
print("🚨 Step 2: ポート競合検出")
print("=" * 70)
conflicts = detector.detect_all_conflicts()

if conflicts:
    print(f"⚠️  {len(conflicts)}件の競合を検出\n")

    # 重要度別に集計
    by_severity = {}
    for conflict in conflicts:
        severity = conflict.severity
        if severity not in by_severity:
            by_severity[severity] = []
        by_severity[severity].append(conflict)

    # 重要度順に表示
    for severity in ["CRITICAL", "ERROR", "WARNING", "INFO"]:
        if severity not in by_severity:
            continue

        severity_conflicts = by_severity[severity]
        print(f"{severity} ({len(severity_conflicts)}件):")
        for conflict in severity_conflicts:
            print(f"  Port {conflict.port} [{conflict.conflict_type}]:")
            print(f"    {conflict.process_info.name} (PID {conflict.process_info.pid})")
            print(f"    💡 {conflict.resolution_suggestion}")
        print()
else:
    print("✅ 競合は検出されませんでした\n")

# 3. レジストリ整合性チェック
print("📋 Step 3: レジストリ整合性チェック")
print("=" * 70)
registry = manager.port_manager._load_registry()
print(f"レジストリエントリ数: {len(registry)}件")

# アクティブなエントリ
active_entries = {port: alloc for port, alloc in registry.items() if alloc.is_active}
print(f"アクティブエントリ: {len(active_entries)}件")

# Zombieエントリを検出
stale_ports = detector.cleanup_stale_processes(registry, dry_run=True)
if stale_ports:
    print(f"⚠️  {len(stale_ports)}件のZombieエントリを検出:")
    for port in stale_ports:
        alloc = registry[port]
        print(f"  - Port {port}: {alloc.service_name} (PID {alloc.process_id})")
else:
    print("✅ Zombieエントリはありません")
print()

# 4. サービス状態サマリー
print("📊 Step 4: サービス状態サマリー")
print("=" * 70)
services = manager.process_manager.list_services()
print(f"総サービス数: {len(services)}件")

running = [s for s in services if s.status == "running"]
failed = [s for s in services if s.status == "failed"]
stopped = [s for s in services if s.status == "stopped"]

print(f"稼働中: {len(running)}件")
print(f"失敗: {len(failed)}件")
print(f"停止中: {len(stopped)}件")

if failed:
    print("\n⚠️  失敗したサービス:")
    for service in failed:
        print(f"  - {service.name} (Port: {service.port or 'N/A'})")
print()

# 5. 推奨アクション
print("💡 Step 5: 推奨アクション")
print("=" * 70)

actions = []

if stale_ports:
    actions.append("1. Zombieレジストリエントリをクリーンアップ:")
    actions.append("   python3 scripts/mcp-unified-manager.py cleanup")

if conflicts:
    critical_conflicts = by_severity.get("CRITICAL", []) + by_severity.get("ERROR", [])
    if critical_conflicts:
        actions.append("2. 重大な競合を修復:")
        for conflict in critical_conflicts:
            if conflict.conflict_type == "unregistered":
                actions.append(f"   - Port {conflict.port}: 外部プロセスを停止するか別ポートを使用")
            elif conflict.conflict_type == "duplicate_service":
                actions.append(f"   - Port {conflict.port}: 重複サービスを停止")

if failed:
    actions.append("3. 失敗したサービスを再起動:")
    for service in failed:
        actions.append(f"   python3 scripts/mcp-unified-manager.py restart {service.name}")

if not actions:
    print("✅ アクションは不要です。システムは正常です。")
else:
    for action in actions:
        print(action)

print()
print("=" * 70)
print("診断完了")
print("=" * 70)
PYTHON_SCRIPT

echo ""
echo -e "${GREEN}診断レポートが表示されました。${NC}"
echo -e "${YELLOW}自動修復を実行する場合: ./scripts/auto_fix_port_conflicts.sh${NC}"
