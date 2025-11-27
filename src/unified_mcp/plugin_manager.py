#!/usr/bin/env python3
"""
MCPプラグイン管理システム
MCP Plugin Manager

プラグインの検出、登録、検証、設定生成を行う
"""

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .config_manager import MCPServerConfig
from .server_registry import PluginInfo, ServerRegistry

logger = logging.getLogger(__name__)


@dataclass
class PluginManifest:
    """
    プラグインマニフェスト

    plugins/{plugin_name}/manifest.json の構造
    """

    name: str
    version: str
    type: str
    description: str
    port_range: list[int] | None = None
    requires_port: bool = True
    command: list[str] | None = None
    env_required: list[str] | None = None
    env_optional: dict[str, str] | None = None
    dependencies: list[str] | None = None
    auto_start: bool = False
    health_check: dict[str, Any] | None = None
    icon: str = "🔧"

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PluginManifest":
        """辞書から生成"""
        return cls(**data)


class PluginManager:
    """
    MCPプラグイン管理システム

    プラグインディレクトリをスキャンして、プラグインを検出・登録・管理
    """

    PLUGIN_DIR_NAME = "plugins"
    MANIFEST_FILENAME = "manifest.json"

    def __init__(self, project_root: str | None = None) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート（None の場合はカレントディレクトリ）
        """
        if project_root:
            self.project_root = Path(project_root).resolve()
        else:
            self.project_root = Path.cwd()

        self.plugin_dir = self.project_root / self.PLUGIN_DIR_NAME
        self.registry = ServerRegistry(str(self.project_root))

        # プラグインディレクトリを作成
        self.plugin_dir.mkdir(exist_ok=True)

        logger.info(f"Initialized PluginManager at {self.project_root}")

    def discover_plugins(self) -> list[PluginManifest]:
        """
        プラグインディレクトリをスキャンしてプラグインを検出

        Returns:
            検出されたプラグインマニフェストのリスト
        """
        plugins = []

        if not self.plugin_dir.exists():
            logger.warning(f"Plugin directory not found: {self.plugin_dir}")
            return plugins

        # plugins/ 直下のディレクトリをスキャン
        for plugin_path in self.plugin_dir.iterdir():
            if not plugin_path.is_dir():
                continue

            manifest_path = plugin_path / self.MANIFEST_FILENAME

            if not manifest_path.exists():
                logger.debug(f"Skipping {plugin_path.name} " "(no manifest.json found)")
                continue

            try:
                manifest = self.load_manifest(manifest_path)
                plugins.append(manifest)
                logger.info(f"Discovered plugin: {manifest.name}")
            except Exception as e:
                logger.error(f"Failed to load manifest from {manifest_path}: {e}")

        return plugins

    def load_manifest(self, manifest_path: Path) -> PluginManifest:
        """
        マニフェストファイルを読み込み

        Args:
            manifest_path: マニフェストファイルのパス

        Returns:
            プラグインマニフェスト

        Raises:
            ValueError: マニフェストの検証に失敗
        """
        with open(manifest_path, encoding="utf-8") as f:
            data = json.load(f)

        manifest = PluginManifest.from_dict(data)

        # 基本的な検証
        if not self.validate_manifest(manifest):
            raise ValueError(f"Invalid manifest: {manifest_path}")

        return manifest

    def validate_manifest(self, manifest: PluginManifest) -> bool:
        """
        マニフェストの妥当性を検証

        Args:
            manifest: プラグインマニフェスト

        Returns:
            妥当な場合True
        """
        # 必須フィールドチェック
        if not manifest.name:
            logger.error("Manifest missing required field: name")
            return False

        if not manifest.version:
            logger.error("Manifest missing required field: version")
            return False

        if not manifest.type:
            logger.error("Manifest missing required field: type")
            return False

        # コマンドチェック
        if manifest.requires_port and not manifest.command:
            logger.error(f"Plugin {manifest.name} requires port but " "has no command defined")
            return False

        # ポート範囲チェック
        if manifest.port_range:
            if len(manifest.port_range) != 2:
                logger.error(f"Invalid port_range for {manifest.name}: " "must be [start, end]")
                return False

            start, end = manifest.port_range
            if not (1024 <= start <= 65535 and 1024 <= end <= 65535):
                logger.error(f"Port range {manifest.port_range} out of " "valid range (1024-65535)")
                return False

            if start >= end:
                logger.error(
                    f"Invalid port range for {manifest.name}: " f"start ({start}) >= end ({end})"
                )
                return False

        return True

    def register_plugin(self, manifest: PluginManifest) -> bool:
        """
        プラグインを登録

        Args:
            manifest: プラグインマニフェスト

        Returns:
            登録成功の場合True
        """
        try:
            # マニフェストの検証
            if not self.validate_manifest(manifest):
                return False

            # カスタムサーバータイプの場合、サーバータイプを登録
            if manifest.type == "custom" or manifest.type not in self.registry.list_server_types():
                if manifest.port_range:
                    port_range = tuple(manifest.port_range)
                    self.registry.add_server_type(
                        type_name=manifest.type,
                        port_range=port_range,
                        requires_port=manifest.requires_port,
                        default_enabled=False,
                        icon=manifest.icon,
                        description=manifest.description,
                    )

            # プラグイン情報を登録
            plugin_info = PluginInfo(
                name=manifest.name,
                type=manifest.type,
                plugin_dir=str(self.plugin_dir / manifest.name),
                manifest_path=str(self.plugin_dir / manifest.name / self.MANIFEST_FILENAME),
                version=manifest.version,
                enabled=True,
            )

            self.registry.register_plugin(plugin_info)

            logger.info(f"Successfully registered plugin: {manifest.name}")
            return True

        except Exception as e:
            logger.error(f"Failed to register plugin {manifest.name}: {e}")
            return False

    def unregister_plugin(self, plugin_name: str) -> bool:
        """
        プラグインを登録解除

        Args:
            plugin_name: プラグイン名

        Returns:
            成功の場合True
        """
        try:
            self.registry.unregister_plugin(plugin_name)
            logger.info(f"Successfully unregistered plugin: {plugin_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to unregister plugin {plugin_name}: {e}")
            return False

    def generate_config(
        self,
        plugin_name: str,
        custom_port: int | None = None,
        custom_env: dict[str, str] | None = None,
    ) -> MCPServerConfig | None:
        """
        プラグインからMCPServerConfigを生成

        Args:
            plugin_name: プラグイン名
            custom_port: カスタムポート番号
            custom_env: カスタム環境変数

        Returns:
            MCPServerConfig（失敗時はNone）
        """
        # プラグイン情報を取得
        plugin_info = self.registry.get_plugin(plugin_name)
        if not plugin_info:
            logger.error(f"Plugin not found: {plugin_name}")
            return None

        # マニフェストを読み込み
        try:
            manifest_path = Path(plugin_info.manifest_path)
            manifest = self.load_manifest(manifest_path)
        except Exception as e:
            logger.error(f"Failed to load manifest for {plugin_name}: {e}")
            return None

        # 環境変数を準備
        env = {}
        if manifest.env_optional:
            env.update(manifest.env_optional)
        if custom_env:
            env.update(custom_env)

        # ポート番号を決定
        port = None
        if manifest.requires_port:
            port = custom_port or (manifest.port_range[0] if manifest.port_range else None)

        # MCPServerConfigを生成
        config = MCPServerConfig(
            name=plugin_name,
            type=manifest.type,
            enabled=plugin_info.enabled,
            port=port,
            command=manifest.command,
            env=env if env else None,
            auto_start=manifest.auto_start,
            depends_on=manifest.dependencies,
        )

        logger.info(f"Generated config for plugin: {plugin_name}")
        return config

    def install_plugin(
        self, manifest: PluginManifest, plugin_files: dict[str, str] | None = None
    ) -> bool:
        """
        プラグインをインストール

        Args:
            manifest: プラグインマニフェスト
            plugin_files: プラグインファイル（ファイル名: 内容）

        Returns:
            インストール成功の場合True
        """
        plugin_path = self.plugin_dir / manifest.name

        try:
            # プラグインディレクトリを作成
            plugin_path.mkdir(parents=True, exist_ok=True)

            # マニフェストを保存
            manifest_path = plugin_path / self.MANIFEST_FILENAME
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest.to_dict(), f, indent=2, ensure_ascii=False)

            # プラグインファイルを保存
            if plugin_files:
                for filename, content in plugin_files.items():
                    file_path = plugin_path / filename
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(content)

            # プラグインを登録
            self.register_plugin(manifest)

            logger.info(f"Successfully installed plugin: {manifest.name}")
            return True

        except Exception as e:
            logger.error(f"Failed to install plugin {manifest.name}: {e}")
            return False

    def uninstall_plugin(self, plugin_name: str) -> bool:
        """
        プラグインをアンインストール

        Args:
            plugin_name: プラグイン名

        Returns:
            アンインストール成功の場合True
        """
        plugin_info = self.registry.get_plugin(plugin_name)
        if not plugin_info:
            logger.error(f"Plugin not found: {plugin_name}")
            return False

        try:
            # プラグインディレクトリを削除
            plugin_path = Path(plugin_info.plugin_dir)
            if plugin_path.exists():
                import shutil

                shutil.rmtree(plugin_path)

            # レジストリから削除
            self.unregister_plugin(plugin_name)

            logger.info(f"Successfully uninstalled plugin: {plugin_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to uninstall plugin {plugin_name}: {e}")
            return False

    def list_plugins(self) -> list[PluginInfo]:
        """インストール済みプラグインを一覧表示"""
        return self.registry.list_plugins()

    def get_plugin_info(self, plugin_name: str) -> PluginInfo | None:
        """プラグイン情報を取得"""
        return self.registry.get_plugin(plugin_name)

    def print_plugins(self) -> None:
        """プラグイン一覧を表示"""
        plugins = self.list_plugins()

        print("\n" + "=" * 70)
        print("インストール済みプラグイン")
        print("=" * 70)

        if not plugins:
            print("\nプラグインはインストールされていません")
        else:
            print(f"\n📦 プラグイン ({len(plugins)}件):")
            for plugin in sorted(plugins, key=lambda p: p.name):
                status = "✅" if plugin.enabled else "⏹️"
                print(f"  {status} {plugin.name:25} v{plugin.version:8} " f"[{plugin.type}]")
                print(f"     📁 {plugin.plugin_dir}")

        print("=" * 70)
