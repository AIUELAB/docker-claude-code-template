#!/usr/bin/env python3
"""
設定バリデーター
Configuration Validator

MCPサーバー設定の妥当性を検証
"""

import logging
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from ..config_manager import MCPServerConfig, ProjectConfig
from ..server_registry import ServerRegistry

logger = logging.getLogger(__name__)


@dataclass
class ValidationIssue:
    """検証エラー/警告"""

    level: str  # "error", "warning", "info"
    category: str  # "port", "command", "dependency", "env", etc.
    service_name: str
    message: str
    suggestion: str | None = None


class ConfigValidator:
    """
    設定バリデーター

    MCPサーバー設定の妥当性を検証:
    - 必須フィールドチェック
    - コマンドパス存在確認
    - ポート範囲検証
    - 依存関係の循環検出
    - 環境変数チェック
    """

    def __init__(self, project_root: str | None = None) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        if project_root:
            self.project_root = Path(project_root).resolve()
        else:
            self.project_root = Path.cwd()

        self.registry = ServerRegistry(str(self.project_root))
        self.issues: list[ValidationIssue] = []

    def validate_config(self, config: ProjectConfig) -> bool:
        """
        プロジェクト設定を検証

        Args:
            config: プロジェクト設定

        Returns:
            エラーがない場合True
        """
        self.issues = []

        # 各サーバー設定を検証
        for _server_name, server_config in config.mcp_servers.items():
            self.validate_server_config(server_config)

        # 依存関係を検証
        self.validate_dependencies(config.mcp_servers)

        # ポート競合を検証
        self.validate_port_conflicts(config.mcp_servers)

        # エラーがあるかチェック
        has_errors = any(issue.level == "error" for issue in self.issues)

        return not has_errors

    def validate_server_config(self, server: MCPServerConfig) -> bool:
        """
        サーバー設定を検証

        Args:
            server: サーバー設定

        Returns:
            エラーがない場合True
        """
        # 必須フィールドチェック
        self._check_required_fields(server)

        # コマンドチェック
        self._check_command(server)

        # ポートチェック
        self._check_port(server)

        # 環境変数チェック
        self._check_environment(server)

        # サーバータイプチェック
        self._check_server_type(server)

        has_errors = any(
            issue.level == "error" and issue.service_name == server.name for issue in self.issues
        )

        return not has_errors

    def _check_required_fields(self, server: MCPServerConfig) -> None:
        """必須フィールドチェック"""
        if not server.name:
            self.issues.append(
                ValidationIssue(
                    level="error",
                    category="field",
                    service_name=server.name or "unknown",
                    message="Service name is required",
                )
            )

        if not server.type:
            self.issues.append(
                ValidationIssue(
                    level="error",
                    category="field",
                    service_name=server.name,
                    message="Service type is required",
                )
            )

    def _check_command(self, server: MCPServerConfig) -> None:
        """コマンドチェック"""
        if not server.command:
            self.issues.append(
                ValidationIssue(
                    level="warning",
                    category="command",
                    service_name=server.name,
                    message="No command specified",
                    suggestion="Add 'command' field to enable auto-start",
                )
            )
            return

        # コマンドが存在するか確認
        command_executable = server.command[0]

        # 絶対パスの場合
        if command_executable.startswith("/"):
            if not Path(command_executable).exists():
                self.issues.append(
                    ValidationIssue(
                        level="error",
                        category="command",
                        service_name=server.name,
                        message=f"Command not found: {command_executable}",
                        suggestion="Check if the path is correct",
                    )
                )
        # 相対パスの場合（プロジェクトルート基準）
        elif command_executable.startswith("./") or command_executable.startswith(".."):
            full_path = self.project_root / command_executable
            if not full_path.exists():
                self.issues.append(
                    ValidationIssue(
                        level="error",
                        category="command",
                        service_name=server.name,
                        message=f"Command not found: {command_executable}",
                        suggestion=f"Expected at: {full_path}",
                    )
                )
        # コマンド名の場合（PATH検索）
        elif not shutil.which(command_executable):
            self.issues.append(
                ValidationIssue(
                    level="warning",
                    category="command",
                    service_name=server.name,
                    message=f"Command '{command_executable}' not found in PATH",
                    suggestion="Install the required package or update PATH",
                )
            )

    def _check_port(self, server: MCPServerConfig) -> None:
        """ポートチェック"""
        # サーバータイプがポートを要求するか確認
        server_type_spec = self.registry.get_server_type(server.type)

        if server_type_spec and server_type_spec.requires_port:
            if server.port is None:
                self.issues.append(
                    ValidationIssue(
                        level="warning",
                        category="port",
                        service_name=server.name,
                        message=f"Port not specified for {server.type} type",
                        suggestion="Port will be auto-assigned at startup",
                    )
                )
            else:
                # ポート範囲チェック
                port_range = server_type_spec.port_range
                if not (port_range[0] <= server.port <= port_range[1]):
                    self.issues.append(
                        ValidationIssue(
                            level="warning",
                            category="port",
                            service_name=server.name,
                            message=(
                                f"Port {server.port} outside recommended range "
                                f"for {server.type}: {port_range}"
                            ),
                            suggestion=(
                                f"Consider using port in range " f"{port_range[0]}-{port_range[1]}"
                            ),
                        )
                    )

    def _check_environment(self, server: MCPServerConfig) -> None:
        """環境変数チェック"""
        if not server.env:
            return

        for env_key, env_value in server.env.items():
            # 環境変数の展開構文をチェック
            if env_value and env_value.startswith("${") and env_value.endswith("}"):
                ref_key = env_value[2:-1]  # ${KEY} → KEY

                # 参照先の環境変数が設定されているか確認
                if ref_key not in os.environ:
                    self.issues.append(
                        ValidationIssue(
                            level="warning",
                            category="env",
                            service_name=server.name,
                            message=(
                                f"Environment variable '{ref_key}' not set "
                                f"(referenced by {env_key})"
                            ),
                            suggestion=f"Set {ref_key} in .env or .env.mcp file",
                        )
                    )

    def _check_server_type(self, server: MCPServerConfig) -> None:
        """サーバータイプチェック"""
        server_type_spec = self.registry.get_server_type(server.type)

        if not server_type_spec:
            self.issues.append(
                ValidationIssue(
                    level="info",
                    category="type",
                    service_name=server.name,
                    message=f"Unknown server type: {server.type}",
                    suggestion="Server will be treated as 'custom' type",
                )
            )

    def validate_dependencies(self, servers: dict[str, MCPServerConfig]) -> None:
        """
        依存関係を検証

        Args:
            servers: サーバー設定辞書
        """
        # 依存関係グラフを構築
        dep_graph: dict[str, list[str]] = {}
        for name, server in servers.items():
            dep_graph[name] = server.depends_on or []

        # 循環依存を検出
        for name in dep_graph.keys():
            if self._has_circular_dependency(name, dep_graph, set()):
                self.issues.append(
                    ValidationIssue(
                        level="error",
                        category="dependency",
                        service_name=name,
                        message=f"Circular dependency detected for {name}",
                        suggestion="Remove circular dependencies",
                    )
                )

        # 存在しない依存関係を検出
        for name, deps in dep_graph.items():
            for dep in deps:
                if dep not in servers:
                    self.issues.append(
                        ValidationIssue(
                            level="error",
                            category="dependency",
                            service_name=name,
                            message=f"Dependency '{dep}' not found",
                            suggestion="Add the dependency or remove the reference",
                        )
                    )

    def _has_circular_dependency(
        self, node: str, graph: dict[str, list[str]], visited: set
    ) -> bool:
        """循環依存を検出（DFS）"""
        if node in visited:
            return True

        visited.add(node)

        for dep in graph.get(node, []):
            if self._has_circular_dependency(dep, graph, visited.copy()):
                return True

        return False

    def validate_port_conflicts(self, servers: dict[str, MCPServerConfig]) -> None:
        """ポート競合を検証"""
        port_map: dict[int, str] = {}

        for name, server in servers.items():
            if server.port and server.enabled:
                if server.port in port_map:
                    self.issues.append(
                        ValidationIssue(
                            level="error",
                            category="port",
                            service_name=name,
                            message=(
                                f"Port {server.port} conflicts with " f"{port_map[server.port]}"
                            ),
                            suggestion="Assign different ports to each service",
                        )
                    )
                else:
                    port_map[server.port] = name

    def get_issues(self, level: str | None = None) -> list[ValidationIssue]:
        """
        検証結果を取得

        Args:
            level: フィルタする重要度（None の場合は全て）

        Returns:
            検証エラー/警告のリスト
        """
        if level:
            return [i for i in self.issues if i.level == level]
        return self.issues

    def print_report(self) -> None:
        """検証レポートを表示"""
        errors = self.get_issues("error")
        warnings = self.get_issues("warning")
        infos = self.get_issues("info")

        print("\n" + "=" * 70)
        print("設定検証レポート")
        print("=" * 70)

        if not self.issues:
            print("\n✅ すべての設定が妥当です")
        else:
            if errors:
                print(f"\n❌ エラー ({len(errors)}件):")
                for issue in errors:
                    print(f"\n  [{issue.service_name}] {issue.message}")
                    if issue.suggestion:
                        print(f"  💡 {issue.suggestion}")

            if warnings:
                print(f"\n⚠️  警告 ({len(warnings)}件):")
                for issue in warnings:
                    print(f"\n  [{issue.service_name}] {issue.message}")
                    if issue.suggestion:
                        print(f"  💡 {issue.suggestion}")

            if infos:
                print(f"\n ℹ️  情報 ({len(infos)}件):")
                for issue in infos:
                    print(f"\n  [{issue.service_name}] {issue.message}")
                    if issue.suggestion:
                        print(f"  💡 {issue.suggestion}")

        print("\n" + "=" * 70)
