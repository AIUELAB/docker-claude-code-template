"""
リソース監視システム

システム全体およびプロジェクト関連プロセスのリソース使用状況を監視します。
"""

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import psutil


@dataclass
class ProcessInfo:
    """プロセス情報"""

    pid: int
    name: str
    cpu_percent: float
    memory_percent: float
    memory_mb: float
    status: str
    cmdline: str


@dataclass
class SystemStatus:
    """システム状態"""

    cpu_percent: float
    memory_percent: float
    memory_available_mb: float
    memory_total_mb: float
    disk_percent: float
    process_count: int
    timestamp: float


class ResourceMonitor:
    """リソース監視システム"""

    def __init__(self, project_root: Optional[Path] = None):
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = project_root or Path.cwd()
        self.mcp_pids_dir = self.project_root / ".mcp_pids"

    def get_system_status(self) -> SystemStatus:
        """
        システム全体のリソース状況を取得

        Returns:
            システム状態
        """
        # CPU使用率（1秒間隔で測定）
        cpu_percent = psutil.cpu_percent(interval=1)

        # メモリ使用状況
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_available_mb = memory.available / (1024 * 1024)
        memory_total_mb = memory.total / (1024 * 1024)

        # ディスク使用状況
        disk = psutil.disk_usage(str(self.project_root))
        disk_percent = disk.percent

        # プロセス数
        process_count = len(psutil.pids())

        return SystemStatus(
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            memory_available_mb=memory_available_mb,
            memory_total_mb=memory_total_mb,
            disk_percent=disk_percent,
            process_count=process_count,
            timestamp=time.time(),
        )

    def get_project_processes(self) -> List[ProcessInfo]:
        """
        プロジェクト関連プロセスを検出

        Returns:
            プロセス情報のリスト
        """
        processes = []

        # .mcp_pids/ 内のPIDファイルから取得
        mcp_pids = self._get_mcp_pids()

        # すべてのプロセスを検査
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
            try:
                pid = proc.info['pid']
                name = proc.info['name'] or ""
                cmdline = " ".join(proc.info['cmdline'] or [])
                status = proc.info['status']

                # プロジェクト関連プロセスを判定
                is_project_related = False

                # 1. MCPサーバープロセス
                if pid in mcp_pids:
                    is_project_related = True

                # 2. Cursor関連
                if "cursor" in name.lower() or "cursor" in cmdline.lower():
                    is_project_related = True

                # 3. Python/Node（プロジェクトパス含む）
                if (name.lower() in ["python", "python3", "node", "npm"] and
                    str(self.project_root) in cmdline):
                    is_project_related = True

                # 4. Serenaサーバー
                if "serena" in cmdline.lower():
                    is_project_related = True

                # 5. Codexサーバー
                if "codex" in cmdline.lower():
                    is_project_related = True

                if is_project_related:
                    # リソース使用状況を取得
                    cpu_percent = proc.cpu_percent(interval=0.1)
                    memory_info = proc.memory_info()
                    memory_percent = proc.memory_percent()
                    memory_mb = memory_info.rss / (1024 * 1024)

                    processes.append(ProcessInfo(
                        pid=pid,
                        name=name,
                        cpu_percent=cpu_percent,
                        memory_percent=memory_percent,
                        memory_mb=memory_mb,
                        status=status,
                        cmdline=cmdline[:100] + "..." if len(cmdline) > 100 else cmdline,
                    ))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        return sorted(processes, key=lambda p: p.memory_percent, reverse=True)

    def _get_mcp_pids(self) -> set[int]:
        """
        .mcp_pids/ ディレクトリからPIDを取得

        Returns:
            PIDのセット
        """
        pids = set()

        if not self.mcp_pids_dir.exists():
            return pids

        for pid_file in self.mcp_pids_dir.glob("*.pid"):
            try:
                pid = int(pid_file.read_text().strip())
                # プロセスが存在するか確認
                if psutil.pid_exists(pid):
                    pids.add(pid)
            except (ValueError, FileNotFoundError):
                continue

        return pids

    def get_top_processes(self, limit: int = 10) -> List[ProcessInfo]:
        """
        リソース使用量上位のプロセスを取得

        Args:
            limit: 取得する件数

        Returns:
            プロセス情報のリスト
        """
        all_processes = []

        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
            try:
                pid = proc.info['pid']
                name = proc.info['name'] or ""
                cmdline = " ".join(proc.info['cmdline'] or [])
                status = proc.info['status']

                cpu_percent = proc.cpu_percent(interval=0.1)
                memory_info = proc.memory_info()
                memory_percent = proc.memory_percent()
                memory_mb = memory_info.rss / (1024 * 1024)

                all_processes.append(ProcessInfo(
                    pid=pid,
                    name=name,
                    cpu_percent=cpu_percent,
                    memory_percent=memory_percent,
                    memory_mb=memory_mb,
                    status=status,
                    cmdline=cmdline[:100] + "..." if len(cmdline) > 100 else cmdline,
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        # メモリ使用率でソート
        return sorted(all_processes, key=lambda p: p.memory_percent, reverse=True)[:limit]

    def monitor_continuous(self, interval: float = 2.0, callback=None):
        """
        継続的なリソース監視

        Args:
            interval: 監視間隔（秒）
            callback: コールバック関数（system_status, project_processes を受け取る）
        """
        try:
            while True:
                system_status = self.get_system_status()
                project_processes = self.get_project_processes()

                if callback:
                    callback(system_status, project_processes)

                time.sleep(interval)
        except KeyboardInterrupt:
            pass
