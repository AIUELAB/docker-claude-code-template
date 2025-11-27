#!/usr/bin/env python3
"""
ポート競合検出システム
Port Conflict Detector

システム全体のポート使用状況を監視し、競合を検出する
"""

import logging
import re
import subprocess
from dataclasses import dataclass

import psutil

logger = logging.getLogger(__name__)


@dataclass
class ProcessInfo:
    """プロセス情報"""

    pid: int
    name: str
    cmdline: str
    port: int
    protocol: str  # TCP or UDP
    state: str  # LISTEN, ESTABLISHED, etc.
    is_mcp_related: bool = False


@dataclass
class PortConflict:
    """ポート競合情報"""

    port: int
    conflict_type: str  # "unregistered", "duplicate", "zombie"
    process_info: ProcessInfo
    registry_info: dict | None = None
    severity: str = "WARNING"  # "INFO", "WARNING", "ERROR", "CRITICAL"
    resolution_suggestion: str = ""


class PortConflictDetector:
    """ポート競合検出システム"""

    # MCP関連のパターン
    MCP_PATTERNS = [
        r"mcp-server",
        r"serena-mcp",
        r"serena_mcp",
        r"codex.*mcp",
        r"consultation_",
        r"pdca_guardian",
        r"firecrawl",
        r"brave-search",
        r"playwright",
        r"@modelcontextprotocol",
        r"unified_mcp",
    ]

    def __init__(self, port_manager=None) -> None:
        """
        初期化

        Args:
            port_manager: PortManagerインスタンス（レジストリアクセス用）
        """
        self.port_manager = port_manager

    def scan_system_ports(
        self, port_range: tuple[int, int] | None = None
    ) -> dict[int, ProcessInfo]:
        """
        システム全体のポート使用状況をスキャン

        Args:
            port_range: スキャン対象のポート範囲 (start, end)
                       Noneの場合は全ポート

        Returns:
            {port: ProcessInfo} の辞書
        """
        port_usage = {}

        try:
            # lsofコマンドでポート使用状況を取得
            cmd = ["lsof", "-i", "-P", "-n"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)

            if result.returncode != 0:
                logger.warning("lsof command failed, falling back to psutil")
                return self._scan_with_psutil(port_range)

            # lsof出力をパース
            for line in result.stdout.split("\n")[1:]:  # ヘッダーをスキップ
                if not line.strip():
                    continue

                try:
                    parts = line.split()
                    if len(parts) < 10:
                        continue

                    # コマンド名、PID、プロトコル情報を抽出
                    command = parts[0]
                    pid = int(parts[1])
                    protocol_field = parts[7]  # TCP, UDP等
                    port_field = parts[8]  # *:PORT (LISTEN)

                    # ポート番号を抽出
                    port_match = re.search(r":(\d+)", port_field)
                    if not port_match:
                        continue

                    port = int(port_match.group(1))

                    # ポート範囲フィルタリング
                    if port_range:
                        start, end = port_range
                        if not (start <= port <= end):
                            continue

                    # プロセス情報を取得
                    try:
                        proc = psutil.Process(pid)
                        cmdline = " ".join(proc.cmdline())
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        cmdline = command

                    # 状態を抽出（LISTEN, ESTABLISHED等）
                    state = "UNKNOWN"
                    if len(parts) > 9 and parts[9].startswith("("):
                        state = parts[9].strip("()")

                    # ProcessInfo作成
                    process_info = ProcessInfo(
                        pid=pid,
                        name=command,
                        cmdline=cmdline,
                        port=port,
                        protocol=protocol_field.split("->")[0]
                        if "->" in protocol_field
                        else protocol_field,
                        state=state,
                        is_mcp_related=self._is_mcp_related(cmdline),
                    )

                    # LISTEN状態のポートのみ記録
                    if state == "LISTEN":
                        port_usage[port] = process_info

                except (ValueError, IndexError) as e:
                    logger.debug(f"Failed to parse lsof line: {line}, error: {e}")
                    continue

        except subprocess.TimeoutExpired:
            logger.error("lsof command timed out")
            return self._scan_with_psutil(port_range)
        except FileNotFoundError:
            logger.warning("lsof not found, using psutil")
            return self._scan_with_psutil(port_range)

        logger.info(f"Scanned {len(port_usage)} ports in use")
        return port_usage

    def _scan_with_psutil(
        self, port_range: tuple[int, int] | None = None
    ) -> dict[int, ProcessInfo]:
        """
        psutilでポート使用状況をスキャン（lsofのフォールバック）

        Args:
            port_range: スキャン対象のポート範囲

        Returns:
            {port: ProcessInfo} の辞書
        """
        port_usage = {}

        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                connections = proc.net_connections(kind="inet")
                cmdline = " ".join(proc.info["cmdline"] or [proc.info["name"]])

                for conn in connections:
                    # LISTEN状態のみ
                    if conn.status != psutil.CONN_LISTEN:
                        continue

                    if not conn.laddr:
                        continue

                    port = conn.laddr.port

                    # ポート範囲フィルタリング
                    if port_range:
                        start, end = port_range
                        if not (start <= port <= end):
                            continue

                    process_info = ProcessInfo(
                        pid=proc.info["pid"],
                        name=proc.info["name"],
                        cmdline=cmdline,
                        port=port,
                        protocol="TCP" if conn.type == 1 else "UDP",
                        state="LISTEN",
                        is_mcp_related=self._is_mcp_related(cmdline),
                    )

                    port_usage[port] = process_info

            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        logger.info(f"psutil scanned {len(port_usage)} ports in use")
        return port_usage

    def _is_mcp_related(self, cmdline: str) -> bool:
        """
        コマンドラインからMCP関連プロセスか判定

        Args:
            cmdline: コマンドライン文字列

        Returns:
            MCP関連の場合True
        """
        cmdline_lower = cmdline.lower()

        for pattern in self.MCP_PATTERNS:
            if re.search(pattern, cmdline_lower):
                return True

        return False

    def detect_unregistered_processes(self, registry: dict) -> list[PortConflict]:
        """
        レジストリに登録されていないプロセスを検出

        Args:
            registry: ポートレジストリ {port: PortAllocation}

        Returns:
            検出された競合のリスト
        """
        conflicts = []

        # システム全体をスキャン
        port_usage = self.scan_system_ports()

        for port, process_info in port_usage.items():
            # レジストリに登録されているか確認
            if port not in registry:
                # 未登録のプロセス
                severity = "WARNING" if process_info.is_mcp_related else "INFO"
                suggestion = (
                    f"Port {port} is used by external process (PID {process_info.pid}). "
                    f"Consider stopping it or using a different port."
                )

                conflict = PortConflict(
                    port=port,
                    conflict_type="unregistered",
                    process_info=process_info,
                    severity=severity,
                    resolution_suggestion=suggestion,
                )
                conflicts.append(conflict)

            else:
                # レジストリにはあるが、PIDが異なる or is_active=False
                alloc = registry[port]

                if not alloc.is_active:
                    # 非アクティブなのに使用中
                    conflict = PortConflict(
                        port=port,
                        conflict_type="inactive_but_in_use",
                        process_info=process_info,
                        registry_info=alloc.__dict__ if hasattr(alloc, "__dict__") else alloc,
                        severity="WARNING",
                        resolution_suggestion=f"Registry shows port {port} as inactive, "
                        f"but it's in use by PID {process_info.pid}. Update registry.",
                    )
                    conflicts.append(conflict)

                elif alloc.process_id and alloc.process_id != process_info.pid:
                    # PIDが不一致
                    conflict = PortConflict(
                        port=port,
                        conflict_type="pid_mismatch",
                        process_info=process_info,
                        registry_info=alloc.__dict__ if hasattr(alloc, "__dict__") else alloc,
                        severity="WARNING",
                        resolution_suggestion=f"Registry PID ({alloc.process_id}) differs from "
                        f"actual PID ({process_info.pid}). Update registry.",
                    )
                    conflicts.append(conflict)

        logger.info(f"Detected {len(conflicts)} unregistered/mismatched processes")
        return conflicts

    def detect_zombie_allocations(self, registry: dict) -> list[PortConflict]:
        """
        Zombie状態の割り当てを検出（レジストリにあるが実際には未使用）

        Args:
            registry: ポートレジストリ

        Returns:
            検出されたZombie割り当てのリスト
        """
        conflicts = []

        # 実際に使用中のポートを取得
        port_usage = self.scan_system_ports()

        for port, alloc in registry.items():
            # アクティブと記録されているが実際には未使用
            if alloc.is_active and port not in port_usage:
                # プロセスIDがある場合、プロセスが生きているか確認
                if alloc.process_id:
                    try:
                        proc = psutil.Process(alloc.process_id)
                        if proc.is_running():
                            # プロセスは生きているがポートをLISTENしていない
                            # → サービス起動失敗の可能性
                            severity = "ERROR"
                            suggestion = (
                                f"Process {alloc.process_id} is running but not listening on port {port}. "
                                f"Service may have failed to start."
                            )
                        else:
                            # プロセスが死んでいる
                            severity = "WARNING"
                            suggestion = f"Process {alloc.process_id} is dead. Clean up registry."
                    except psutil.NoSuchProcess:
                        severity = "WARNING"
                        suggestion = f"Process {alloc.process_id} not found. Clean up registry."
                else:
                    severity = "INFO"
                    suggestion = f"Port {port} marked active but not in use. Clean up registry."

                conflict = PortConflict(
                    port=port,
                    conflict_type="zombie",
                    process_info=ProcessInfo(
                        pid=alloc.process_id or 0,
                        name=alloc.service_name,
                        cmdline="<unknown>",
                        port=port,
                        protocol="TCP",
                        state="DEAD",
                    ),
                    registry_info=alloc.__dict__ if hasattr(alloc, "__dict__") else alloc,
                    severity=severity,
                    resolution_suggestion=suggestion,
                )
                conflicts.append(conflict)

        logger.info(f"Detected {len(conflicts)} zombie allocations")
        return conflicts

    def detect_all_conflicts(self) -> list[PortConflict]:
        """
        すべての種類の競合を検出

        Returns:
            すべての競合のリスト
        """
        if not self.port_manager:
            logger.error("PortManager not set, cannot detect conflicts")
            return []

        # レジストリを読み込み
        registry = self.port_manager._load_registry()

        conflicts = []

        # 未登録プロセスを検出
        conflicts.extend(self.detect_unregistered_processes(registry))

        # Zombie割り当てを検出
        conflicts.extend(self.detect_zombie_allocations(registry))

        # 重複サービスのチェック（同一プロジェクト内）
        conflicts.extend(self._detect_duplicate_services(registry))

        return conflicts

    def _detect_duplicate_services(self, registry: dict) -> list[PortConflict]:
        """
        同一プロジェクト内での重複サービスを検出

        Args:
            registry: ポートレジストリ

        Returns:
            検出された重複のリスト
        """
        conflicts = []
        service_ports = {}  # {project:service -> [port1, port2, ...]}

        for port, alloc in registry.items():
            if not alloc.is_active:
                continue

            key = f"{alloc.project_root}:{alloc.service_name}"
            if key not in service_ports:
                service_ports[key] = []
            service_ports[key].append(port)

        # 重複チェック
        for key, ports in service_ports.items():
            if len(ports) > 1:
                _project, service = key.split(":", 1)
                for port in ports:
                    alloc = registry[port]
                    conflict = PortConflict(
                        port=port,
                        conflict_type="duplicate_service",
                        process_info=ProcessInfo(
                            pid=alloc.process_id or 0,
                            name=service,
                            cmdline="<duplicate>",
                            port=port,
                            protocol="TCP",
                            state="DUPLICATE",
                        ),
                        registry_info=alloc.__dict__ if hasattr(alloc, "__dict__") else alloc,
                        severity="ERROR",
                        resolution_suggestion=f"Service {service} has multiple ports: {ports}. "
                        f"Stop duplicates and keep only one.",
                    )
                    conflicts.append(conflict)

        logger.info(f"Detected {len(conflicts)} duplicate services")
        return conflicts

    def generate_report(self, conflicts: list[PortConflict]) -> str:
        """
        競合レポートを生成

        Args:
            conflicts: 競合リスト

        Returns:
            人間が読めるレポート
        """
        if not conflicts:
            return "✅ No port conflicts detected. All ports are properly managed."

        report_lines = [
            "=" * 70,
            "🚨 Port Conflict Detection Report",
            "=" * 70,
            f"\nTotal Conflicts: {len(conflicts)}\n",
        ]

        # 重要度別に集計
        by_severity = {}
        for conflict in conflicts:
            severity = conflict.severity
            if severity not in by_severity:
                by_severity[severity] = []
            by_severity[severity].append(conflict)

        # 重要度順に表示
        for severity in ["CRITICAL", "ERROR", "WARNING", "INFO"]:
            if severity not in by_severity:
                continue

            severity_conflicts = by_severity[severity]
            report_lines.append(f"\n{severity} ({len(severity_conflicts)} issues):")
            report_lines.append("-" * 70)

            for conflict in severity_conflicts:
                report_lines.append(f"\n  Port {conflict.port} [{conflict.conflict_type}]:")
                report_lines.append(
                    f"    Process: {conflict.process_info.name} (PID: {conflict.process_info.pid})"
                )
                report_lines.append(f"    Command: {conflict.process_info.cmdline[:80]}...")
                report_lines.append(f"    State: {conflict.process_info.state}")

                if conflict.registry_info:
                    report_lines.append(
                        f"    Registry: {conflict.registry_info.get('service_name', 'N/A')} "
                        f"(Active: {conflict.registry_info.get('is_active', 'N/A')})"
                    )

                report_lines.append(f"    💡 {conflict.resolution_suggestion}")

        report_lines.append("\n" + "=" * 70)
        return "\n".join(report_lines)

    def find_alternative_port(
        self,
        service_type: str,
        preferred_port: int | None = None,
        exclude_ports: set[int] | None = None,
    ) -> int | None:
        """
        競合を回避した代替ポートを自動探索

        Args:
            service_type: サービスタイプ
            preferred_port: 優先ポート
            exclude_ports: 除外ポート集合

        Returns:
            利用可能なポート番号（見つからない場合None）
        """
        if exclude_ports is None:
            exclude_ports = set()

        if not self.port_manager:
            logger.error("PortManager not set, cannot find alternative port")
            return None

        # システムスキャンで現在使用中のポートを取得
        port_range = self.port_manager.server_registry.get_port_range(service_type)
        port_usage = self.scan_system_ports(port_range=port_range)
        busy_ports = set(port_usage.keys())

        # 除外ポートと統合
        busy_ports.update(exclude_ports)

        # 優先ポートを試行
        if preferred_port and preferred_port not in busy_ports:
            if self.port_manager.is_port_available(preferred_port):
                logger.info(f"Using preferred port {preferred_port}")
                return preferred_port

        # サービスタイプの範囲で探索
        start_port, end_port = port_range
        for candidate in range(start_port, end_port + 1):
            if candidate in busy_ports:
                continue

            if self.port_manager.is_port_available(candidate):
                logger.info(f"Found alternative port {candidate} for type {service_type}")
                return candidate

        # フォールバック範囲で探索
        logger.warning(f"Type range exhausted for {service_type}, trying fallback")
        fallback_range = self.port_manager.server_registry.get_port_range("custom")
        fallback_usage = self.scan_system_ports(port_range=fallback_range)
        fallback_busy = set(fallback_usage.keys())

        start_port, end_port = fallback_range
        for candidate in range(start_port, end_port + 1):
            if candidate in fallback_busy or candidate in busy_ports:
                continue

            if self.port_manager.is_port_available(candidate):
                logger.info(f"Found fallback port {candidate}")
                return candidate

        return None

    def auto_resolve_conflict(
        self,
        port: int,
        service_name: str,
        service_type: str,
    ) -> tuple[int, str]:
        """
        ポート競合を自動解決

        Args:
            port: 要求されたポート
            service_name: サービス名
            service_type: サービスタイプ

        Returns:
            (解決済みポート, 解決メッセージ)

        Raises:
            RuntimeError: 解決失敗
        """
        # 現在のポート使用状況を取得
        port_usage = self.scan_system_ports(port_range=(port, port))

        if port not in port_usage:
            # 競合なし
            return port, f"Port {port} is available, no conflict"

        # 競合を検出
        conflict_info = port_usage[port]
        logger.warning(
            f"Port {port} conflict detected: used by {conflict_info.name} "
            f"(PID {conflict_info.pid})"
        )

        # 代替ポートを探索
        alternative = self.find_alternative_port(
            service_type=service_type,
            exclude_ports={port},
        )

        if alternative:
            resolution_msg = (
                f"✅ Auto-resolved port conflict: {port} → {alternative} "
                f"(original used by {conflict_info.name}, PID {conflict_info.pid})"
            )
            logger.info(resolution_msg)
            return alternative, resolution_msg
        else:
            raise RuntimeError(
                f"Failed to auto-resolve port conflict for {service_name}: "
                f"no available ports in range for type {service_type}"
            )

    def cleanup_stale_processes(self, registry: dict, dry_run: bool = True) -> list[int]:
        """
        停止したプロセスのレジストリエントリをクリーンアップ

        Args:
            registry: ポートレジストリ
            dry_run: Trueの場合は実際にクリーンアップしない

        Returns:
            クリーンアップ対象のポートリスト
        """
        cleanup_ports = []

        for port, alloc in registry.items():
            if not alloc.is_active:
                continue

            # プロセスが実際に生きているか確認
            if alloc.process_id:
                try:
                    proc = psutil.Process(alloc.process_id)
                    if not proc.is_running():
                        cleanup_ports.append(port)
                except psutil.NoSuchProcess:
                    cleanup_ports.append(port)

        if cleanup_ports and not dry_run and self.port_manager:
            logger.info(f"Cleaning up {len(cleanup_ports)} stale allocations")
            for port in cleanup_ports:
                self.port_manager.release_port(port)

        return cleanup_ports
