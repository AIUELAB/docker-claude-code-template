#!/usr/bin/env python3
"""
SuperClaude Project Configuration Override System
プロジェクト別設定オーバーライド機能
"""

import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml
from loguru import logger


@dataclass
class ProjectConfig:
    """プロジェクト固有の設定"""

    project_name: str
    project_path: str

    # フラグのオーバーライド
    default_flags: list[str] = field(default_factory=list)
    disabled_flags: list[str] = field(default_factory=list)

    # モードのデフォルト設定
    default_mode: str | None = None
    mode_preferences: dict[str, bool] = field(default_factory=dict)

    # MCPサーバー設定
    enabled_mcp_servers: list[str] = field(default_factory=list)
    disabled_mcp_servers: list[str] = field(default_factory=list)
    mcp_server_config: dict[str, Any] = field(default_factory=dict)

    # ツール設定
    preferred_tools: dict[str, str] = field(default_factory=dict)
    tool_shortcuts: dict[str, str] = field(default_factory=dict)

    # パフォーマンス設定
    max_parallel_tasks: int = 10
    token_limit: int = 100000
    auto_token_efficiency: bool = True

    # コーディング規約
    code_style: dict[str, Any] = field(default_factory=dict)
    naming_conventions: dict[str, str] = field(default_factory=dict)
    file_patterns: dict[str, str] = field(default_factory=dict)

    # カスタムルール
    custom_rules: list[dict[str, Any]] = field(default_factory=list)
    validation_rules: list[str] = field(default_factory=list)

    # 自動化設定
    auto_sync: bool = False
    auto_test: bool = False
    auto_commit: bool = False
    auto_format: bool = True

    # 環境変数
    env_vars: dict[str, str] = field(default_factory=dict)

    # パフォーマンス最適化
    performance_optimization: dict[str, Any] = field(default_factory=dict)

    # リモートMCPサーバー
    remote_mcp_servers: dict[str, Any] = field(default_factory=dict)

    # 通知設定
    notification_settings: dict[str, bool] = field(default_factory=dict)

    # バックアップ設定
    backup_settings: dict[str, Any] = field(default_factory=dict)

    # メタデータ
    created_at: str = ""
    updated_at: str = ""
    version: str = "1.0.0"


class ProjectConfigManager:
    """プロジェクト設定管理システム"""

    CONFIG_FILENAMES = [
        ".superclaude.json",
        ".superclaude.yaml",
        ".claude/config.json",
        ".claude/config.yaml",
        "claude.config.json",
        "claude.config.yaml",
    ]

    def __init__(self, global_config_dir: str = "~/.claude") -> None:
        self.global_config_dir = Path(global_config_dir).expanduser()
        self.projects_config_dir = self.global_config_dir / "projects"
        self.projects_config_dir.mkdir(parents=True, exist_ok=True)

        # グローバル設定を読み込み
        self.global_config = self._load_global_config()

        # プロジェクト設定キャッシュ
        self.project_configs: dict[str, ProjectConfig] = {}

        # 現在のプロジェクト
        self.current_project: ProjectConfig | None = None

    def _load_global_config(self) -> dict[str, Any]:
        """グローバル設定を読み込み"""
        config = {
            "default_flags": [],
            "default_mode": None,
            "enabled_mcp_servers": [],
            "max_parallel_tasks": 10,
            "token_limit": 100000,
        }

        # FLAGS.mdから設定を抽出
        flags_file = self.global_config_dir / "FLAGS.md"
        if flags_file.exists():
            with open(flags_file, encoding="utf-8") as f:
                content = f.read()
                # デフォルトフラグを抽出
                if "Default flags:" in content:
                    flags_match = re.search(r"Default flags:\s*\[(.*?)\]", content)
                    if flags_match:
                        config["default_flags"] = [
                            f.strip() for f in flags_match.group(1).split(",")
                        ]

        return config

    def detect_project_config(self, project_path: str) -> ProjectConfig | None:
        """プロジェクト設定ファイルを検出して読み込み"""
        project_path = Path(project_path).resolve()

        # キャッシュチェック
        path_str = str(project_path)
        if path_str in self.project_configs:
            return self.project_configs[path_str]

        # 設定ファイルを探す
        for config_name in self.CONFIG_FILENAMES:
            config_file = project_path / config_name
            if config_file.exists():
                config = self._load_config_file(config_file)
                if config:
                    # プロジェクト設定オブジェクトを作成
                    project_config = self._create_project_config(path_str, config)
                    self.project_configs[path_str] = project_config
                    logger.info(f"Loaded project config from {config_file}")
                    return project_config

        # 保存された設定をチェック
        saved_config = self._load_saved_config(path_str)
        if saved_config:
            self.project_configs[path_str] = saved_config
            return saved_config

        return None

    def _load_config_file(self, config_file: Path) -> dict[str, Any] | None:
        """設定ファイルを読み込み"""
        try:
            with open(config_file, encoding="utf-8") as f:
                if config_file.suffix == ".json":
                    return json.load(f)
                elif config_file.suffix in [".yaml", ".yml"]:
                    return yaml.safe_load(f)
        except Exception as e:
            logger.warning(f"Failed to load config file {config_file}: {e}")
        return None

    def _create_project_config(
        self, project_path: str, config_data: dict[str, Any]
    ) -> ProjectConfig:
        """設定データからProjectConfigオブジェクトを作成"""
        # プロジェクトパスを設定
        config_data["project_path"] = project_path

        # ProjectConfigオブジェクトを作成
        return ProjectConfig(**{k: v for k, v in config_data.items() if hasattr(ProjectConfig, k)})

    def _load_saved_config(self, project_path: str) -> ProjectConfig | None:
        """保存された設定を読み込み"""
        # プロジェクトパスのハッシュを使用してファイル名を生成
        import hashlib

        path_hash = hashlib.sha256(project_path.encode()).hexdigest()[:8]
        saved_file = self.projects_config_dir / f"project_{path_hash}.json"

        if saved_file.exists():
            try:
                with open(saved_file, encoding="utf-8") as f:
                    data = json.load(f)
                    return self._create_project_config(project_path, data)
            except Exception as e:
                logger.warning(f"Failed to load saved config: {e}")
        return None

    def create_project_config(
        self, project_path: str, config_data: dict[str, Any] | None = None
    ) -> ProjectConfig:
        """新しいプロジェクト設定を作成"""
        project_path = Path(project_path).resolve()
        project_name = project_path.name

        # デフォルト設定を作成
        config = ProjectConfig(
            project_name=project_name,
            project_path=str(project_path),
            created_at=self._get_timestamp(),
            updated_at=self._get_timestamp(),
        )

        # カスタム設定を適用
        if config_data:
            for key, value in config_data.items():
                if hasattr(config, key):
                    setattr(config, key, value)

        # グローバル設定を継承
        config.default_flags = self.global_config.get("default_flags", [])
        config.max_parallel_tasks = self.global_config.get("max_parallel_tasks", 10)
        config.token_limit = self.global_config.get("token_limit", 100000)

        # 保存
        self._save_project_config(config)
        self.project_configs[str(project_path)] = config

        return config

    def _save_project_config(self, config: ProjectConfig) -> None:
        """プロジェクト設定を保存"""
        import hashlib

        # プロジェクトパスのハッシュを使用してファイル名を生成
        path_hash = hashlib.sha256(config.project_path.encode()).hexdigest()[:8]
        saved_file = self.projects_config_dir / f"project_{path_hash}.json"

        try:
            with open(saved_file, "w", encoding="utf-8") as f:
                json.dump(asdict(config), f, indent=2)
            logger.info(f"Saved project config to {saved_file}")
        except Exception as e:
            logger.error(f"Failed to save project config: {e}")

    def _get_timestamp(self) -> str:
        """現在のタイムスタンプを取得"""
        from datetime import datetime

        return datetime.now().isoformat()

    def get_active_config(self, project_path: str | None = None) -> dict[str, Any]:
        """現在アクティブな設定を取得（マージ済み）"""
        if project_path:
            project_config = self.detect_project_config(project_path)
            if project_config:
                self.current_project = project_config

        if not self.current_project:
            return self.global_config

        # グローバル設定とプロジェクト設定をマージ
        merged = self.global_config.copy()
        project_dict = asdict(self.current_project)

        # プロジェクト設定で上書き
        for key, value in project_dict.items():
            if value is not None and value not in ([], {}):
                if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                    merged[key].update(value)
                elif key in merged and isinstance(merged[key], list) and isinstance(value, list):
                    # リストは結合ではなく置き換え
                    merged[key] = value
                else:
                    merged[key] = value

        return merged

    def apply_config(self, config: dict[str, Any]) -> None:
        """設定を適用"""
        # 環境変数を設定
        if "env_vars" in config:
            for key, value in config["env_vars"].items():
                # プロジェクトパスを置換
                if "${project_path}" in value:
                    value = value.replace("${project_path}", config.get("project_path", "."))
                os.environ[key] = value
                logger.debug(f"Set environment variable: {key}={value}")

        # MCPサーバー設定を適用
        if "mcp_server_config" in config:
            # MCPサーバーの設定を更新するロジックをここに実装
            pass

    def get_tool_shortcut(self, shortcut: str) -> str | None:
        """ツールショートカットを取得"""
        if self.current_project:
            return self.current_project.tool_shortcuts.get(shortcut)
        return None

    def is_flag_enabled(self, flag: str) -> bool:
        """フラグが有効かチェック"""
        if self.current_project:
            if flag in self.current_project.disabled_flags:
                return False
            if flag in self.current_project.default_flags:
                return True
        return False

    def is_mcp_server_enabled(self, server: str) -> bool:
        """MCPサーバーが有効かチェック"""
        if self.current_project:
            if server in self.current_project.disabled_mcp_servers:
                return False
            if server in self.current_project.enabled_mcp_servers:
                return True
        return False

    def get_validation_rules(self) -> list[str]:
        """検証ルールを取得"""
        if self.current_project:
            return self.current_project.validation_rules
        return []

    def get_custom_rules(self) -> list[dict[str, Any]]:
        """カスタムルールを取得"""
        if self.current_project:
            return self.current_project.custom_rules
        return []

    def update_config(self, key: str, value: Any) -> None:
        """設定を更新"""
        if self.current_project:
            if hasattr(self.current_project, key):
                setattr(self.current_project, key, value)
                self.current_project.updated_at = self._get_timestamp()
                self._save_project_config(self.current_project)
                logger.info(f"Updated config: {key}={value}")

    def get_project_summary(self, project_path: str) -> dict[str, Any]:
        """プロジェクトサマリーを取得"""
        config = self.detect_project_config(project_path)
        if not config:
            return {"status": "No project configuration found"}

        return {
            "project_name": config.project_name,
            "project_path": config.project_path,
            "version": config.version,
            "flags": {
                "default": config.default_flags,
                "disabled": config.disabled_flags,
            },
            "mcp_servers": {
                "enabled": config.enabled_mcp_servers,
                "disabled": config.disabled_mcp_servers,
            },
            "automation": {
                "auto_sync": config.auto_sync,
                "auto_test": config.auto_test,
                "auto_commit": config.auto_commit,
                "auto_format": config.auto_format,
            },
            "performance": {
                "max_parallel_tasks": config.max_parallel_tasks,
                "token_limit": config.token_limit,
                "cache_enabled": config.performance_optimization.get("cache_enabled", False),
            },
            "shortcuts": len(config.tool_shortcuts),
            "custom_rules": len(config.custom_rules),
            "validation_rules": len(config.validation_rules),
        }


# Singleton instance
_config_manager = ProjectConfigManager()


def get_config_manager() -> ProjectConfigManager:
    """Get singleton config manager"""
    return _config_manager


# Example usage
def example_usage() -> None:
    """Example configuration usage"""

    # Get config manager
    config_manager = get_config_manager()

    # Detect project config
    project_config = config_manager.detect_project_config(".")
    if project_config:
        print(f"Found project config: {project_config.project_name}")
    else:
        print("No project config found, creating default...")
        project_config = config_manager.create_project_config(".")

    # Get active config
    active_config = config_manager.get_active_config(".")
    print(f"Active config: {json.dumps(active_config, indent=2)}")

    # Apply configuration
    config_manager.apply_config(active_config)

    # Get tool shortcut
    shortcut = config_manager.get_tool_shortcut("test")
    print(f"Test shortcut: {shortcut}")

    # Check if flag is enabled
    is_parallel = config_manager.is_flag_enabled("--parallel")
    print(f"Parallel flag enabled: {is_parallel}")

    # Check if MCP server is enabled
    is_github_enabled = config_manager.is_mcp_server_enabled("github")
    print(f"GitHub MCP server enabled: {is_github_enabled}")

    # Get project summary
    summary = config_manager.get_project_summary(".")
    print(f"Project summary: {json.dumps(summary, indent=2)}")


if __name__ == "__main__":
    example_usage()
