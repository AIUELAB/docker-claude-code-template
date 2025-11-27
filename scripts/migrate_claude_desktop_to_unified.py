#!/usr/bin/env python3
"""
Claude Desktop設定から統合MCP管理システムへの自動移行スクリプト

このスクリプトは claude_desktop_config.json を読み込み、
mcp_unified_config.yaml に統合します。
"""

import json
import sys
from pathlib import Path
from typing import Any

import yaml

# ポート範囲定義（統合MCP管理システムの規約）
PORT_RANGES = {
    "api_server": (8000, 8099),
    "dashboard": (8100, 8199),
    "consultation": (8200, 8299),
    "guardian": (8300, 8399),
    "serena": (8000, 8099),
    "codex": (8700, 8799),
    "custom": (9000, 9999),
}

# MCPサーバータイプ推定ルール
SERVER_TYPE_MAPPING = {
    "serena": "serena",
    "codex": "codex",
    "consultation": "consultation",
    "pdca": "guardian",
    "dashboard": "dashboard",
    "api": "api_server",
}


class MCPMigrator:
    """Claude Desktop設定を統合MCP管理システムに移行"""

    def __init__(self, claude_config_path: Path, unified_config_path: Path) -> None:
        self.claude_config_path = claude_config_path
        self.unified_config_path = unified_config_path
        self.used_ports: set = set()
        self.port_conflicts: list[dict[str, Any]] = []

    def load_claude_config(self) -> dict[str, Any]:
        """Claude Desktop設定を読み込み"""
        with open(self.claude_config_path, encoding='utf-8') as f:
            return json.load(f)

    def load_unified_config(self) -> dict[str, Any]:
        """統合MCP設定を読み込み"""
        with open(self.unified_config_path, encoding='utf-8') as f:
            return yaml.safe_load(f)

    def infer_server_type(self, name: str, config: dict[str, Any]) -> str:
        """サーバー名と設定からタイプを推定"""
        name_lower = name.lower()

        # 既知のタイプマッチング
        for keyword, server_type in SERVER_TYPE_MAPPING.items():
            if keyword in name_lower:
                return server_type

        # コマンドベースの推定
        command = config.get("command", "")
        if "dashboard" in str(command).lower():
            return "dashboard"
        elif "api" in str(command).lower() or "server" in str(command).lower():
            return "api_server"

        return "custom"

    def extract_port(self, config: dict[str, Any]) -> int | None:
        """設定からポート番号を抽出"""
        # 環境変数にポート指定があるか確認
        env = config.get("env", {})
        for key, value in env.items():
            if "PORT" in key.upper():
                try:
                    return int(value)
                except (ValueError, TypeError):
                    pass

        # argsにポート指定があるか確認
        args = config.get("args", [])
        for i, arg in enumerate(args):
            if arg in ["-p", "--port", "-P"]:
                if i + 1 < len(args):
                    try:
                        port_str = args[i + 1].split(":")[0]
                        return int(port_str)
                    except (ValueError, IndexError):
                        pass

        return None

    def allocate_port(self, server_type: str, preferred_port: int | None = None) -> int | None:
        """サーバータイプに基づいてポートを割り当て"""
        if preferred_port and preferred_port not in self.used_ports:
            self.used_ports.add(preferred_port)
            return preferred_port

        # タイプに応じたポート範囲から空きポートを探す
        port_range = PORT_RANGES.get(server_type, PORT_RANGES["custom"])
        for port in range(port_range[0], port_range[1] + 1):
            if port not in self.used_ports:
                self.used_ports.add(port)
                return port

        return None

    def is_disabled(self, config: dict[str, Any]) -> bool:
        """無効化されているか確認"""
        return config.get("disabled", False)

    def convert_server_config(self, name: str, config: dict[str, Any]) -> dict[str, Any] | None:
        """Claude Desktop設定を統合MCP設定に変換"""
        if self.is_disabled(config):
            print(f"⏭️  {name}: 無効化されているためスキップ")
            return None

        server_type = self.infer_server_type(name, config)
        extracted_port = self.extract_port(config)

        # ポート割り当て（必要な場合のみ）
        needs_port = server_type in ["api_server", "dashboard", "serena", "codex"]
        port = self.allocate_port(server_type, extracted_port) if needs_port else None

        # 統合MCP設定形式に変換
        unified_config = {
            "name": name,
            "type": server_type,
            "enabled": True,
            "port": port,
            "command": self._build_command(config),
            "env": config.get("env", {}),
            "auto_start": False,  # デフォルトは手動起動
            "depends_on": None,
        }

        print(f"✅ {name}: {server_type}, Port: {port or 'N/A'}")
        return unified_config

    def _build_command(self, config: dict[str, Any]) -> list[str]:
        """コマンドを構築"""
        command = config.get("command", "")
        args = config.get("args", [])

        # commandが文字列の場合はリスト化
        if isinstance(command, str):
            return [command, *args]
        return args

    def merge_configs(self, claude_servers: dict[str, Any], unified_config: dict[str, Any]) -> dict[str, Any]:
        """Claude DesktopとUnified MCP設定をマージ"""
        # 既存のサーバー名を取得
        existing_servers = set(unified_config.get("mcp_servers", {}).keys())

        new_servers = {}
        skipped_count = 0
        added_count = 0

        for name, config in claude_servers.items():
            if name in existing_servers:
                print(f"⏭️  {name}: 既に統合MCP管理システムに存在")
                skipped_count += 1
                continue

            converted = self.convert_server_config(name, config)
            if converted:
                new_servers[name] = converted
                added_count += 1

        # マージ
        if "mcp_servers" not in unified_config:
            unified_config["mcp_servers"] = {}

        unified_config["mcp_servers"].update(new_servers)

        print("\n📊 統計:")
        print(f"  追加: {added_count}件")
        print(f"  スキップ（既存）: {skipped_count}件")
        print(f"  スキップ（無効）: {len(claude_servers) - added_count - skipped_count}件")

        return unified_config

    def save_unified_config(self, config: dict[str, Any]) -> None:
        """統合MCP設定を保存"""
        # バックアップ作成
        backup_path = self.unified_config_path.with_suffix('.yaml.backup')
        if self.unified_config_path.exists():
            import shutil
            shutil.copy2(self.unified_config_path, backup_path)
            print(f"📋 バックアップ作成: {backup_path}")

        with open(self.unified_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

        print(f"✅ 統合MCP設定保存: {self.unified_config_path}")

    def migrate(self) -> None:
        """移行を実行"""
        print("🚀 Claude Desktop → 統合MCP管理システム 移行開始\n")

        # 設定読み込み
        claude_config = self.load_claude_config()
        unified_config = self.load_unified_config()

        # 既存のポートを記録
        for server_config in unified_config.get("mcp_servers", {}).values():
            port = server_config.get("port")
            if port:
                self.used_ports.add(port)

        # マージ
        claude_servers = claude_config.get("mcpServers", {})
        print(f"📦 Claude Desktopサーバー: {len(claude_servers)}件")
        print(f"📦 統合MCPサーバー（既存）: {len(unified_config.get('mcp_servers', {}))}件\n")

        merged_config = self.merge_configs(claude_servers, unified_config)

        # 保存
        self.save_unified_config(merged_config)

        print("\n✅ 移行完了")
        print(f"📊 総MCPサーバー数: {len(merged_config.get('mcp_servers', {}))}件")


def main() -> None:
    """メイン処理"""
    project_root = Path(__file__).parent.parent
    claude_config = project_root / "mcp-config" / "claude_desktop_config.json"
    unified_config = project_root / "mcp_unified_config.yaml"

    if not claude_config.exists():
        print(f"❌ Claude Desktop設定が見つかりません: {claude_config}")
        sys.exit(1)

    if not unified_config.exists():
        print(f"❌ 統合MCP設定が見つかりません: {unified_config}")
        sys.exit(1)

    migrator = MCPMigrator(claude_config, unified_config)
    migrator.migrate()


if __name__ == "__main__":
    main()
