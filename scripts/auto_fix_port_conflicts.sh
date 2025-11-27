#!/usr/bin/env bash
# ポート競合自動修復スクリプト
# Port Conflict Auto-Fix Script

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# カラー定義
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;36m'
NC='\033[0m' # No Color

# 引数チェック
DRY_RUN="True"
if [[ "${1:-}" == "--execute" ]]; then
    DRY_RUN="False"
    echo -e "${YELLOW}⚠️  実行モード: 実際に修復を行います${NC}"
elif [[ "${1:-}" == "--dry-run" ]] || [[ -z "${1:-}" ]]; then
    echo -e "${BLUE}ℹ️  ドライランモード: 変更は行いません${NC}"
    echo -e "${YELLOW}実際に修復する場合: $0 --execute${NC}"
else
    echo -e "${RED}使用法: $0 [--dry-run|--execute]${NC}"
    exit 1
fi

echo ""
echo -e "${BLUE}======================================================================${NC}"
echo -e "${BLUE}ポート競合自動修復システム - Port Conflict Auto-Fix${NC}"
echo -e "${BLUE}======================================================================${NC}"
echo ""

cd "$PROJECT_ROOT"

# Python修復スクリプトを実行
python3 - <<PYTHON_SCRIPT
import sys
import os
sys.path.insert(0, os.getcwd())

from src.unified_mcp.manager import UnifiedMCPManager

dry_run = ${DRY_RUN}
manager = UnifiedMCPManager(".")
detector = manager.conflict_detector

print("🔧 Step 1: Zombieレジストリエントリのクリーンアップ")
print("=" * 70)

registry = manager.port_manager._load_registry()
stale_ports = detector.cleanup_stale_processes(registry, dry_run=dry_run)

if stale_ports:
    print(f"{'ドライラン: ' if dry_run else ''}クリーンアップ対象: {len(stale_ports)}件")
    for port in stale_ports:
        alloc = registry[port]
        print(f"  - Port {port}: {alloc.service_name} (PID {alloc.process_id})")
    
    if dry_run:
        print("  実行するには --execute フラグを使用してください")
else:
    print("✅ クリーンアップ対象なし")
print()

print("🔄 Step 2: 失敗したサービスの再起動")
print("=" * 70)

services = manager.process_manager.list_services()
failed_services = [s for s in services if s.status == "failed"]

if failed_services:
    print(f"失敗したサービス: {len(failed_services)}件")
    
    for service in failed_services:
        print(f"\n  サービス: {service.name}")
        
        if not dry_run:
            try:
                # 古いプロセスをクリーンアップ
                manager.stop_service(service.name)
                
                # 自動競合回避を有効にして再起動
                print(f"  → 再起動中（自動競合回避有効）...")
                manager.start_service(service.name, auto_resolve_conflicts=True)
                print(f"  ✅ {service.name} 再起動成功")
            except Exception as e:
                print(f"  ❌ {service.name} 再起動失敗: {e}")
        else:
            print(f"  → ドライラン: 再起動をスキップ")
else:
    print("✅ 失敗したサービスなし")
print()

print("🚨 Step 3: ポート競合の解決")
print("=" * 70)

conflicts = detector.detect_all_conflicts()
critical_conflicts = [c for c in conflicts if c.severity in ["CRITICAL", "ERROR"]]

if critical_conflicts:
    print(f"重大な競合: {len(critical_conflicts)}件")
    
    for conflict in critical_conflicts:
        print(f"\n  Port {conflict.port} [{conflict.conflict_type}]:")
        print(f"    プロセス: {conflict.process_info.name} (PID {conflict.process_info.pid})")
        
        if conflict.conflict_type == "unregistered" and conflict.process_info.is_mcp_related:
            # MCP関連の未登録プロセス → レジストリに追加を提案
            print(f"    💡 MCP関連プロセスをレジストリに登録することを推奨")
        elif conflict.conflict_type == "duplicate_service":
            # 重複サービス → 古い方を停止
            print(f"    💡 重複サービスを検出 - 手動での確認が必要")
        
        if not dry_run:
            print(f"    → 自動解決をスキップ（手動対応が必要）")
        else:
            print(f"    → ドライラン: 解決をスキップ")
else:
    print("✅ 重大な競合なし")
print()

print("📊 Step 4: 最終状態確認")
print("=" * 70)

# 最新状態を再取得
services = manager.process_manager.list_services()
running = [s for s in services if s.status == "running"]
failed = [s for s in services if s.status == "failed"]

print(f"総サービス数: {len(services)}件")
print(f"稼働中: {len(running)}件")
print(f"失敗: {len(failed)}件")

if not dry_run and len(running) > 0:
    print("\n✅ 修復完了")
elif dry_run:
    print("\nℹ️  ドライラン完了 - 実際に修復する場合: --execute を使用")

print()
print("=" * 70)
PYTHON_SCRIPT

echo ""
if [[ "$DRY_RUN" == "True" ]]; then
    echo -e "${BLUE}ドライラン完了${NC}"
    echo -e "${YELLOW}実際に修復を実行: ./scripts/auto_fix_port_conflicts.sh --execute${NC}"
else
    echo -e "${GREEN}自動修復完了${NC}"
    echo ""
    echo "📋 次のステップ:"
    echo "  1. システム状態確認: python3 scripts/mcp-unified-manager.py status"
    echo "  2. ヘルスチェック: python3 scripts/mcp-unified-manager.py health"
fi
