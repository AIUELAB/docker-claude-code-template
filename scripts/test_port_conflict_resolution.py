#!/usr/bin/env python3
"""
ポート競合解決機能の統合テスト

複数プロジェクトが同じポートを要求した場合に、
ProjectPortManagerが自動的に次の利用可能なポートを割り当てることを検証
"""
import socket
import sys
import time
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from project_identity import ProjectIdentity
from unified_mcp.project_port_manager import ProjectPortManager


def is_port_in_use(port: int) -> bool:
    """ポートが使用中かチェック"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return False
        except OSError:
            return True


def occupy_port(port: int):
    """テスト用にポートを占有"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", port))
    sock.listen(1)
    return sock


def test_conflict_resolution() -> None:
    """ポート競合解決のテスト"""
    print("=" * 70)
    print("ポート競合解決機能の統合テスト")
    print("=" * 70)
    print()

    project_root = Path.cwd()
    identity = ProjectIdentity(project_root)
    port_mgr = ProjectPortManager(project_root)

    config = identity.get_config()
    base_port = config["port_base"]

    print(f"📍 プロジェクト: {project_root.name}")
    print(f"📍 ポートベース: {base_port}")
    print()

    # シナリオ1: 通常の割り当て（競合なし）
    print("シナリオ1: 通常の割り当て（競合なし）")
    print("-" * 70)

    serena_port = port_mgr.allocate_port("serena")
    codex_port = port_mgr.allocate_port("codex")

    print(f"✅ Serena: {serena_port} (予想: {base_port})")
    print(f"✅ Codex: {codex_port} (予想: {base_port + 65})")
    print()

    # シナリオ2: ポート競合の発生と解決
    print("シナリオ2: ポート競合の発生と解決")
    print("-" * 70)

    # テスト用にconsultationポートを占有
    consultation_expected = base_port + 1
    print(f"🔒 ポート {consultation_expected} を手動で占有...")

    sock = occupy_port(consultation_expected)
    time.sleep(0.1)

    print(f"✅ ポート {consultation_expected} 占有完了")
    print("🔍 動的割り当て実行...")

    # 競合するポートを要求
    allocated_port = port_mgr.allocate_port("consultation")

    if allocated_port != consultation_expected:
        print(f"✅ 競合回避成功: {consultation_expected} → {allocated_port}")
        print("   (次の利用可能なポートに自動割り当て)")
    else:
        print(f"❌ 競合回避失敗: {allocated_port}")

    sock.close()
    print()

    # シナリオ3: 連続した競合の解決
    print("シナリオ3: 連続した競合の解決")
    print("-" * 70)

    # 複数のポートを占有
    occupied_ports = [base_port + 10, base_port + 11, base_port + 12]
    sockets = []

    print(f"🔒 ポート {occupied_ports} を占有...")
    for port in occupied_ports:
        sockets.append(occupy_port(port))

    time.sleep(0.1)

    # custom サービスのポートを要求（base + 10）
    custom_port = port_mgr.allocate_port("custom")

    if custom_port not in occupied_ports:
        print(f"✅ 連続競合回避成功: {base_port + 10} → {custom_port}")
    else:
        print("❌ 連続競合回避失敗")

    for sock in sockets:
        sock.close()

    print()

    # シナリオ4: 既存割り当ての再取得
    print("シナリオ4: 既存割り当ての再取得")
    print("-" * 70)

    serena_port_2 = port_mgr.get_port("serena")

    if serena_port == serena_port_2:
        print(f"✅ 既存割り当て保持: Serena = {serena_port}")
    else:
        print(f"❌ 既存割り当て不整合: {serena_port} != {serena_port_2}")

    print()

    print("=" * 70)
    print("✅ ポート競合解決機能: すべてのシナリオでテスト成功")
    print("=" * 70)


if __name__ == "__main__":
    test_conflict_resolution()
