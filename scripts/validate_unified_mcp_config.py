#!/usr/bin/env python3
"""
統合MCP設定ファイル検証スクリプト (Unified Config Validator)

mcp_unified_config.yamlの整合性を検証し、問題を自動検出します。

RCA Reference: RC-2 (config_port_mismatch)

検証項目:
1. portとhealth_check URLのポート番号一致
2. 依存関係の循環参照チェック
3. 重複ポート番号チェック
4. 必須フィールドの存在確認
5. ヘルスチェック設定の妥当性
"""

import re
import sys
from pathlib import Path
from typing import Any

import yaml

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class UnifiedConfigValidator:
    """統合MCP設定ファイルバリデータ"""

    def __init__(self, config_path: str) -> None:
        """
        初期化

        Args:
            config_path: 設定ファイルパス
        """
        self.config_path = Path(config_path)
        self.config: dict[str, Any] = {}
        self.issues: list[str] = []
        self.warnings: list[str] = []

    def load_config(self) -> bool:
        """設定ファイルをロード"""
        try:
            with open(self.config_path, encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
            return True
        except Exception as e:
            self.issues.append(f"Failed to load config: {e}")
            return False

    def validate(self) -> tuple[bool, list[str], list[str]]:
        """
        全検証を実行

        Returns:
            (成功判定, エラーリスト, 警告リスト)
        """
        if not self.load_config():
            return (False, self.issues, self.warnings)

        # 各検証を実行
        self.validate_port_consistency()
        self.validate_duplicate_ports()
        self.validate_dependency_cycles()
        self.validate_required_fields()
        self.validate_health_check_config()

        # 結果判定
        is_valid = len(self.issues) == 0

        return (is_valid, self.issues, self.warnings)

    def validate_port_consistency(self) -> None:
        """portとhealth_check URLのポート番号一致を検証（RC-2対策）"""
        mcp_servers = self.config.get("mcp_servers", {})

        for name, server in mcp_servers.items():
            port = server.get("port")
            health_check = server.get("health_check") or {}
            health_url = health_check.get("url", "") if isinstance(health_check, dict) else ""

            if not port or not health_url:
                continue

            # URLからポート番号を抽出
            match = re.search(r":(\d+)/", health_url)
            if match:
                health_port = int(match.group(1))
                if port != health_port:
                    self.issues.append(
                        f"❌ {name}: port={port} but health_check uses port={health_port}\n"
                        f"   Config: {self.config_path}\n"
                        f"   Fix: Change 'port' to {health_port} or update health_check URL"
                    )

    def validate_duplicate_ports(self) -> None:
        """重複ポート番号をチェック"""
        mcp_servers = self.config.get("mcp_servers", {})
        port_usage: dict[int, list[str]] = {}

        for name, server in mcp_servers.items():
            port = server.get("port")
            if port:
                if port not in port_usage:
                    port_usage[port] = []
                port_usage[port].append(name)

        # 重複チェック
        for port, services in port_usage.items():
            if len(services) > 1:
                self.issues.append(
                    f"❌ Port {port} is used by multiple services: {', '.join(services)}\n"
                    f"   Each service must have a unique port number"
                )

    def validate_dependency_cycles(self) -> None:
        """依存関係の循環参照をチェック"""
        mcp_servers = self.config.get("mcp_servers", {})

        # 依存グラフを構築
        dependencies: dict[str, list[str]] = {}
        for name, server in mcp_servers.items():
            deps = server.get("depends_on") or []
            dependencies[name] = deps

        # 循環参照検出（DFS）
        def has_cycle(node: str, visited: set[str], rec_stack: set[str]) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in dependencies.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor, visited, rec_stack):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        visited: set[str] = set()
        for node in dependencies:
            if node not in visited:
                if has_cycle(node, visited, set()):
                    self.issues.append(
                        f"❌ Circular dependency detected involving '{node}'\n"
                        f"   Dependencies: {dependencies}"
                    )
                    break

    def validate_required_fields(self) -> None:
        """必須フィールドの存在確認"""
        required_top_level = ["project_name", "project_root", "mcp_servers"]

        for field in required_top_level:
            if field not in self.config:
                self.issues.append(f"❌ Missing required field: '{field}'")

        # 各サーバーの必須フィールド
        mcp_servers = self.config.get("mcp_servers", {})
        for name, server in mcp_servers.items():
            if "name" not in server:
                self.issues.append(f"❌ Server '{name}': missing 'name' field")
            if "type" not in server:
                self.issues.append(f"❌ Server '{name}': missing 'type' field")
            if "command" not in server:
                self.issues.append(f"❌ Server '{name}': missing 'command' field")

    def validate_health_check_config(self) -> None:
        """ヘルスチェック設定の妥当性を検証（RC-3対策）"""
        mcp_servers = self.config.get("mcp_servers", {})

        for name, server in mcp_servers.items():
            health_check = server.get("health_check")

            if not health_check or not isinstance(health_check, dict):
                continue

            # ヘルスチェックタイプの検証
            check_type = health_check.get("type")
            if check_type not in ["http", "tcp", None]:
                self.warnings.append(
                    f"⚠️  {name}: Unknown health_check type '{check_type}'\n"
                    f"   Supported types: http, tcp"
                )

            # HTTPヘルスチェックの場合、URLが必須
            if check_type == "http":
                url = health_check.get("url")
                if not url:
                    self.issues.append(f"❌ {name}: HTTP health check requires 'url' field")
                elif not url.startswith(("http://", "https://")):
                    self.warnings.append(
                        f"⚠️  {name}: Health check URL should start with http:// or https://"
                    )


def main() -> None:
    """メイン処理"""
    config_path = project_root / "mcp_unified_config.yaml"

    print("=" * 70)
    print("統合MCP設定ファイル検証 (Unified MCP Config Validator)")
    print(f"対象: {config_path}")
    print("=" * 70)
    print()

    validator = UnifiedConfigValidator(str(config_path))
    _is_valid, issues, warnings = validator.validate()

    # 警告表示
    if warnings:
        print("⚠️  警告 (Warnings):")
        for warning in warnings:
            print(f"  {warning}")
        print()

    # エラー表示
    if issues:
        print("❌ エラー (Errors):")
        for issue in issues:
            print(f"  {issue}")
        print()
        print("=" * 70)
        print("❌ 検証失敗 - 設定ファイルを修正してください")
        print("=" * 70)
        sys.exit(1)
    else:
        print("=" * 70)
        print("✅ 検証成功 - 設定ファイルは正常です")
        if warnings:
            print(f"   ({len(warnings)}件の警告があります)")
        print("=" * 70)
        sys.exit(0)


if __name__ == "__main__":
    main()
