#!/usr/bin/env python3
"""
MCPサーバーレジストリ
MCP Server Registry

サーバータイプとインストール済みプラグインのメタデータを管理
"""

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class ServerTypeSpec:
    """サーバータイプ仕様"""

    port_range: tuple[int, int]
    requires_port: bool
    default_enabled: bool
    icon: str
    description: str
    external_managed: bool = False


@dataclass
class PluginInfo:
    """プラグイン情報"""

    name: str
    type: str
    plugin_dir: str
    manifest_path: str
    version: str = "1.0.0"
    enabled: bool = True


class ServerRegistry:
    """
    MCPサーバーレジストリ

    サーバータイプとプラグインのメタデータを管理
    """

    REGISTRY_FILE = "mcp_server_registry.json"

    # デフォルトのサーバータイプ定義
    DEFAULT_SERVER_TYPES = {
        "api_server": ServerTypeSpec(
            port_range=(8000, 8099),
            requires_port=True,
            default_enabled=True,
            icon="🌐",
            description="REST APIサーバー",
        ),
        "consultation": ServerTypeSpec(
            port_range=(8100, 8199),
            requires_port=False,
            default_enabled=True,
            icon="🤝",
            description="協議システムサーバー",
        ),
        "dashboard": ServerTypeSpec(
            port_range=(8200, 8299),
            requires_port=True,
            default_enabled=False,
            icon="📊",
            description="ダッシュボード",
        ),
        "serena": ServerTypeSpec(
            port_range=(8300, 8399),
            requires_port=True,
            default_enabled=False,
            icon="🌟",
            description="高度なコード操作サーバー",
            external_managed=True,
        ),
        "codex": ServerTypeSpec(
            port_range=(8400, 8499),
            requires_port=False,
            default_enabled=False,
            icon="🤖",
            description="Codex MCPサーバー",
        ),
        "guardian": ServerTypeSpec(
            port_range=(8500, 8599),
            requires_port=False,
            default_enabled=False,
            icon="🛡️",
            description="PDCAガーディアンシステム",
        ),
        "monitoring": ServerTypeSpec(
            port_range=(8600, 8699),
            requires_port=False,
            default_enabled=False,
            icon="📈",
            description="モニタリングシステム",
        ),
        "custom": ServerTypeSpec(
            port_range=(9000, 9999),
            requires_port=True,
            default_enabled=False,
            icon="🔧",
            description="カスタムサーバー",
        ),
        "design": ServerTypeSpec(
            port_range=(8700, 8799),
            requires_port=False,
            default_enabled=False,
            icon="🎨",
            description="デザインツール連携",
        ),
        "ios_dev": ServerTypeSpec(
            port_range=(8800, 8899),
            requires_port=False,
            default_enabled=False,
            icon="📱",
            description="iOS開発ツール",
        ),
        "quality": ServerTypeSpec(
            port_range=(8900, 8999),
            requires_port=False,
            default_enabled=False,
            icon="✅",
            description="コード品質分析",
        ),
        "mobile_security": ServerTypeSpec(
            port_range=(9100, 9199),
            requires_port=True,
            default_enabled=False,
            icon="🔒",
            description="モバイルセキュリティ",
        ),
        "testing": ServerTypeSpec(
            port_range=(9200, 9299),
            requires_port=False,
            default_enabled=False,
            icon="🧪",
            description="テスト自動化",
        ),
        "mobile_dev": ServerTypeSpec(
            port_range=(9300, 9399),
            requires_port=False,
            default_enabled=False,
            icon="📲",
            description="モバイル開発",
        ),
    }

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

        self.registry_file = self.project_root / self.REGISTRY_FILE
        self.server_types: dict[str, ServerTypeSpec] = {}
        self.plugins: dict[str, PluginInfo] = {}

        # レジストリを読み込み（存在しない場合はデフォルトで初期化）
        self._load_or_initialize()

    def _load_or_initialize(self) -> None:
        """レジストリを読み込み、または初期化"""
        if self.registry_file.exists():
            self._load_registry()
        else:
            # デフォルトのサーバータイプで初期化
            self.server_types = self.DEFAULT_SERVER_TYPES.copy()
            self._save_registry()
            logger.info(f"Initialized server registry at {self.registry_file}")

    def _load_registry(self) -> None:
        """レジストリファイルを読み込み"""
        try:
            with open(self.registry_file, encoding="utf-8") as f:
                data = json.load(f)

            # サーバータイプを復元
            self.server_types = {}
            for name, spec in data.get("server_types", {}).items():
                self.server_types[name] = ServerTypeSpec(
                    port_range=tuple(spec["port_range"]),
                    requires_port=spec["requires_port"],
                    default_enabled=spec["default_enabled"],
                    icon=spec["icon"],
                    description=spec["description"],
                    external_managed=spec.get("external_managed", False),
                )

            # プラグイン情報を復元
            self.plugins = {}
            for name, info in data.get("installed_plugins", {}).items():
                self.plugins[name] = PluginInfo(**info)

            logger.info(
                f"Loaded server registry: {len(self.server_types)} types, "
                f"{len(self.plugins)} plugins"
            )

        except Exception as e:
            logger.error(f"Failed to load registry: {e}")
            # デフォルトで初期化
            self.server_types = self.DEFAULT_SERVER_TYPES.copy()

    def _save_registry(self) -> None:
        """レジストリファイルを保存"""
        data = {
            "server_types": {
                name: {
                    "port_range": list(spec.port_range),
                    "requires_port": spec.requires_port,
                    "default_enabled": spec.default_enabled,
                    "icon": spec.icon,
                    "description": spec.description,
                    "external_managed": spec.external_managed,
                }
                for name, spec in self.server_types.items()
            },
            "installed_plugins": {name: asdict(plugin) for name, plugin in self.plugins.items()},
        }

        with open(self.registry_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved server registry to {self.registry_file}")

    def get_server_type(self, type_name: str) -> ServerTypeSpec | None:
        """
        サーバータイプ仕様を取得

        Args:
            type_name: サーバータイプ名

        Returns:
            サーバータイプ仕様（存在しない場合はNone）
        """
        return self.server_types.get(type_name)

    def get_port_range(self, type_name: str) -> tuple[int, int]:
        """
        サーバータイプのポート範囲を取得

        Args:
            type_name: サーバータイプ名

        Returns:
            ポート範囲 (start, end)

        Raises:
            ValueError: 未知のサーバータイプ
        """
        spec = self.server_types.get(type_name)
        if spec is None:
            # 未知のタイプはcustomとして扱う
            logger.warning(f"Unknown server type '{type_name}', " "using custom port range")
            spec = self.server_types.get("custom")

        return spec.port_range

    def add_server_type(
        self,
        type_name: str,
        port_range: tuple[int, int],
        requires_port: bool = True,
        default_enabled: bool = False,
        icon: str = "🔧",
        description: str = "Custom server type",
    ) -> None:
        """
        新しいサーバータイプを追加

        Args:
            type_name: サーバータイプ名
            port_range: ポート範囲 (start, end)
            requires_port: ポートが必要か
            default_enabled: デフォルトで有効か
            icon: アイコン
            description: 説明
        """
        if type_name in self.server_types:
            logger.warning(f"Server type '{type_name}' already exists, updating")

        self.server_types[type_name] = ServerTypeSpec(
            port_range=port_range,
            requires_port=requires_port,
            default_enabled=default_enabled,
            icon=icon,
            description=description,
        )

        self._save_registry()
        logger.info(f"Added server type: {type_name}")

    def remove_server_type(self, type_name: str) -> None:
        """
        サーバータイプを削除

        Args:
            type_name: サーバータイプ名
        """
        if type_name in self.DEFAULT_SERVER_TYPES:
            logger.warning(f"Cannot remove default server type '{type_name}'")
            return

        if type_name in self.server_types:
            del self.server_types[type_name]
            self._save_registry()
            logger.info(f"Removed server type: {type_name}")

    def list_server_types(self) -> list[str]:
        """全サーバータイプ名を取得"""
        return list(self.server_types.keys())

    def register_plugin(self, plugin: PluginInfo) -> None:
        """
        プラグインを登録

        Args:
            plugin: プラグイン情報
        """
        self.plugins[plugin.name] = plugin
        self._save_registry()
        logger.info(f"Registered plugin: {plugin.name}")

    def unregister_plugin(self, plugin_name: str) -> None:
        """
        プラグインを登録解除

        Args:
            plugin_name: プラグイン名
        """
        if plugin_name in self.plugins:
            del self.plugins[plugin_name]
            self._save_registry()
            logger.info(f"Unregistered plugin: {plugin_name}")

    def get_plugin(self, plugin_name: str) -> PluginInfo | None:
        """
        プラグイン情報を取得

        Args:
            plugin_name: プラグイン名

        Returns:
            プラグイン情報（存在しない場合はNone）
        """
        return self.plugins.get(plugin_name)

    def list_plugins(self) -> list[PluginInfo]:
        """全プラグイン情報を取得"""
        return list(self.plugins.values())

    def validate_port_range(self, port_range: tuple[int, int]) -> bool:
        """
        ポート範囲の妥当性を検証

        Args:
            port_range: ポート範囲 (start, end)

        Returns:
            妥当な場合True
        """
        start, end = port_range

        # 範囲チェック
        if not (1024 <= start <= 65535 and 1024 <= end <= 65535):
            logger.error(f"Port range {port_range} out of valid range (1024-65535)")
            return False

        if start >= end:
            logger.error(f"Invalid port range: start ({start}) >= end ({end})")
            return False

        # 既存のサーバータイプとの重複チェック
        for type_name, spec in self.server_types.items():
            existing_start, existing_end = spec.port_range

            # 範囲の重複チェック
            if start <= existing_end and end >= existing_start:
                logger.warning(
                    f"Port range {port_range} overlaps with " f"{type_name}: {spec.port_range}"
                )
                return False

        return True

    def print_registry(self) -> None:
        """レジストリ情報を表示"""
        print("\n" + "=" * 70)
        print("MCPサーバーレジストリ")
        print("=" * 70)

        print(f"\n📋 登録済みサーバータイプ ({len(self.server_types)}件):")
        for name, spec in sorted(self.server_types.items()):
            port_info = (
                f":{spec.port_range[0]}-{spec.port_range[1]}"
                if spec.requires_port
                else "ポート不要"
            )
            enabled_mark = "✅" if spec.default_enabled else "⏹️"
            print(f"  {spec.icon} {name:20} {port_info:15} " f"{enabled_mark} {spec.description}")

        if self.plugins:
            print(f"\n🔌 インストール済みプラグイン ({len(self.plugins)}件):")
            for plugin in sorted(self.plugins.values(), key=lambda p: p.name):
                status = "✅" if plugin.enabled else "⏹️"
                print(f"  {status} {plugin.name:20} v{plugin.version:8} " f"[{plugin.type}]")
        else:
            print("\n🔌 インストール済みプラグイン: なし")

        print("=" * 70)
