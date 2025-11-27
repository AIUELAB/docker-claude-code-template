#!/usr/bin/env python3
"""
統合MCP設定管理システム
Unified MCP Configuration Manager

散在する設定ファイルを統一的に管理
"""

import logging
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)


@dataclass
class MCPServerConfig:
    """MCPサーバー設定"""

    name: str
    type: str  # serena, codex, consultation, api_server, dashboard
    enabled: bool
    port: int | None = None
    command: list[str] | None = None
    env: dict[str, str] | None = None
    auto_start: bool = True
    depends_on: list[str] | None = None
    health_check: dict[str, any] | None = None  # ヘルスチェック設定


@dataclass
class ProjectConfig:
    """プロジェクト設定"""

    project_name: str
    project_root: str
    mcp_servers: dict[str, MCPServerConfig]
    global_env: dict[str, str] | None = None


class ConfigManager:
    """統一設定管理システム"""

    # 統一設定ファイル名
    UNIFIED_CONFIG_FILE = "mcp_unified_config.yaml"

    # レガシー設定ファイルのマッピング
    LEGACY_CONFIG_FILES = {
        ".env.mcp": "env",
        "mcp-config.json": "mcp_servers",
        "consultation_stats.json": "stats",
        ".claude/mcp-orchestration.yaml": "orchestration",
    }

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = Path(project_root).resolve()
        self.config_file = self.project_root / self.UNIFIED_CONFIG_FILE
        self.config: ProjectConfig | None = None

    def validate_port_uniqueness(self) -> list[str]:
        """
        ポート重複検証

        Returns:
            競合リスト（空の場合は問題なし）
        """
        if not self.config:
            self.load_config()

        port_map = {}
        conflicts = []

        for name, server in self.config.mcp_servers.items():
            if server.port and server.enabled:
                if server.port in port_map:
                    conflicts.append(
                        f"Port {server.port} conflict: " f"{port_map[server.port]} vs {name}"
                    )
                else:
                    port_map[server.port] = name

        return conflicts

    def validate_dependencies(self) -> list[str]:
        """
        依存関係の検証

        Returns:
            エラーリスト（空の場合は問題なし）
        """
        if not self.config:
            self.load_config()

        errors = []
        all_services = set(self.config.mcp_servers.keys())

        for name, server in self.config.mcp_servers.items():
            if server.depends_on:
                for dep in server.depends_on:
                    if dep not in all_services:
                        errors.append(f"Service '{name}' depends on unknown service '{dep}'")

        # 循環依存検出
        def has_cycle(service: str, visited: set, stack: set) -> bool:
            visited.add(service)
            stack.add(service)

            server = self.config.mcp_servers.get(service)
            if server and server.depends_on:
                for dep in server.depends_on:
                    if dep not in visited:
                        if has_cycle(dep, visited, stack):
                            return True
                    elif dep in stack:
                        return True

            stack.remove(service)
            return False

        visited = set()
        for service in all_services:
            if service not in visited:
                if has_cycle(service, visited, set()):
                    errors.append(f"Circular dependency detected involving '{service}'")

        return errors

    def validate_config(self) -> tuple[bool, list[str]]:
        """
        全設定を検証

        Returns:
            (検証結果, エラーリスト)
        """
        errors = []

        # ポート重複検証
        port_conflicts = self.validate_port_uniqueness()
        errors.extend(port_conflicts)

        # 依存関係検証
        dep_errors = self.validate_dependencies()
        errors.extend(dep_errors)

        is_valid = len(errors) == 0
        return is_valid, errors

    def load_config(self) -> ProjectConfig:
        """設定を読み込み"""
        if self.config_file.exists():
            return self._load_unified_config()
        else:
            # レガシー設定から移行
            logger.info("Unified config not found, migrating from legacy configs")
            return self._migrate_from_legacy()

    def _load_unified_config(self) -> ProjectConfig:
        """統一設定ファイルから読み込み"""
        try:
            with open(self.config_file) as f:
                data = yaml.safe_load(f)

            mcp_servers = {
                name: MCPServerConfig(**server_data)
                for name, server_data in data.get("mcp_servers", {}).items()
            }

            config = ProjectConfig(
                project_name=data.get("project_name", self.project_root.name),
                project_root=str(self.project_root),
                mcp_servers=mcp_servers,
                global_env=data.get("global_env", {}),
            )

            self.config = config
            return config

        except Exception as e:
            logger.error(f"Failed to load unified config: {e}")
            raise

    def _migrate_from_legacy(self) -> ProjectConfig:
        """レガシー設定から移行"""
        mcp_servers = {}
        global_env = {}

        # .env.mcpから環境変数を読み込み
        env_file = self.project_root / ".env.mcp"
        if env_file.exists():
            global_env = self._load_env_file(env_file)

        # 既存のサービスをデフォルト設定で追加
        default_services = {
            "consultation_api": MCPServerConfig(
                name="consultation_api",
                type="api_server",
                enabled=True,
                port=8001,
                command=["python3", "src/consultation_api_server.py"],
                auto_start=True,
            ),
            "consultation_monitor": MCPServerConfig(
                name="consultation_monitor",
                type="consultation",
                enabled=True,
                command=["python3", "src/consultation_monitor.py"],
                auto_start=True,
                depends_on=["consultation_api"],
            ),
            "auto_consultation": MCPServerConfig(
                name="auto_consultation",
                type="consultation",
                enabled=True,
                command=["python3", "src/claude_code_auto_consultation.py"],
                auto_start=True,
                depends_on=["consultation_api"],
            ),
            "consultation_dashboard": MCPServerConfig(
                name="consultation_dashboard",
                type="dashboard",
                enabled=False,  # デフォルトでは無効
                port=8200,  # Serenaとの競合を避ける
                command=["python3", "src/consultation_dashboard.py"],
                auto_start=False,
            ),
        }

        mcp_servers.update(default_services)

        config = ProjectConfig(
            project_name=self.project_root.name,
            project_root=str(self.project_root),
            mcp_servers=mcp_servers,
            global_env=global_env,
        )

        # 統一設定として保存
        self.save_config(config)
        logger.info(f"Migrated legacy config to {self.config_file}")

        self.config = config
        return config

    def _load_env_file(self, env_file: Path) -> dict[str, str]:
        """環境変数ファイルを読み込み"""
        env = {}

        try:
            with open(env_file) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        if "=" in line:
                            key, value = line.split("=", 1)
                            env[key.strip()] = value.strip().strip("\"'")
        except Exception as e:
            logger.warning(f"Failed to load env file {env_file}: {e}")

        return env

    def save_config(self, config: ProjectConfig | None = None) -> None:
        """設定を保存"""
        if config is None:
            config = self.config

        if config is None:
            raise ValueError("No config to save")

        data = {
            "project_name": config.project_name,
            "project_root": config.project_root,
            "global_env": config.global_env or {},
            "mcp_servers": {name: asdict(server) for name, server in config.mcp_servers.items()},
        }

        with open(self.config_file, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

        logger.info(f"Saved unified config to {self.config_file}")

    def get_server_config(self, server_name: str) -> MCPServerConfig | None:
        """特定のサーバー設定を取得"""
        if self.config is None:
            self.load_config()

        return self.config.mcp_servers.get(server_name)

    def update_server_config(self, server_name: str, **kwargs) -> MCPServerConfig:
        """サーバー設定を更新"""
        if self.config is None:
            self.load_config()

        server = self.config.mcp_servers.get(server_name)

        if server is None:
            raise ValueError(f"Server {server_name} not found")

        # 更新
        for key, value in kwargs.items():
            if hasattr(server, key):
                setattr(server, key, value)

        # 保存
        self.save_config()

        return server

    def update_server_port(self, service_name: str, new_port: int):
        """
        サービスのポート番号を更新

        Args:
            service_name: サービス名
            new_port: 新しいポート番号
        """
        return self.update_server_config(service_name, port=new_port)

    def add_server_config(self, server: MCPServerConfig) -> None:
        """新しいサーバー設定を追加"""
        if self.config is None:
            self.load_config()

        self.config.mcp_servers[server.name] = server
        self.save_config()

    def remove_server_config(self, server_name: str) -> None:
        """サーバー設定を削除"""
        if self.config is None:
            self.load_config()

        if server_name in self.config.mcp_servers:
            del self.config.mcp_servers[server_name]
            self.save_config()

    def get_enabled_servers(self) -> list[MCPServerConfig]:
        """有効なサーバー一覧を取得"""
        if self.config is None:
            self.load_config()

        return [server for server in self.config.mcp_servers.values() if server.enabled]

    def get_auto_start_servers(self) -> list[MCPServerConfig]:
        """自動起動対象のサーバー一覧を取得（依存関係順）"""
        if self.config is None:
            self.load_config()

        servers = [
            server
            for server in self.config.mcp_servers.values()
            if server.enabled and server.auto_start
        ]

        # 依存関係を考慮してソート
        return self._sort_by_dependencies(servers)

    def _sort_by_dependencies(self, servers: list[MCPServerConfig]) -> list[MCPServerConfig]:
        """依存関係順にソート"""
        sorted_servers = []
        remaining = servers.copy()
        {s.name: s for s in servers}

        while remaining:
            # 依存関係がないか、依存先が全て起動済みのものを追加
            ready = []

            for server in remaining:
                if server.depends_on is None or len(server.depends_on) == 0:
                    ready.append(server)
                else:
                    # 依存先が全てsorted_serversに含まれているか確認
                    all_deps_met = all(
                        dep in [s.name for s in sorted_servers] for dep in server.depends_on
                    )
                    if all_deps_met:
                        ready.append(server)

            if not ready:
                # 循環依存がある場合
                logger.warning("Circular dependency detected, breaking loop")
                sorted_servers.extend(remaining)
                break

            sorted_servers.extend(ready)
            for server in ready:
                remaining.remove(server)

        return sorted_servers
