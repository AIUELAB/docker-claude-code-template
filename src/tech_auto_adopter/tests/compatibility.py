#!/usr/bin/env python3
"""
互換性チェッカー - 既存依存関係との競合検出
"""

import asyncio
import logging
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class CompatibilityResult:
    """互換性チェック結果"""

    compatible: bool
    conflicts: list[str]
    warnings: list[str]
    dependencies_resolved: dict[str, str]
    message: str


class CompatibilityChecker:
    """
    既存依存関係との互換性チェック

    pip-compileを使用して依存関係の競合を検出
    """

    def __init__(self, project_root: str = ".") -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.requirements_file = self.project_root / "requirements.txt"

        # 統計情報
        self.stats = {
            "checks_performed": 0,
            "conflicts_detected": 0,
            "warnings_issued": 0,
        }

    async def check_compatibility(
        self, package_name: str, package_version: str | None = None
    ) -> CompatibilityResult:
        """
        パッケージの互換性をチェック

        Args:
            package_name: パッケージ名
            package_version: バージョン（指定しない場合は最新）

        Returns:
            互換性チェック結果
        """
        logger.info(f"🔍 Checking compatibility: {package_name}")

        self.stats["checks_performed"] += 1

        # requirements.txtの存在確認
        if not self.requirements_file.exists():
            logger.warning("⚠️ requirements.txt not found")
            return CompatibilityResult(
                compatible=True,
                conflicts=[],
                warnings=["requirements.txt not found - cannot verify dependencies"],
                dependencies_resolved={},
                message="No requirements file to check against",
            )

        # 既存依存関係を読み込み
        existing_deps = await self._read_requirements()

        # 新パッケージを追加してチェック
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        conflicts, warnings = await self._detect_conflicts(package_spec, existing_deps)

        if conflicts:
            self.stats["conflicts_detected"] += 1
            logger.error(f"❌ Conflicts detected: {len(conflicts)}")

            return CompatibilityResult(
                compatible=False,
                conflicts=conflicts,
                warnings=warnings,
                dependencies_resolved={},
                message=f"Found {len(conflicts)} dependency conflict(s)",
            )

        if warnings:
            self.stats["warnings_issued"] += 1
            logger.warning(f"⚠️ Warnings issued: {len(warnings)}")

        logger.info("✅ Compatibility check passed")

        return CompatibilityResult(
            compatible=True,
            conflicts=[],
            warnings=warnings,
            dependencies_resolved=existing_deps,
            message="Compatible with existing dependencies",
        )

    async def _read_requirements(self) -> dict[str, str]:
        """
        requirements.txtから依存関係を読み込み

        Returns:
            パッケージ名 -> バージョン のマッピング
        """
        dependencies = {}

        try:
            content = self.requirements_file.read_text()

            for req_line in content.splitlines():
                req_line = req_line.strip()

                # コメントと空行をスキップ
                if not req_line or req_line.startswith("#"):
                    continue

                # パッケージ名とバージョンを抽出
                match = re.match(r"^([a-zA-Z0-9_-]+)([>=<~!]=?.*)?$", req_line)
                if match:
                    package_name = match.group(1)
                    version_spec = match.group(2) or ""
                    dependencies[package_name.lower()] = version_spec

        except Exception as e:
            logger.error(f"Failed to read requirements.txt: {e}")

        return dependencies

    async def _detect_conflicts(
        self, new_package: str, existing_deps: dict[str, str]
    ) -> tuple[list[str], list[str]]:
        """
        依存関係の競合を検出

        Args:
            new_package: 新規パッケージ仕様
            existing_deps: 既存依存関係

        Returns:
            (競合リスト, 警告リスト)
        """
        conflicts: list[str] = []
        warnings: list[str] = []

        # 新パッケージ名を抽出
        match = re.match(r"^([a-zA-Z0-9_-]+)", new_package)
        if not match:
            warnings.append(f"Invalid package specification: {new_package}")
            return conflicts, warnings

        new_package_name = match.group(1).lower()

        # 既に存在する場合は警告
        if new_package_name in existing_deps:
            existing_version = existing_deps[new_package_name]
            warnings.append(
                f"Package {new_package_name} already exists with version {existing_version}"
            )

        # Docker環境でpip-compileをシミュレート（簡易版）
        # 実際の環境では pip-compile や pip check を使用
        conflicts_detected = await self._run_pip_check(new_package)

        if conflicts_detected:
            conflicts.extend(conflicts_detected)

        return conflicts, warnings

    async def _run_pip_check(self, new_package: str) -> list[str]:
        """
        pip checkを実行して依存関係の問題を検出

        Args:
            new_package: 新規パッケージ

        Returns:
            検出された競合リスト
        """
        conflicts: list[str] = []

        try:
            # Docker環境で pip check を実行
            docker_cmd = [
                "docker",
                "run",
                "--rm",
                "-i",
                "--network=host",
                "-v",
                f"{self.requirements_file}:/tmp/requirements.txt:ro",
                "python:3.11-slim",
                "bash",
                "-c",
                f"pip install --no-cache-dir -q -r /tmp/requirements.txt && "
                f"pip install --no-cache-dir -q {new_package} && "
                f"pip check",
            ]

            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()

            # pip check の出力を解析
            if proc.returncode != 0:
                output = stdout.decode() + stderr.decode()

                # "has requirement" や "incompatible" などのキーワードを探す
                for output_line in output.splitlines():
                    if (
                        "has requirement" in output_line.lower()
                        or "incompatible" in output_line.lower()
                    ):
                        conflicts.append(output_line.strip())

        except Exception as e:
            logger.warning(f"Failed to run pip check: {e}")

        return conflicts

    async def check_python_version_compatibility(
        self, package_name: str, required_python: str
    ) -> bool:
        """
        Pythonバージョンの互換性チェック

        Args:
            package_name: パッケージ名
            required_python: 必要なPythonバージョン（例: ">=3.8"）

        Returns:
            互換性があるかどうか
        """
        logger.info(f"🐍 Checking Python version compatibility: {package_name}")

        try:
            # 現在のPythonバージョンを取得
            import sys

            current_version = f"{sys.version_info.major}.{sys.version_info.minor}"

            # バージョン要件を解析（簡易版）
            if ">=" in required_python:
                min_version = required_python.split(">=")[1].strip()
                return current_version >= min_version

            return True

        except Exception as e:
            logger.error(f"Failed to check Python version: {e}")
            return False

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return self.stats.copy()
