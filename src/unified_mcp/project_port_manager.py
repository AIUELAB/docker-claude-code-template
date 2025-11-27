"""
動的ポート割り当てシステム (Project Port Manager)

目的: プロジェクトごとに独立したポート範囲を管理し、競合を自動解決
対応: RC-5.1 プロジェクトフックの同一化, RC-5.2 デフォルトポートの静的割り当て
"""

import json
import socket
from datetime import datetime
from pathlib import Path

# 相対インポート修正（実行時の位置に依存）
try:
    from .project_identity import ProjectIdentity
except ImportError:
    import sys

    sys.path.insert(0, str(Path(__file__).parent.parent))
    from project_identity import ProjectIdentity


class ProjectPortManager:
    """プロジェクト固有のポート管理"""

    # サービスタイプごとのオフセット定義
    SERVICE_OFFSETS = {
        "serena": 0,
        "codex": 65,
        "consultation": 1,
        "dashboard": 2,
        "api_server": 3,
        "metrics": 4,
        "benchmark": 5,
        "monitor": 6,
        "security": 7,
        "custom": 10,
    }

    def __init__(self, project_root: Path) -> None:
        self.identity = ProjectIdentity(project_root)
        self.config = self.identity.get_config()
        self.port_base = self.config["port_base"]
        self.port_registry_file = self.identity.project_root / ".pids" / "port_registry.json"
        self.port_registry_file.parent.mkdir(parents=True, exist_ok=True)

    def allocate_port(self, service_type: str) -> int:
        """サービスタイプに応じたポート割り当て

        Args:
            service_type (str): サービスタイプ（serena, codex, consultation等）

        Returns:
            int: 割り当てられたポート番号

        Raises:
            RuntimeError: 利用可能なポートが見つからない場合
        """
        # レジストリに既に記録されているか確認
        registry = self._load_registry()
        if service_type in registry:
            existing_port = registry[service_type]["port"]
            if not self._is_port_in_use(existing_port):
                print(f"♻️  {service_type}: 既存ポート再利用 ({existing_port})")
                return existing_port

        # 新規割り当て
        offset = self.SERVICE_OFFSETS.get(service_type, self.SERVICE_OFFSETS["custom"])
        port = self.port_base + offset

        # 競合チェック
        if self._is_port_in_use(port):
            print(f"⚠️  ポート {port} は使用中、次のポートを探索...")
            port = self._find_next_available(port)
            print(f"✅ 代替ポート発見: {port}")

        # レジストリに記録
        self._register_port(service_type, port)
        return port

    def get_port(self, service_type: str) -> int | None:
        """レジストリからポートを取得（割り当て済みの場合）

        Args:
            service_type (str): サービスタイプ

        Returns:
            Optional[int]: 割り当て済みポート番号、未割り当ての場合None
        """
        registry = self._load_registry()
        if service_type in registry:
            return registry[service_type]["port"]
        return None

    def release_port(self, service_type: str) -> None:
        """ポートを解放（レジストリから削除）

        Args:
            service_type (str): サービスタイプ
        """
        registry = self._load_registry()
        if service_type in registry:
            del registry[service_type]
            self._save_registry(registry)
            print(f"🔓 ポート解放: {service_type}")

    def _is_port_in_use(self, port: int) -> bool:
        """ポート使用状況チェック

        Args:
            port (int): チェックするポート番号

        Returns:
            bool: ポートが使用中の場合True
        """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                # 0秒タイムアウト = 即座にチェック
                s.settimeout(0.1)
                result = s.connect_ex(("127.0.0.1", port))
                return result == 0
        except OSError:
            return False

    def _find_next_available(self, start_port: int, max_attempts: int = 100) -> int:
        """次の利用可能ポートを探す

        Args:
            start_port (int): 検索開始ポート
            max_attempts (int): 最大試行回数

        Returns:
            int: 利用可能なポート番号

        Raises:
            RuntimeError: 利用可能なポートが見つからない場合
        """
        for offset in range(1, max_attempts + 1):
            port = start_port + offset
            if not self._is_port_in_use(port):
                return port
        raise RuntimeError(f"No available port in range {start_port}-{start_port+max_attempts}")

    def _register_port(self, service_type: str, port: int) -> None:
        """ポート割り当てをレジストリに記録

        Args:
            service_type (str): サービスタイプ
            port (int): 割り当てたポート番号
        """
        registry = self._load_registry()
        registry[service_type] = {
            "port": port,
            "allocated_at": datetime.now().isoformat(),
            "project_id": self.identity.get_or_create_id(),
        }
        self._save_registry(registry)
        print(f"📝 ポート登録: {service_type} -> {port}")

    def _load_registry(self) -> dict:
        """ポートレジストリ読み込み

        Returns:
            Dict: ポートレジストリ辞書
        """
        if not self.port_registry_file.exists():
            return {}
        try:
            return json.loads(self.port_registry_file.read_text())
        except json.JSONDecodeError:
            print("⚠️  ポートレジストリ破損、初期化します")
            return {}

    def _save_registry(self, registry: dict) -> None:
        """ポートレジストリ保存

        Args:
            registry (Dict): 保存するレジストリ辞書
        """
        self.port_registry_file.write_text(json.dumps(registry, indent=2))

    def get_registry_summary(self) -> str:
        """ポートレジストリのサマリーを返す

        Returns:
            str: 整形されたサマリー文字列
        """
        registry = self._load_registry()
        if not registry:
            return "📋 ポートレジストリ: 空"

        lines = ["📋 ポートレジストリ:", "=" * 50]
        for service_type, info in sorted(registry.items()):
            port = info["port"]
            allocated_at = info["allocated_at"]
            in_use = "✅ 使用中" if self._is_port_in_use(port) else "❌ 未使用"
            lines.append(f"  {service_type}: {port} ({in_use})")
            lines.append(f"    割り当て日時: {allocated_at}")
        return "\n".join(lines)

    def validate_all_ports(self) -> bool:
        """すべての登録ポートの使用状況を検証

        Returns:
            bool: すべてのポートが正常な場合True
        """
        registry = self._load_registry()
        all_valid = True

        for service_type, info in registry.items():
            port = info["port"]
            in_use = self._is_port_in_use(port)
            if in_use:
                print(f"✅ {service_type}: Port {port} は使用中")
            else:
                print(f"⚠️  {service_type}: Port {port} は未使用（停止中）")
                all_valid = False

        return all_valid


def main() -> None:
    """CLIテスト用エントリーポイント"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 src/unified_mcp/project_port_manager.py <project_root>")
        sys.exit(1)

    project_root = Path(sys.argv[1])
    manager = ProjectPortManager(project_root)

    # サマリー表示
    print(manager.get_registry_summary())
    print()

    # テスト割り当て
    print("🔧 テスト: サービスポート割り当て")
    print("=" * 50)
    for service in ["serena", "codex", "consultation", "dashboard"]:
        port = manager.allocate_port(service)
        print(f"  {service}: {port}")

    print()
    print(manager.get_registry_summary())


if __name__ == "__main__":
    main()
