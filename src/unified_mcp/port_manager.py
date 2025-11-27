#!/usr/bin/env python3
"""
統合MCPポート管理システム
Unified MCP Port Manager

プロジェクト間のポート競合を防止し、動的にポートを割り当てる
"""

import fcntl
import json
import logging
import os
import socket
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from .server_registry import ServerRegistry

logger = logging.getLogger(__name__)


@dataclass
class PortAllocation:
    """ポート割り当て情報"""

    port: int
    service_name: str
    project_root: str
    process_id: int | None
    allocated_at: str
    is_active: bool = True


class PortManager:
    """プロジェクト間ポート管理システム"""

    # グローバルポート管理ファイル（全プロジェクト共有）
    GLOBAL_PORT_REGISTRY = Path.home() / ".mcp_global" / "port_registry.json"

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = str(Path(project_root).resolve())
        self.server_registry = ServerRegistry(self.project_root)
        self.GLOBAL_PORT_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_registry_exists()

    def _ensure_registry_exists(self) -> None:
        """レジストリファイルの存在を確認"""
        if not self.GLOBAL_PORT_REGISTRY.exists():
            self._save_registry({})

    def _load_registry(self) -> dict[int, PortAllocation]:
        """ポートレジストリを読み込み"""
        try:
            with open(self.GLOBAL_PORT_REGISTRY) as f:
                # ファイルロック
                fcntl.flock(f.fileno(), fcntl.LOCK_SH)
                try:
                    data = json.load(f)
                    return {int(port): PortAllocation(**alloc) for port, alloc in data.items()}
                finally:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_registry(self, registry: dict[int, PortAllocation]) -> None:
        """ポートレジストリを保存"""
        with open(self.GLOBAL_PORT_REGISTRY, "w") as f:
            # ファイルロック
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                data = {str(port): asdict(alloc) for port, alloc in registry.items()}
                json.dump(data, f, indent=2)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    def is_port_available(self, port: int) -> bool:
        """ポートが利用可能か確認"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("localhost", port))
                return True
        except OSError:
            return False

    def find_available_port(
        self, service_type: str = "custom", preferred_port: int | None = None
    ) -> int:
        """
        利用可能なポートを検索

        Args:
            service_type: サービスタイプ
            preferred_port: 優先ポート（指定された場合は最優先で試行）

        Returns:
            利用可能なポート番号
        """
        registry = self._load_registry()

        # 優先ポートが指定されている場合
        if preferred_port:
            if self.is_port_available(preferred_port) and preferred_port not in registry:
                return preferred_port

        # サービスタイプに応じたポート範囲を取得（ServerRegistryから）
        port_range = self.server_registry.get_port_range(service_type)
        start_port, end_port = port_range

        # 利用可能なポートを検索
        for port in range(start_port, end_port + 1):
            if port not in registry and self.is_port_available(port):
                return port

        raise RuntimeError(f"No available ports in range {port_range} for {service_type}")

    def allocate_port(
        self,
        service_name: str,
        service_type: str = "custom",
        preferred_port: int | None = None,
        process_id: int | None = None,
    ) -> int:
        """
        ポートを割り当て

        Args:
            service_name: サービス名
            service_type: サービスタイプ
            preferred_port: 優先ポート
            process_id: プロセスID

        Returns:
            割り当てられたポート番号
        """
        registry = self._load_registry()

        # 既に割り当て済みか確認
        for port, alloc in registry.items():
            if (
                alloc.service_name == service_name
                and alloc.project_root == self.project_root
                and alloc.is_active
            ):
                logger.info(f"Service {service_name} already has port {port}")
                return port

        # 新しいポートを検索
        port = self.find_available_port(service_type, preferred_port)

        # 割り当て情報を作成
        allocation = PortAllocation(
            port=port,
            service_name=service_name,
            project_root=self.project_root,
            process_id=process_id,
            allocated_at=datetime.now().isoformat(),
            is_active=True,
        )

        # レジストリに保存
        registry[port] = allocation
        self._save_registry(registry)

        logger.info(f"Allocated port {port} for {service_name} " f"in project {self.project_root}")

        return port

    def release_port(self, port: int) -> None:
        """ポートを解放"""
        registry = self._load_registry()

        if port in registry:
            alloc = registry[port]
            if alloc.project_root == self.project_root:
                alloc.is_active = False
                registry[port] = alloc
                self._save_registry(registry)
                logger.info(f"Released port {port}")
            else:
                logger.warning(f"Cannot release port {port} - owned by {alloc.project_root}")
        else:
            logger.warning(f"Port {port} not found in registry")

    def get_project_ports(self) -> list[PortAllocation]:
        """このプロジェクトで使用中のポート一覧"""
        registry = self._load_registry()
        return [
            alloc
            for alloc in registry.values()
            if alloc.project_root == self.project_root and alloc.is_active
        ]

    def cleanup_stale_allocations(self) -> None:
        """無効な割り当てをクリーンアップ"""
        registry = self._load_registry()
        cleaned = {}

        for port, alloc in registry.items():
            # プロセスが生きているか確認
            if alloc.process_id:
                try:
                    os.kill(alloc.process_id, 0)  # シグナル0で存在確認
                    cleaned[port] = alloc
                except OSError:
                    logger.info(
                        f"Cleaning up stale allocation: port {port}, "
                        f"dead process {alloc.process_id}"
                    )
            elif alloc.is_active:
                # プロセスIDがない場合はポートが実際に使用中か確認
                if not self.is_port_available(port):
                    cleaned[port] = alloc
                else:
                    logger.info(f"Cleaning up unused allocation: port {port}")

        self._save_registry(cleaned)

    def force_cleanup_dead_processes(self):
        """
        全死亡プロセスを強制クリーンアップ

        レジストリ内の全エントリを検証し、以下を削除:
        - プロセスIDが存在するが実際には死亡しているエントリ
        - ポートが実際には使用されていないエントリ
        - このプロジェクト以外の古いエントリ
        """
        registry = self._load_registry()
        cleaned = {}
        removed_count = 0

        for port, alloc in registry.items():
            should_keep = False

            # ケース1: プロセスIDがあり、実際に生きている
            if alloc.process_id:
                try:
                    os.kill(alloc.process_id, 0)
                    # プロセス存在 → ポートも使用中か確認
                    if not self.is_port_available(port):
                        should_keep = True
                    else:
                        logger.warning(
                            f"Process {alloc.process_id} exists but port {port} is free - removing"
                        )
                except OSError:
                    # プロセス死亡
                    logger.info(
                        f"Removing dead process allocation: port {port}, PID {alloc.process_id}"
                    )

            # ケース2: プロセスIDなしだがポートは使用中
            elif alloc.is_active and not self.is_port_available(port):
                should_keep = True

            if should_keep:
                cleaned[port] = alloc
            else:
                removed_count += 1

        self._save_registry(cleaned)
        logger.info(f"Force cleanup completed: removed {removed_count} stale allocations")
        return removed_count

    def detect_conflicts(self) -> list[dict]:
        """ポート競合を検出"""
        registry = self._load_registry()
        conflicts = []

        for port, alloc in registry.items():
            # 実際にポートが使用中か確認
            if not self.is_port_available(port):
                # レジストリと実際の使用状況が一致しない場合
                if not alloc.is_active:
                    conflicts.append(
                        {
                            "port": port,
                            "type": "unregistered_usage",
                            "message": f"Port {port} is in use but marked inactive",
                        }
                    )

        # 同一プロジェクト内での重複チェック
        project_services = {}
        for port, alloc in registry.items():
            if alloc.is_active:
                key = f"{alloc.project_root}:{alloc.service_name}"
                if key in project_services:
                    conflicts.append(
                        {
                            "port": port,
                            "type": "duplicate_service",
                            "message": f"Duplicate service {alloc.service_name} "
                            f"on ports {project_services[key]} and {port}",
                        }
                    )
                else:
                    project_services[key] = port

        return conflicts

    def verify_port_exclusive(self, port: int) -> bool:
        """
        ポートが完全に排他的に利用可能か厳密検証

        Args:
            port: ポート番号

        Returns:
            排他的に利用可能な場合True
        """
        # 1. ソケットバインドテスト
        if not self.is_port_available(port):
            logger.debug(f"Port {port} failed bind test")
            return False

        # 2. レジストリチェック
        registry = self._load_registry()
        if port in registry:
            alloc = registry[port]
            # 同一プロジェクト・同一サービスなら許可
            if alloc.project_root == self.project_root and alloc.is_active:
                # ただしプロセスが実際に生きているか確認
                if alloc.process_id:
                    try:
                        os.kill(alloc.process_id, 0)
                        logger.debug(f"Port {port} in use by same service (PID {alloc.process_id})")
                        return True
                    except OSError:
                        # プロセス死んでる → OK
                        logger.debug(f"Port {port} registry entry stale")
                        return True
            else:
                logger.debug(f"Port {port} in registry for different project/service")
                return False

        # 3. 実際のバインドテストを再実行（Race Condition対策）
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("localhost", port))
                s.listen(1)
                # 即座にクローズ
                return True
        except OSError as e:
            logger.debug(f"Port {port} failed final bind test: {e}")
            return False

    def allocate_port_safe(
        self,
        service_name: str,
        service_type: str = "custom",
        preferred_port: int | None = None,
        max_retries: int = 3,
        process_id: int | None = None,
    ) -> int:
        """
        安全なポート割り当て（多段階検証付き）

        Args:
            service_name: サービス名
            service_type: サービスタイプ
            preferred_port: 優先ポート
            max_retries: 最大リトライ回数
            process_id: プロセスID

        Returns:
            割り当てられたポート番号

        Raises:
            RuntimeError: 割り当て失敗
        """
        import time

        for attempt in range(max_retries):
            try:
                # ファイルロックでアトミック性を確保
                registry = self._load_registry()

                # 既存割り当てチェック
                for port, alloc in registry.items():
                    if (
                        alloc.service_name == service_name
                        and alloc.project_root == self.project_root
                        and alloc.is_active
                    ):
                        # 既存ポートが実際に利用可能か確認
                        if self.verify_port_exclusive(port):
                            logger.info(f"Reusing existing port {port} for {service_name}")
                            return port
                        else:
                            # 既存割り当てが無効 → 解放して新規割り当て
                            logger.warning(
                                f"Existing port {port} for {service_name} is invalid, reallocating"
                            )
                            self.release_port(port)
                            break

                # 新規ポート探索（3段階フォールバック）
                port = None

                # Stage 1: 優先ポートを試行
                if preferred_port and self.verify_port_exclusive(preferred_port):
                    port = preferred_port
                    logger.info(f"Using preferred port {port} for {service_name}")

                # Stage 2: サービスタイプの範囲で探索
                if not port:
                    port_range = self.server_registry.get_port_range(service_type)
                    start_port, end_port = port_range

                    for candidate in range(start_port, end_port + 1):
                        if self.verify_port_exclusive(candidate):
                            port = candidate
                            logger.info(f"Allocated port {port} from type range for {service_name}")
                            break

                # Stage 3: 任意のポート範囲で探索（フォールバック）
                if not port:
                    logger.warning(
                        f"Type range exhausted for {service_type}, trying fallback range"
                    )
                    fallback_range = self.server_registry.get_port_range("custom")
                    start_port, end_port = fallback_range

                    for candidate in range(start_port, end_port + 1):
                        if self.verify_port_exclusive(candidate):
                            port = candidate
                            logger.info(f"Allocated fallback port {port} for {service_name}")
                            break

                if not port:
                    raise RuntimeError(
                        f"No available ports for {service_name} (attempt {attempt + 1}/{max_retries})"
                    )

                # アトミックに割り当て
                allocation = PortAllocation(
                    port=port,
                    service_name=service_name,
                    project_root=self.project_root,
                    process_id=process_id,
                    allocated_at=datetime.now().isoformat(),
                    is_active=True,
                )

                registry[port] = allocation
                self._save_registry(registry)

                logger.info(
                    f"✅ Safely allocated port {port} for {service_name} "
                    f"in project {self.project_root} (attempt {attempt + 1})"
                )

                return port

            except Exception as e:
                logger.error(f"Port allocation attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    # 短い待機後リトライ
                    time.sleep(0.5 * (attempt + 1))
                else:
                    raise RuntimeError(
                        f"Failed to allocate port for {service_name} after {max_retries} attempts"
                    ) from e

        raise RuntimeError(f"Unexpected error in allocate_port_safe for {service_name}")
