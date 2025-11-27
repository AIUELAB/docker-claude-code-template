#!/usr/bin/env python3
"""
統合MCP管理システム - メインマネージャー
Unified MCP Management System - Main Manager

正式名称:
  - 日本語: 統合MCP管理システム
  - 英語: Unified MCP Management System
  - クラス名: UnifiedMCPManager

全てのMCPサーバー、プロセス、ポート、設定を統一的に管理
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from .config_manager import ConfigManager
from .port_conflict_detector import PortConflictDetector
from .port_manager import PortManager
from .process_manager import ProcessManager, ServiceInfo, ServiceStatus
from .process_validator import ProcessProjectValidator
from .project_isolator import ProjectIsolator

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class SystemHealth:
    """システムヘルス情報"""

    total_services: int
    running_services: int
    failed_services: int
    port_conflicts: int
    is_healthy: bool
    issues: list[str]


class UnifiedMCPManager:
    """
    統合MCP管理システム

    MCPサーバーとサービスのライフサイクル全体を管理:
    - プロセス管理（起動/停止/再起動/監視）
    - ポート管理（割り当て/競合検出/解放）
    - 設定管理（統一設定/マイグレーション）
    - プロジェクト分離（競合防止）
    """

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = Path(project_root).resolve()

        # 各マネージャーを初期化
        self.port_manager = PortManager(str(self.project_root))
        self.process_manager = ProcessManager(str(self.project_root))
        self.config_manager = ConfigManager(str(self.project_root))
        self.project_isolator = ProjectIsolator(str(self.project_root))

        # 🆕 ポート競合検出・自動回避システム
        self.conflict_detector = PortConflictDetector(port_manager=self.port_manager)

        # 🆕 プロセス所属検証システム（RC-1対策: 別プロジェクトのプロセス検出）
        self.process_validator = ProcessProjectValidator(str(self.project_root))

        # 設定を読み込み
        self.config = self.config_manager.load_config()

        logger.info(f"Initialized UnifiedMCPManager for project: " f"{self.config.project_name}")

    def start_all_services(self) -> None:
        """全ての自動起動サービスを依存関係順に開始"""
        servers = self.config_manager.get_auto_start_servers()

        logger.info(f"Starting {len(servers)} auto-start services with dependency resolution...")

        # 依存関係解決による起動順序決定
        started = set()
        pending = {s.name: s for s in servers}
        max_iterations = len(servers) * 2  # 循環依存検出用
        iteration = 0

        while pending and iteration < max_iterations:
            iteration += 1
            progress_made = False

            for name in list(pending.keys()):
                server = pending[name]

                # 依存関係チェック
                deps = server.depends_on or []
                deps_satisfied = all(dep in started for dep in deps)

                if deps_satisfied:
                    try:
                        logger.info(f"Starting {name} (dependencies: {deps or 'none'})")
                        self.start_service(name)
                        started.add(name)
                        pending.pop(name)
                        progress_made = True
                    except Exception as e:
                        logger.error(f"Failed to start {name}: {e}")
                        # 失敗したサービスも削除して他のサービスは起動継続
                        pending.pop(name)
                        progress_made = True

            if not progress_made:
                # 進捗なし = 循環依存または全て失敗
                if pending:
                    logger.error(
                        f"Cannot start services due to circular dependency "
                        f"or missing dependencies: {list(pending.keys())}"
                    )
                break

        logger.info(f"Started {len(started)}/{len(servers)} services successfully")

    def start_service(
        self, service_name: str, auto_resolve_conflicts: bool = True, force_safe_mode: bool = False
    ) -> ServiceInfo:
        """
        サービスを起動（自動競合回避機能付き）

        Args:
            service_name: サービス名
            auto_resolve_conflicts: ポート競合を自動解決するか
            force_safe_mode: 強制的に安全モード（allocate_port_safe）を使用

        Returns:
            サービス情報
        """
        # 設定を取得
        server_config = self.config_manager.get_server_config(service_name)
        if not server_config:
            raise ValueError(f"Service {service_name} not found in config")

        if not server_config.enabled:
            raise ValueError(f"Service {service_name} is disabled")

        # 🆕 Step 1: プロジェクト所属検証（RC-1対策: 別プロジェクトのプロセス検出）
        port = None
        if server_config.port:
            # まず、ポートが別プロジェクトのプロセスに占有されていないか検証
            is_valid, warning, ownership = self.process_validator.validate_port_ownership(
                port=server_config.port, service_name=service_name
            )

            if not is_valid:
                logger.error(f"🚨 {warning}")
                logger.error(
                    "   別プロジェクトのプロセスがポートを占有しています。"
                    "そのプロセスを停止するか、別のポートを使用してください。"
                )
                if ownership:
                    logger.error(
                        f"   占有プロセス: PID {ownership.pid}, プロジェクト: {ownership.project_root}"
                    )
                    logger.error(f"   コマンドライン: {ownership.cmdline}")
                    logger.error(f"   作業ディレクトリ: {ownership.cwd}")

                    # 代替ポートを提案
                    alternative_port = self.port_manager.allocate_port_safe(
                        service_name=service_name, service_type=server_config.type
                    )
                    logger.warning(f"💡 代替ポート {alternative_port} の使用を検討してください。")

                raise RuntimeError(
                    f"Port {server_config.port} は別プロジェクトのプロセス (PID {ownership.pid if ownership else 'unknown'}) "
                    f"に占有されています。先にそのプロセスを停止してください。"
                )

            # 🆕 Step 2: ポート競合を自動回避
            if auto_resolve_conflicts or force_safe_mode:
                # 競合検出と自動解決（デフォルト動作）
                try:
                    resolved_port, resolution_msg = self.conflict_detector.auto_resolve_conflict(
                        port=server_config.port,
                        service_name=service_name,
                        service_type=server_config.type,
                    )
                    if resolved_port != server_config.port:
                        logger.warning(resolution_msg)
                        # 設定も更新（永続化）
                        self.config_manager.update_server_port(service_name, resolved_port)
                    port = resolved_port
                except Exception as e:
                    logger.error(f"Auto-resolution failed for {service_name}: {e}")
                    # フォールバック: 安全な割り当て
                    port = self.port_manager.allocate_port_safe(
                        service_name=service_name,
                        service_type=server_config.type,
                        preferred_port=server_config.port,
                    )
            else:
                # 従来の方法（非推奨）
                port = self.port_manager.allocate_port(
                    service_name=service_name,
                    service_type=server_config.type,
                    preferred_port=server_config.port,
                )
        elif server_config.type in ["api_server", "dashboard"]:
            # ポート指定がない場合は自動割り当て（常に安全モード）
            port = self.port_manager.allocate_port_safe(
                service_name=service_name,
                service_type=server_config.type,
            )

        # プロジェクト分離用の環境変数を追加
        env = server_config.env or {}
        env.update(self.project_isolator.generate_isolation_env())
        env.update(self.config.global_env or {})

        # ログファイルパス
        log_file = str(
            self.project_root
            / "logs"
            / self.project_isolator.get_isolated_log_file_name(service_name)
        )

        # サービスを起動
        pid = self.process_manager.start_service(
            service_name=service_name,
            command=server_config.command,
            service_type=server_config.type,
            port=port,
            log_file=log_file,
            env=env,
        )

        # ポート割り当てを更新（プロセスIDを記録）
        if port:
            self.port_manager.allocate_port(
                service_name=service_name,
                service_type=server_config.type,
                preferred_port=port,
                process_id=pid,
            )

        service_info = self.process_manager.get_service_info(service_name)
        logger.info(f"✅ Started {service_name} (PID: {pid}, Port: {port})")

        return service_info

    def stop_service(self, service_name: str) -> None:
        """
        サービスを停止

        Args:
            service_name: サービス名
        """
        # サービス情報を取得
        service_info = self.process_manager.get_service_info(service_name)

        # サービスを停止
        success = self.process_manager.stop_service(service_name)

        # ポートを解放
        if service_info and service_info.port:
            self.port_manager.release_port(service_info.port)

        if success:
            logger.info(f"⏹️  Stopped {service_name}")
        else:
            logger.warning(f"⚠️  Failed to stop {service_name}")

    def stop_all_services(self) -> None:
        """全サービスを停止"""
        services = self.process_manager.list_services()

        logger.info(f"Stopping {len(services)} services...")

        for service in services:
            try:
                self.stop_service(service.name)
            except Exception as e:
                logger.error(f"Failed to stop {service.name}: {e}")

    def restart_service(self, service_name: str) -> None:
        """
        サービスを再起動

        Args:
            service_name: サービス名
        """
        logger.info(f"Restarting {service_name}...")
        self.stop_service(service_name)
        self.start_service(service_name)

    def get_service_status(self, service_name: str) -> ServiceStatus:
        """
        サービス状態を取得

        Args:
            service_name: サービス名

        Returns:
            サービス状態
        """
        # サービス設定からhealth_check設定を取得
        service_config = self.config.mcp_servers.get(service_name)
        health_check = service_config.health_check if service_config else None

        return self.process_manager.get_service_status(service_name, health_check)

    def list_services(self) -> list[ServiceInfo]:
        """全サービス一覧を取得（health_check設定を適用）"""
        services = []

        for info_file in self.process_manager.pid_dir.glob("*.json"):
            service_name = info_file.stem
            service_info = self.process_manager.get_service_info(service_name)

            if service_info:
                # サービス設定からhealth_check設定を取得
                service_config = self.config.mcp_servers.get(service_name)
                health_check = service_config.health_check if service_config else None

                # health_check設定を使用してステータスを更新
                status = self.process_manager.get_service_status(service_name, health_check)
                service_info.status = status.value
                services.append(service_info)

        return services

    def get_system_health(self) -> SystemHealth:
        """システムヘルス状態を取得"""
        services = self.list_services()
        port_conflicts = self.port_manager.detect_conflicts()

        running = sum(1 for s in services if s.status == ServiceStatus.RUNNING.value)
        failed = sum(1 for s in services if s.status == ServiceStatus.FAILED.value)

        issues = []

        # ポート競合チェック
        if port_conflicts:
            issues.extend([c["message"] for c in port_conflicts])

        # 失敗したサービスチェック
        for service in services:
            if service.status == ServiceStatus.FAILED.value:
                issues.append(f"Service {service.name} has failed")

        is_healthy = len(issues) == 0 and failed == 0

        return SystemHealth(
            total_services=len(services),
            running_services=running,
            failed_services=failed,
            port_conflicts=len(port_conflicts),
            is_healthy=is_healthy,
            issues=issues,
        )

    def cleanup(self) -> None:
        """システムクリーンアップ（強化版）"""
        logger.info("Running enhanced system cleanup...")

        # Phase 1: 死んだプロセスのクリーンアップ
        self.process_manager.cleanup_dead_services()

        # Phase 2: 無効なポート割り当てのクリーンアップ
        self.port_manager.cleanup_stale_allocations()

        # Phase 3: PIDファイルとレジストリの同期検証
        self._sync_pid_files_with_registry()

        logger.info("✨ Cleanup completed")

    def _sync_pid_files_with_registry(self) -> None:
        """PIDファイルとポートレジストリの同期を検証・修正"""
        logger.info("Syncing PID files with port registry...")

        # ポートレジストリを読み込み
        registry = self.port_manager._load_registry()
        pid_files = list(self.process_manager.pid_dir.glob("*.json"))

        fixed_count = 0

        for pid_file in pid_files:
            try:
                with open(pid_file) as f:
                    pid_data = json.load(f)

                service_name = pid_data.get("name")
                pid = pid_data.get("pid")
                pid_file_port = pid_data.get("port")

                # PIDが実際に生きているか確認
                try:
                    import os

                    os.kill(pid, 0)
                    process_alive = True
                except (OSError, TypeError):
                    process_alive = False

                if not process_alive:
                    # プロセス死亡 → PIDファイルを削除
                    logger.info(f"Removing dead PID file: {service_name} (PID {pid})")
                    pid_file.unlink()
                    fixed_count += 1

                    # レジストリからも削除
                    if pid_file_port and pid_file_port in registry:
                        alloc = registry[pid_file_port]
                        if alloc.service_name == service_name:
                            registry.pop(pid_file_port)
                            logger.info(f"Removed registry entry for port {pid_file_port}")

            except Exception as e:
                logger.error(f"Error syncing {pid_file}: {e}")

        # レジストリを保存
        if fixed_count > 0:
            self.port_manager._save_registry(registry)
            logger.info(f"Synced {fixed_count} inconsistencies between PID files and registry")
        else:
            logger.info("PID files and registry are in sync")

    def force_cleanup(self) -> None:
        """強制クリーンアップ（全死亡プロセスとレジストリ不整合を解消）"""
        logger.info("Running FORCE cleanup...")

        # 全死亡プロセスを強制削除
        removed = self.port_manager.force_cleanup_dead_processes()

        # プロセス管理の死亡サービスクリーンアップ
        self.process_manager.cleanup_dead_services()

        logger.info(f"✨ Force cleanup completed: {removed} port allocations removed")

    def print_status(self) -> None:
        """システム状態を表示"""
        print("\n" + "=" * 70)
        print("統合MCP管理システム - ステータス")
        print(f"プロジェクト: {self.config.project_name}")
        print("=" * 70)

        # サービス一覧
        services = self.list_services()
        if services:
            print(f"\n📋 サービス一覧 ({len(services)}件):")
            for service in services:
                status_icon = {
                    ServiceStatus.RUNNING.value: "✅",
                    ServiceStatus.STOPPED.value: "⏹️",
                    ServiceStatus.FAILED.value: "❌",
                }.get(service.status, "❓")

                print(
                    f"  {status_icon} {service.name} "
                    f"(PID: {service.pid or 'N/A'}, "
                    f"Port: {service.port or 'N/A'})"
                )
        else:
            print("\n📋 サービス: なし")

        # ポート使用状況
        ports = self.port_manager.get_project_ports()
        if ports:
            print(f"\n🔌 ポート使用状況 ({len(ports)}件):")
            for alloc in ports:
                print(
                    f"  :{alloc.port} -> {alloc.service_name} "
                    f"(PID: {alloc.process_id or 'N/A'})"
                )

        # ヘルス状態
        health = self.get_system_health()
        print("\n🏥 ヘルス状態:")
        print(f"  総サービス数: {health.total_services}")
        print(f"  稼働中: {health.running_services}")
        print(f"  失敗: {health.failed_services}")
        print(f"  ポート競合: {health.port_conflicts}")

        if health.is_healthy:
            print("  状態: ✅ 正常")
        else:
            print("  状態: ⚠️  問題あり")
            for issue in health.issues:
                print(f"    - {issue}")

        print("=" * 70)
