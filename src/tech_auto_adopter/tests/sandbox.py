#!/usr/bin/env python3
"""
サンドボックステスト - Docker環境での安全なパッケージ検証
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class TestResult:
    """テスト結果"""

    success: bool
    message: str
    duration: float
    error_details: str | None = None
    stdout: str | None = None
    stderr: str | None = None


class SandboxTester:
    """
    Docker環境でのサンドボックステスト

    パッケージの安全性を確認するため、隔離環境でテストを実行
    """

    def __init__(self, project_root: str = ".") -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.docker_image = "python:3.11-slim"

        # 統計情報
        self.stats = {
            "tests_run": 0,
            "tests_passed": 0,
            "tests_failed": 0,
        }

    async def test_package_installation(
        self, package_name: str, package_version: str | None = None
    ) -> TestResult:
        """
        パッケージインストールテスト

        Args:
            package_name: パッケージ名
            package_version: バージョン（指定しない場合は最新）

        Returns:
            テスト結果
        """
        logger.info(f"🧪 Testing package installation: {package_name}")

        start_time = time.time()
        self.stats["tests_run"] += 1

        # パッケージ指定
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        # Dockerコマンド構築
        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=host",
            self.docker_image,
            "bash",
            "-c",
            f"pip install --no-cache-dir {package_spec} && python -c 'import {package_name}'",
        ]

        try:
            # Docker環境でインストール＆インポートテスト
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()
            duration = time.time() - start_time

            if proc.returncode == 0:
                self.stats["tests_passed"] += 1
                logger.info(f"✅ Package test passed: {package_name} ({duration:.2f}s)")

                return TestResult(
                    success=True,
                    message=f"Successfully installed and imported {package_name}",
                    duration=duration,
                    stdout=stdout.decode(),
                    stderr=stderr.decode(),
                )
            else:
                self.stats["tests_failed"] += 1
                logger.error(f"❌ Package test failed: {package_name}")

                return TestResult(
                    success=False,
                    message=f"Failed to install or import {package_name}",
                    duration=duration,
                    error_details=stderr.decode(),
                    stdout=stdout.decode(),
                    stderr=stderr.decode(),
                )

        except Exception as e:
            duration = time.time() - start_time
            self.stats["tests_failed"] += 1
            logger.error(f"❌ Test execution error: {e}")

            return TestResult(
                success=False,
                message=f"Test execution failed: {e}",
                duration=duration,
                error_details=str(e),
            )

    async def test_with_dependencies(
        self, package_name: str, requirements_file: str = "requirements.txt"
    ) -> TestResult:
        """
        既存依存関係と一緒にテスト

        Args:
            package_name: パッケージ名
            requirements_file: requirements.txtのパス

        Returns:
            テスト結果
        """
        logger.info(f"🧪 Testing with existing dependencies: {package_name}")

        start_time = time.time()
        self.stats["tests_run"] += 1

        requirements_path = self.project_root / requirements_file

        if not requirements_path.exists():
            return TestResult(
                success=False,
                message=f"Requirements file not found: {requirements_file}",
                duration=0.0,
                error_details="File does not exist",
            )

        # Dockerコマンド構築（既存requirements + 新パッケージ）
        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=host",
            "-v",
            f"{requirements_path}:/tmp/requirements.txt:ro",
            self.docker_image,
            "bash",
            "-c",
            f"pip install --no-cache-dir -r /tmp/requirements.txt && "
            f"pip install --no-cache-dir {package_name} && "
            f"python -c 'import {package_name}'",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()
            duration = time.time() - start_time

            if proc.returncode == 0:
                self.stats["tests_passed"] += 1
                logger.info(f"✅ Dependency test passed: {package_name} ({duration:.2f}s)")

                return TestResult(
                    success=True,
                    message="Compatible with existing dependencies",
                    duration=duration,
                    stdout=stdout.decode(),
                    stderr=stderr.decode(),
                )
            else:
                self.stats["tests_failed"] += 1
                logger.error(f"❌ Dependency conflict detected: {package_name}")

                return TestResult(
                    success=False,
                    message="Conflict with existing dependencies",
                    duration=duration,
                    error_details=stderr.decode(),
                    stdout=stdout.decode(),
                    stderr=stderr.decode(),
                )

        except Exception as e:
            duration = time.time() - start_time
            self.stats["tests_failed"] += 1

            return TestResult(
                success=False,
                message=f"Test execution failed: {e}",
                duration=duration,
                error_details=str(e),
            )

    async def test_basic_functionality(self, package_name: str, test_code: str) -> TestResult:
        """
        基本機能テスト

        Args:
            package_name: パッケージ名
            test_code: 実行するテストコード

        Returns:
            テスト結果
        """
        logger.info(f"🧪 Testing basic functionality: {package_name}")

        start_time = time.time()
        self.stats["tests_run"] += 1

        # テストコードをエスケープ
        escaped_code = test_code.replace("'", "'\\''")

        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=host",
            self.docker_image,
            "bash",
            "-c",
            f"pip install --no-cache-dir {package_name} && python -c '{escaped_code}'",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()
            duration = time.time() - start_time

            if proc.returncode == 0:
                self.stats["tests_passed"] += 1
                logger.info(f"✅ Functionality test passed: {package_name}")

                return TestResult(
                    success=True,
                    message="Basic functionality works as expected",
                    duration=duration,
                    stdout=stdout.decode(),
                    stderr=stderr.decode(),
                )
            else:
                self.stats["tests_failed"] += 1
                logger.error(f"❌ Functionality test failed: {package_name}")

                return TestResult(
                    success=False,
                    message="Basic functionality test failed",
                    duration=duration,
                    error_details=stderr.decode(),
                    stdout=stdout.decode(),
                    stderr=stderr.decode(),
                )

        except Exception as e:
            duration = time.time() - start_time
            self.stats["tests_failed"] += 1

            return TestResult(
                success=False,
                message=f"Test execution failed: {e}",
                duration=duration,
                error_details=str(e),
            )

    async def cleanup_docker_resources(self) -> None:
        """Dockerリソースのクリーンアップ"""
        logger.info("🧹 Cleaning up Docker resources...")

        try:
            # 未使用イメージの削除
            proc = await asyncio.create_subprocess_exec(
                "docker",
                "image",
                "prune",
                "-f",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()

            logger.info("✅ Docker cleanup complete")
        except Exception as e:
            logger.warning(f"⚠️ Docker cleanup failed: {e}")

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return {
            **self.stats,
            "success_rate": (
                self.stats["tests_passed"] / self.stats["tests_run"]
                if self.stats["tests_run"] > 0
                else 0.0
            ),
        }
