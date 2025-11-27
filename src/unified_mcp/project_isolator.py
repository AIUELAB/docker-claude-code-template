#!/usr/bin/env python3
"""
プロジェクト間分離機構
Project Isolation System

複数プロジェクト間でのMCPサーバー競合を防止
"""

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class ProjectIdentity:
    """プロジェクト識別情報"""

    project_root: str
    project_hash: str
    project_name: str


class ProjectIsolator:
    """プロジェクト間分離システム"""

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = Path(project_root).resolve()
        self.identity = self._generate_identity()

    def _generate_identity(self) -> ProjectIdentity:
        """プロジェクト識別情報を生成"""
        # プロジェクトルートパスのハッシュを生成
        project_hash = hashlib.sha256(str(self.project_root).encode()).hexdigest()[:12]

        return ProjectIdentity(
            project_root=str(self.project_root),
            project_hash=project_hash,
            project_name=self.project_root.name,
        )

    def get_namespaced_service_name(self, service_name: str) -> str:
        """
        名前空間付きサービス名を生成

        Args:
            service_name: サービス名

        Returns:
            プロジェクト固有の名前空間付きサービス名
        """
        return f"{self.identity.project_hash}_{service_name}"

    def is_same_project(self, other_project_root: str) -> bool:
        """
        同じプロジェクトか判定

        Args:
            other_project_root: 比較対象のプロジェクトルート

        Returns:
            同じプロジェクトかどうか
        """
        other_root = Path(other_project_root).resolve()
        return self.project_root == other_root

    def generate_isolation_env(self) -> dict[str, str]:
        """
        プロジェクト分離用の環境変数を生成

        Returns:
            環境変数辞書
        """
        return {
            "MCP_PROJECT_ROOT": str(self.project_root),
            "MCP_PROJECT_HASH": self.identity.project_hash,
            "MCP_PROJECT_NAME": self.identity.project_name,
        }

    def get_isolated_pid_file_name(self, service_name: str) -> str:
        """
        分離されたPIDファイル名を生成

        Args:
            service_name: サービス名

        Returns:
            プロジェクト固有のPIDファイル名
        """
        return f"{self.identity.project_hash}_{service_name}.pid"

    def get_isolated_log_file_name(self, service_name: str) -> str:
        """
        分離されたログファイル名を生成

        Args:
            service_name: サービス名

        Returns:
            プロジェクト固有のログファイル名
        """
        return f"{self.identity.project_hash}_{service_name}.log"

    @staticmethod
    def detect_active_projects(base_dir: str | None = None) -> list[str]:
        """
        アクティブなプロジェクトを検出

        Args:
            base_dir: 検索ベースディレクトリ（Noneの場合は$HOME/Documents）

        Returns:
            アクティブなプロジェクトのルートディレクトリリスト
        """
        if base_dir is None:
            base_dir = Path.home() / "Documents"
        else:
            base_dir = Path(base_dir)

        active_projects = []

        # .claude_initializedまたは.mcp_pidsディレクトリを持つプロジェクトを検索
        for project_dir in base_dir.rglob("*"):
            if project_dir.is_dir():
                # MCP関連の初期化ファイルがあるか確認
                if (
                    (project_dir / ".claude_initialized").exists()
                    or (project_dir / ".mcp_pids").exists()
                    or (project_dir / "mcp_unified_config.yaml").exists()
                ):
                    active_projects.append(str(project_dir))

        return active_projects
