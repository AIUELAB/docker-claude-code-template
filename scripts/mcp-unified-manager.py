#!/usr/bin/env python3
"""
統合MCP管理システム - CLIツール
Unified MCP Management System - CLI Tool

使用方法:
    ./scripts/mcp-unified-manager.py status          # システム状態表示
    ./scripts/mcp-unified-manager.py start           # 全サービス起動
    ./scripts/mcp-unified-manager.py stop            # 全サービス停止
    ./scripts/mcp-unified-manager.py restart SERVICE # サービス再起動
    ./scripts/mcp-unified-manager.py cleanup         # システムクリーンアップ
"""

import argparse
import sys
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.unified_mcp import UnifiedMCPManager
from src.unified_mcp.plugin_manager import PluginManager
from src.unified_mcp.server_detector import ServerDetector
from src.unified_mcp.server_registry import ServerRegistry
from src.unified_mcp.template_generator import TemplateGenerator
from src.unified_mcp.validators.config_validator import ConfigValidator


def status_command(manager: UnifiedMCPManager) -> None:
    """システム状態を表示"""
    # 実プロセスと同期
    sync_results = manager.process_manager.sync_pid_files_with_reality()
    if sync_results:
        print(f"🔄 Auto-synced {len(sync_results)} service(s) with reality")
        print()

    manager.print_status()


def start_command(manager: UnifiedMCPManager, service: str | None = None) -> None:
    """サービスを起動"""
    if service:
        try:
            info = manager.start_service(service)
            print(f"✅ Started {service} (PID: {info.pid}, Port: {info.port or 'N/A'})")
        except Exception as e:
            print(f"❌ Failed to start {service}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("🚀 Starting all auto-start services...")
        manager.start_all_services()
        print("✅ All services started")


def stop_command(manager: UnifiedMCPManager, service: str | None = None) -> None:
    """サービスを停止"""
    if service:
        try:
            manager.stop_service(service)
            print(f"⏹️  Stopped {service}")
        except Exception as e:
            print(f"❌ Failed to stop {service}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("⏹️  Stopping all services...")
        manager.stop_all_services()
        print("✅ All services stopped")


def restart_command(manager: UnifiedMCPManager, service: str) -> None:
    """サービスを再起動"""
    if not service:
        print("❌ Service name required for restart", file=sys.stderr)
        sys.exit(1)

    try:
        manager.restart_service(service)
        print(f"🔄 Restarted {service}")
    except Exception as e:
        print(f"❌ Failed to restart {service}: {e}", file=sys.stderr)
        sys.exit(1)


def cleanup_command(manager: UnifiedMCPManager) -> None:
    """システムクリーンアップ"""
    print("🧹 Running system cleanup...")
    manager.cleanup()
    print("✅ Cleanup completed")


def force_cleanup_command(manager: UnifiedMCPManager) -> None:
    """強制クリーンアップ（全死亡プロセスとレジストリ不整合を解消）"""
    print("🔥 Running FORCE cleanup (all dead processes and registry inconsistencies)...")
    manager.force_cleanup()
    print("✅ Force cleanup completed")


def health_command(manager: UnifiedMCPManager) -> None:
    """ヘルス状態を表示"""
    # 実プロセスと同期
    sync_results = manager.process_manager.sync_pid_files_with_reality()
    if sync_results:
        print(f"🔄 Auto-synced {len(sync_results)} service(s) with reality")
        print()

    health = manager.get_system_health()

    print("=" * 70)
    print("🏥 System Health Check")
    print("=" * 70)
    print(f"Total Services: {health.total_services}")
    print(f"Running: {health.running_services}")
    print(f"Failed: {health.failed_services}")
    print(f"Port Conflicts: {health.port_conflicts}")
    print()

    if health.is_healthy:
        print("✅ Status: HEALTHY")
    else:
        print("⚠️  Status: ISSUES DETECTED")
        print()
        print("Issues:")
        for issue in health.issues:
            print(f"  - {issue}")

    sys.exit(0 if health.is_healthy else 1)


def list_command(manager: UnifiedMCPManager) -> None:
    """サービス一覧を表示"""
    services = manager.list_services()

    if not services:
        print("No services found")
        return

    print("=" * 70)
    print(f"Services ({len(services)})")
    print("=" * 70)

    for service in services:
        status_icon = {
            "running": "✅",
            "stopped": "⏹️",
            "failed": "❌",
        }.get(service.status, "❓")

        print(f"{status_icon} {service.name}")
        print(f"   Type: {service.service_type}")
        print(f"   PID: {service.pid or 'N/A'}")
        print(f"   Port: {service.port or 'N/A'}")
        print(f"   Status: {service.status}")
        if service.log_file:
            print(f"   Log: {service.log_file}")
        print()


def sync_command(manager: UnifiedMCPManager) -> None:
    """PIDファイルと実プロセス状態を同期"""
    print("=" * 70)
    print("🔄 PID Synchronization")
    print("=" * 70)
    print()

    results = manager.process_manager.sync_pid_files_with_reality()

    if not results:
        print("✅ All PID files are already up-to-date")
        return

    print(f"📊 Updated {len(results)} service(s):")
    print()

    for service_name, changes in results.items():
        old_pid = changes["old_pid"]
        new_pid = changes["new_pid"]
        print(f"  🔄 {service_name}:")
        print(f"     Old PID: {old_pid}")
        print(f"     New PID: {new_pid}")
        print()

    print("✨ Synchronization complete")


def discover_command(project_root: str) -> None:
    """プロジェクトをスキャンして潜在的なサーバーを検出"""
    detector = ServerDetector(project_root)
    detected = detector.scan_project()
    detector.print_detection_report(detected)


def add_command(
    project_root: str,
    name: str,
    server_type: str = "custom",
    port: int | None = None,
    template: str | None = None
) -> None:
    """新規サーバーを追加"""
    print(f"🆕 Creating new server: {name}")

    # TemplateGeneratorでプラグインを作成
    generator = TemplateGenerator(project_root)
    plugin_dir = generator.create_plugin_scaffold(
        name=name,
        server_type=server_type,
        port=port,
        description=f"{name} - Auto-generated MCP server"
    )

    print(f"✅ Created plugin at: {plugin_dir}")

    # PluginManagerで登録
    plugin_manager = PluginManager(project_root)
    plugins = plugin_manager.discover_plugins()

    # 追加したプラグインを探す
    for plugin in plugins:
        if plugin.name == name:
            if plugin_manager.register_plugin(plugin):
                print(f"✅ Registered plugin: {name}")
            break

    print("\n次のステップ:")
    print(f"  1. {plugin_dir}/{name}.py を編集して実装")
    print("  2. mcp_unified_config.yaml に設定を追加")
    print(f"  3. python3 scripts/mcp-unified-manager.py start {name}")


def plugins_command(project_root: str, subcommand: str, plugin_name: str | None = None) -> None:
    """プラグイン管理コマンド"""
    plugin_manager = PluginManager(project_root)

    if subcommand == "list":
        plugin_manager.print_plugins()

    elif subcommand == "discover":
        print("🔍 Discovering plugins...")
        plugins = plugin_manager.discover_plugins()
        print(f"✅ Found {len(plugins)} plugins")
        for plugin in plugins:
            print(f"  - {plugin.name} v{plugin.version} [{plugin.type}]")

    elif subcommand == "install":
        if not plugin_name:
            print("❌ Plugin name required for install", file=sys.stderr)
            sys.exit(1)

        # TODO: プラグインのインストールロジック
        print(f"Installing plugin: {plugin_name}")
        print("⚠️  Plugin installation not implemented yet")

    elif subcommand == "uninstall":
        if not plugin_name:
            print("❌ Plugin name required for uninstall", file=sys.stderr)
            sys.exit(1)

        if plugin_manager.uninstall_plugin(plugin_name):
            print(f"✅ Uninstalled plugin: {plugin_name}")
        else:
            print(f"❌ Failed to uninstall plugin: {plugin_name}", file=sys.stderr)
            sys.exit(1)


def validate_command(project_root: str) -> None:
    """設定を検証"""
    print("🔍 Validating configuration...")

    # ConfigManagerから設定を読み込み
    manager = UnifiedMCPManager(project_root)
    config = manager.config

    # Validatorで検証
    validator = ConfigValidator(project_root)
    is_valid = validator.validate_config(config)

    # レポートを表示
    validator.print_report()

    sys.exit(0 if is_valid else 1)


def registry_command(project_root: str) -> None:
    """サーバーレジストリを表示"""
    registry = ServerRegistry(project_root)
    registry.print_registry()


def generate_command(
    project_root: str,
    name: str,
    template: str = "custom",
    output: str | None = None
) -> None:
    """テンプレートから新規サーバーを生成"""
    print(f"📝 Generating server from template: {template}")

    generator = TemplateGenerator(project_root)

    # ファイルを生成
    files = generator.generate_server(
        name=name,
        server_type=template,
        description=f"{name} - Generated from {template} template"
    )

    # 出力先を決定
    if output:
        output_dir = Path(output)
    else:
        output_dir = Path(project_root) / "generated" / name

    output_dir.mkdir(parents=True, exist_ok=True)

    # ファイルを保存
    for filename, content in files.items():
        file_path = output_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Created: {file_path}")

    print(f"\n✅ Generated server at: {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Unified MCP Management System CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Service Management
  %(prog)s status                    # システム状態表示
  %(prog)s start                     # 全サービス起動
  %(prog)s start consultation_api   # 特定サービス起動
  %(prog)s stop                      # 全サービス停止
  %(prog)s restart consultation_api # サービス再起動
  %(prog)s cleanup                   # システムクリーンアップ
  %(prog)s health                    # ヘルスチェック
  %(prog)s list                      # サービス一覧

  # Plugin Management
  %(prog)s discover                  # プロジェクトスキャン
  %(prog)s add my_server --type api_server --port 8050
  %(prog)s plugins list              # プラグイン一覧
  %(prog)s plugins discover          # プラグイン検出
  %(prog)s validate                  # 設定検証
  %(prog)s registry                  # レジストリ表示
  %(prog)s generate my_server --template custom
        """
    )

    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root directory (default: current directory)"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Service management commands
    subparsers.add_parser("status", help="Show system status")

    start_parser = subparsers.add_parser("start", help="Start services")
    start_parser.add_argument("service", nargs="?", help="Service name (optional)")

    stop_parser = subparsers.add_parser("stop", help="Stop services")
    stop_parser.add_argument("service", nargs="?", help="Service name (optional)")

    restart_parser = subparsers.add_parser("restart", help="Restart service")
    restart_parser.add_argument("service", help="Service name")

    subparsers.add_parser("cleanup", help="Clean up system")
    subparsers.add_parser("health", help="Health check")
    subparsers.add_parser("list", help="List services")
    subparsers.add_parser("sync", help="Sync PID files with reality")

    # Plugin management commands
    subparsers.add_parser("discover", help="Scan project for potential servers")

    add_parser = subparsers.add_parser("add", help="Add new server")
    add_parser.add_argument("name", help="Server name")
    add_parser.add_argument("--type", default="custom", help="Server type (default: custom)")
    add_parser.add_argument("--port", type=int, help="Port number")
    add_parser.add_argument("--template", help="Template name")

    plugins_parser = subparsers.add_parser("plugins", help="Manage plugins")
    plugins_parser.add_argument(
        "subcommand",
        choices=["list", "discover", "install", "uninstall"],
        help="Plugin subcommand"
    )
    plugins_parser.add_argument("plugin_name", nargs="?", help="Plugin name")

    subparsers.add_parser("validate", help="Validate configuration")
    subparsers.add_parser("registry", help="Show server registry")

    generate_parser = subparsers.add_parser("generate", help="Generate server from template")
    generate_parser.add_argument("name", help="Server name")
    generate_parser.add_argument("--template", default="custom", help="Template name")
    generate_parser.add_argument("--output", help="Output directory")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    project_root = args.project_root

    # コマンド実行
    try:
        # Commands that don't need UnifiedMCPManager
        if args.command == "discover":
            discover_command(project_root)
        elif args.command == "add":
            add_command(
                project_root,
                args.name,
                server_type=args.type,
                port=args.port,
                template=args.template
            )
        elif args.command == "plugins":
            plugins_command(project_root, args.subcommand, args.plugin_name)
        elif args.command == "validate":
            validate_command(project_root)
        elif args.command == "registry":
            registry_command(project_root)
        elif args.command == "generate":
            generate_command(
                project_root,
                args.name,
                template=args.template,
                output=args.output
            )
        else:
            # Commands that need UnifiedMCPManager
            try:
                manager = UnifiedMCPManager(project_root)
            except Exception as e:
                print(f"❌ Failed to initialize manager: {e}", file=sys.stderr)
                sys.exit(1)

            if args.command == "status":
                status_command(manager)
            elif args.command == "start":
                start_command(manager, getattr(args, 'service', None))
            elif args.command == "stop":
                stop_command(manager, getattr(args, 'service', None))
            elif args.command == "restart":
                restart_command(manager, args.service)
            elif args.command == "cleanup":
                cleanup_command(manager)
            elif args.command == "health":
                health_command(manager)
            elif args.command == "list":
                list_command(manager)
            elif args.command == "sync":
                sync_command(manager)

    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
