#!/usr/bin/env python3
"""
プロセス所属検証システム (Process Project Validator)

プロセスが現在のプロジェクトに所属するかを検証し、
別プロジェクトのプロセスによるポート競合を自動検出・防止します。

RCA Reference: RC-1 (cross_project_port_conflict)
"""

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class ProcessOwnershipInfo:
    """プロセス所属情報"""

    pid: int
    belongs_to_project: bool
    project_root: str | None = None
    cmdline: list[str] | None = None
    cwd: str | None = None


class ProcessProjectValidator:
    """プロセスのプロジェクト所属を検証するバリデータ"""

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: 現在のプロジェクトルート
        """
        self.project_root = Path(project_root).resolve()
        logger.info(f"ProcessProjectValidator initialized for: {self.project_root}")

    def validate_process_ownership(self, pid: int) -> ProcessOwnershipInfo:
        """
        プロセスが現プロジェクトに所属するか検証

        Args:
            pid: プロセスID

        Returns:
            プロセス所属情報
        """
        try:
            # psutilを使用してプロセス情報を取得
            import psutil

            proc = psutil.Process(pid)
            cmdline = proc.cmdline()
            cwd = proc.cwd()

            # プロジェクトルートが含まれているかチェック
            belongs_to_project = self._check_project_membership(cmdline, cwd)

            # プロジェクトルートを抽出
            detected_project = self._extract_project_root(cmdline, cwd)

            return ProcessOwnershipInfo(
                pid=pid,
                belongs_to_project=belongs_to_project,
                project_root=detected_project,
                cmdline=cmdline,
                cwd=cwd,
            )

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logger.warning(f"Cannot access process {pid}: {e}")
            return ProcessOwnershipInfo(
                pid=pid,
                belongs_to_project=False,
                project_root=None,
            )

    def _check_project_membership(self, cmdline: list[str], cwd: str) -> bool:
        """
        プロジェクトメンバーシップをチェック

        Args:
            cmdline: コマンドライン引数
            cwd: カレントワーキングディレクトリ

        Returns:
            プロジェクトに所属する場合True
        """
        project_root_str = str(self.project_root)

        # 方法1: コマンドライン引数にプロジェクトルートが含まれる
        for arg in cmdline:
            if project_root_str in arg:
                return True

        # 方法2: カレントディレクトリがプロジェクトルート配下
        if cwd and cwd.startswith(project_root_str):
            return True

        return False

    def _extract_project_root(self, cmdline: list[str], cwd: str) -> str | None:
        """
        コマンドライン引数からプロジェクトルートを抽出

        Args:
            cmdline: コマンドライン引数
            cwd: カレントワーキングディレクトリ

        Returns:
            検出されたプロジェクトルート（存在しない場合はNone）
        """
        # パターン: /path/to/project/xxx.py
        # AIUELABプロジェクトの典型的なパス構造を探す
        aiuelab_pattern = re.compile(r"(/.*?/AIUELAB/[^/]+)")

        for arg in cmdline:
            match = aiuelab_pattern.search(arg)
            if match:
                return match.group(1)

        # フォールバック: カレントディレクトリから推測
        if cwd:
            match = aiuelab_pattern.search(cwd)
            if match:
                return match.group(1)

        return None

    def validate_port_ownership(
        self, port: int, service_name: str
    ) -> tuple[bool, str | None, ProcessOwnershipInfo | None]:
        """
        ポートを使用しているプロセスのプロジェクト所属を検証

        Args:
            port: ポート番号
            service_name: サービス名

        Returns:
            (所属判定, 警告メッセージ, プロセス情報)
        """
        # ポート使用プロセスを検出
        using_pid = self._find_process_using_port(port)

        if using_pid is None:
            # ポートは空いている
            return (True, None, None)

        # プロセスの所属を検証
        ownership = self.validate_process_ownership(using_pid)

        if ownership.belongs_to_project:
            # 現プロジェクトのプロセス
            return (True, None, ownership)
        else:
            # 別プロジェクトのプロセス!
            warning_msg = (
                f"⚠️ Port {port} is used by a process from DIFFERENT project!\n"
                f"   Current Project: {self.project_root}\n"
                f"   Conflicting Project: {ownership.project_root or 'Unknown'}\n"
                f"   PID: {using_pid}\n"
                f"   Service: {service_name}\n"
                f"   Recommendation: Stop the conflicting process or use a different port."
            )
            return (False, warning_msg, ownership)

    def _find_process_using_port(self, port: int) -> int | None:
        """
        ポートを使用しているプロセスのPIDを検索

        Args:
            port: ポート番号

        Returns:
            プロセスID（見つからない場合はNone）
        """
        try:
            import psutil

            for conn in psutil.net_connections(kind="inet"):
                if conn.laddr.port == port and conn.status == "LISTEN":
                    return conn.pid
        except Exception as e:
            logger.error(f"Failed to find process using port {port}: {e}")

        return None

    def suggest_alternative_port(
        self, preferred_port: int, service_type: str = "api_server"
    ) -> int:
        """
        競合が発生した場合の代替ポートを提案

        Args:
            preferred_port: 希望ポート
            service_type: サービスタイプ

        Returns:
            利用可能な代替ポート
        """
        # サービスタイプ別のポート範囲
        port_ranges = {
            "api_server": range(8000, 8100),
            "dashboard": range(8100, 8200),
            "consultation": range(8200, 8300),
            "serena": range(8300, 8400),
            "codex": range(8400, 8500),
            "custom": range(9000, 10000),
        }

        port_range = port_ranges.get(service_type, range(9000, 10000))

        # 希望ポートから順に探す
        for port in range(preferred_port, port_range.stop):
            if port not in port_range:
                continue

            using_pid = self._find_process_using_port(port)
            if using_pid is None:
                # 空いているポート発見
                return port

        # 範囲内で見つからない場合、範囲の先頭から探す
        for port in port_range:
            using_pid = self._find_process_using_port(port)
            if using_pid is None:
                return port

        # どうしても見つからない場合（稀）
        raise RuntimeError(f"No available port found for {service_type}")


def create_validator(project_root: str | None = None) -> ProcessProjectValidator:
    """
    ProcessProjectValidatorのファクトリ関数

    Args:
        project_root: プロジェクトルート（未指定の場合は現在のディレクトリ）

    Returns:
        ProcessProjectValidator
    """
    if project_root is None:
        project_root = os.getcwd()

    return ProcessProjectValidator(project_root)
