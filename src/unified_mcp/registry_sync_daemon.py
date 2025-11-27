#!/usr/bin/env python3
"""
レジストリ同期デーモン
Registry Sync Daemon

ポートレジストリと実際のシステム状態を定期的に同期
"""

import logging
import signal
import threading

logger = logging.getLogger(__name__)


class RegistrySyncDaemon:
    """
    レジストリ同期デーモン

    バックグラウンドで定期的に以下を実行:
    1. 外部プロセスのスキャン
    2. レジストリの更新
    3. Zombie割り当ての削除
    """

    def __init__(self, port_manager, port_conflict_detector, sync_interval: float = 30.0) -> None:
        """
        初期化

        Args:
            port_manager: PortManagerインスタンス
            port_conflict_detector: PortConflictDetectorインスタンス
            sync_interval: 同期間隔（秒）
        """
        self.port_manager = port_manager
        self.detector = port_conflict_detector
        self.sync_interval = sync_interval

        self._running = False
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def start(self) -> None:
        """デーモンを開始"""
        if self._running:
            logger.warning("Sync daemon is already running")
            return

        logger.info(f"Starting registry sync daemon (interval: {self.sync_interval}s)")
        self._running = True
        self._stop_event.clear()

        self._thread = threading.Thread(
            target=self._sync_loop, daemon=True, name="RegistrySyncDaemon"
        )
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        """
        デーモンを停止

        Args:
            timeout: 停止タイムアウト（秒）
        """
        if not self._running:
            logger.warning("Sync daemon is not running")
            return

        logger.info("Stopping registry sync daemon...")
        self._running = False
        self._stop_event.set()

        if self._thread:
            self._thread.join(timeout=timeout)
            if self._thread.is_alive():
                logger.warning("Sync daemon did not stop within timeout")
            else:
                logger.info("Sync daemon stopped successfully")

    def _sync_loop(self) -> None:
        """同期ループ"""
        logger.info("Sync loop started")

        while self._running and not self._stop_event.is_set():
            try:
                self.sync_once()
            except Exception as e:
                logger.error(f"Error in sync loop: {e}")

            # 次の同期まで待機（中断可能）
            self._stop_event.wait(timeout=self.sync_interval)

        logger.info("Sync loop terminated")

    def sync_once(self) -> None:
        """1回の同期を実行"""
        logger.debug("Starting sync cycle")

        try:
            # 1. Zombie割り当てのクリーンアップ
            self._cleanup_zombies()

            # 2. 外部プロセスのスキャンと警告
            self._scan_external_processes()

            # 3. PID情報の更新
            self._update_process_ids()

            logger.debug("Sync cycle completed")

        except Exception as e:
            logger.error(f"Sync cycle failed: {e}")

    def _cleanup_zombies(self) -> None:
        """Zombie割り当てをクリーンアップ"""
        try:
            conflicts = self.detector.detect_zombie_allocations(self.port_manager._load_registry())

            if conflicts:
                logger.info(f"Found {len(conflicts)} zombie allocations, cleaning up...")

                registry = self.port_manager._load_registry()

                for conflict in conflicts:
                    port = conflict.port
                    if port in registry:
                        alloc = registry[port]
                        alloc.is_active = False
                        registry[port] = alloc
                        logger.info(
                            f"Marked port {port} ({alloc.service_name}) as inactive (zombie)"
                        )

                self.port_manager._save_registry(registry)
                logger.info(f"Cleaned up {len(conflicts)} zombie allocations")

        except Exception as e:
            logger.error(f"Failed to cleanup zombies: {e}")

    def _scan_external_processes(self) -> None:
        """外部プロセスをスキャンして警告"""
        try:
            conflicts = self.detector.detect_unregistered_processes(
                self.port_manager._load_registry()
            )

            # MCP関連の未登録プロセスのみ警告
            mcp_conflicts = [c for c in conflicts if c.process_info.is_mcp_related]

            if mcp_conflicts:
                logger.warning(f"Detected {len(mcp_conflicts)} unregistered MCP-related processes:")
                for conflict in mcp_conflicts:
                    logger.warning(
                        f"  Port {conflict.port}: {conflict.process_info.name} "
                        f"(PID: {conflict.process_info.pid}) - {conflict.resolution_suggestion}"
                    )

        except Exception as e:
            logger.error(f"Failed to scan external processes: {e}")

    def _update_process_ids(self) -> None:
        """レジストリのプロセスID情報を更新"""
        try:
            registry = self.port_manager._load_registry()
            port_usage = self.detector.scan_system_ports()

            updated = 0

            for port, alloc in registry.items():
                if not alloc.is_active:
                    continue

                # 実際に使用中のプロセス情報を取得
                if port in port_usage:
                    process_info = port_usage[port]

                    # PIDが異なる場合は更新
                    if alloc.process_id != process_info.pid:
                        logger.debug(
                            f"Updating PID for port {port}: {alloc.process_id} -> {process_info.pid}"
                        )
                        alloc.process_id = process_info.pid
                        registry[port] = alloc
                        updated += 1

            if updated > 0:
                self.port_manager._save_registry(registry)
                logger.info(f"Updated {updated} process IDs in registry")

        except Exception as e:
            logger.error(f"Failed to update process IDs: {e}")

    def is_running(self) -> bool:
        """デーモンが実行中か確認"""
        return self._running and self._thread is not None and self._thread.is_alive()


class RegistrySyncDaemonManager:
    """
    レジストリ同期デーモンのシングルトン管理クラス

    プロジェクトごとに1つのデーモンインスタンスを管理
    """

    _instances: dict[str, RegistrySyncDaemon] = {}
    _lock = threading.Lock()

    @classmethod
    def get_daemon(
        cls, project_root: str, port_manager, port_conflict_detector, sync_interval: float = 30.0
    ) -> RegistrySyncDaemon:
        """
        プロジェクトのデーモンインスタンスを取得（なければ作成）

        Args:
            project_root: プロジェクトルート
            port_manager: PortManagerインスタンス
            port_conflict_detector: PortConflictDetectorインスタンス
            sync_interval: 同期間隔

        Returns:
            デーモンインスタンス
        """
        with cls._lock:
            if project_root not in cls._instances:
                daemon = RegistrySyncDaemon(port_manager, port_conflict_detector, sync_interval)
                cls._instances[project_root] = daemon
                logger.info(f"Created new sync daemon for project: {project_root}")

            return cls._instances[project_root]

    @classmethod
    def stop_all(cls, timeout: float = 5.0) -> None:
        """すべてのデーモンを停止"""
        with cls._lock:
            logger.info(f"Stopping {len(cls._instances)} sync daemons...")

            for project_root, daemon in cls._instances.items():
                try:
                    daemon.stop(timeout=timeout)
                except Exception as e:
                    logger.error(f"Failed to stop daemon for {project_root}: {e}")

            cls._instances.clear()
            logger.info("All sync daemons stopped")


# シグナルハンドラー（Ctrl+C等での終了時にデーモンを停止）
def _signal_handler(signum, frame) -> None:
    """シグナルハンドラー"""
    logger.info(f"Received signal {signum}, stopping sync daemons...")
    RegistrySyncDaemonManager.stop_all()


# シグナルハンドラーを登録
signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)
