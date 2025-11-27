#!/usr/bin/env python3
"""
パフォーマンステスター - パッケージ導入の性能影響測定
"""

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

# パフォーマンス許容閾値
MAX_IMPORT_TIME = 1.0  # インポート時間: 1秒未満
MAX_MEMORY_USAGE = 50.0  # メモリ使用量: 50MB未満
MAX_STARTUP_OVERHEAD = 0.5  # 起動オーバーヘッド: 0.5秒未満


@dataclass
class PerformanceMetrics:
    """パフォーマンス測定結果"""

    import_time: float  # インポート時間（秒）
    memory_usage: float  # メモリ使用量（MB）
    package_size: float  # パッケージサイズ（MB）
    startup_overhead: float  # 起動オーバーヘッド（秒）

    # 許容範囲判定
    @property
    def is_acceptable(self) -> bool:
        """パフォーマンスが許容範囲内か判定"""
        return (
            self.import_time < MAX_IMPORT_TIME
            and self.memory_usage < MAX_MEMORY_USAGE
            and self.startup_overhead < MAX_STARTUP_OVERHEAD
        )

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            "import_time": round(self.import_time, 3),
            "memory_usage": round(self.memory_usage, 2),
            "package_size": round(self.package_size, 2),
            "startup_overhead": round(self.startup_overhead, 3),
            "is_acceptable": self.is_acceptable,
        }


class PerformanceTester:
    """
    パフォーマンステスター

    パッケージ導入による性能影響を測定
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
            "acceptable_count": 0,
            "slow_imports": 0,
            "high_memory": 0,
        }

    async def measure_performance(
        self, package_name: str, package_version: str | None = None
    ) -> PerformanceMetrics:
        """
        パッケージのパフォーマンスを測定

        Args:
            package_name: パッケージ名
            package_version: バージョン

        Returns:
            パフォーマンス測定結果
        """
        logger.info(f"⚡ Measuring performance: {package_name}")

        self.stats["tests_run"] += 1

        # 各測定を並行実行
        import_time_task = self._measure_import_time(package_name, package_version)
        memory_task = self._measure_memory_usage(package_name, package_version)
        size_task = self._measure_package_size(package_name, package_version)
        startup_task = self._measure_startup_overhead(package_name, package_version)

        import_time, memory, size, startup = await asyncio.gather(
            import_time_task, memory_task, size_task, startup_task
        )

        metrics = PerformanceMetrics(
            import_time=import_time,
            memory_usage=memory,
            package_size=size,
            startup_overhead=startup,
        )

        # 統計更新
        if metrics.is_acceptable:
            self.stats["acceptable_count"] += 1
            logger.info("✅ Performance acceptable")
        else:
            if metrics.import_time >= MAX_IMPORT_TIME:
                self.stats["slow_imports"] += 1
                logger.warning(f"⚠️ Slow import: {metrics.import_time:.2f}s")
            if metrics.memory_usage >= MAX_MEMORY_USAGE:
                self.stats["high_memory"] += 1
                logger.warning(f"⚠️ High memory: {metrics.memory_usage:.2f}MB")

        return metrics

    async def _measure_import_time(
        self, package_name: str, package_version: str | None = None
    ) -> float:
        """
        インポート時間を測定

        Args:
            package_name: パッケージ名
            package_version: バージョン

        Returns:
            インポート時間（秒）
        """
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        # Pythonコードでインポート時間を測定
        test_code = f"""
import time
start = time.time()
import {package_name}
duration = time.time() - start
print(f"IMPORT_TIME:{{duration}}")
"""

        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=host",
            self.docker_image,
            "bash",
            "-c",
            f"pip install --no-cache-dir -q {package_spec} && python -c '{test_code}'",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                output = stdout.decode()
                for line in output.splitlines():
                    if line.startswith("IMPORT_TIME:"):
                        return float(line.split(":")[1])

        except Exception as e:
            logger.error(f"Failed to measure import time: {e}")

        return 0.0

    async def _measure_memory_usage(
        self, package_name: str, package_version: str | None = None
    ) -> float:
        """
        メモリ使用量を測定

        Args:
            package_name: パッケージ名
            package_version: バージョン

        Returns:
            メモリ使用量（MB）
        """
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        # psutilを使用してメモリ使用量を測定
        test_code = f"""
import psutil
import os
process = psutil.Process(os.getpid())
mem_before = process.memory_info().rss / 1024 / 1024
import {package_name}
mem_after = process.memory_info().rss / 1024 / 1024
print(f"MEMORY_USAGE:{{mem_after - mem_before}}")
"""

        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=host",
            self.docker_image,
            "bash",
            "-c",
            f"pip install --no-cache-dir -q {package_spec} psutil && python -c '{test_code}'",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                output = stdout.decode()
                for line in output.splitlines():
                    if line.startswith("MEMORY_USAGE:"):
                        return float(line.split(":")[1])

        except Exception as e:
            logger.error(f"Failed to measure memory usage: {e}")

        return 0.0

    async def _measure_package_size(
        self, package_name: str, package_version: str | None = None
    ) -> float:
        """
        パッケージサイズを測定

        Args:
            package_name: パッケージ名
            package_version: バージョン

        Returns:
            パッケージサイズ（MB）
        """
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        # pip showでサイズを取得
        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network=host",
            self.docker_image,
            "bash",
            "-c",
            f"pip install --no-cache-dir -q {package_spec} && "
            f"pip show {package_name} | grep 'Size:' || echo 'Size: 0'",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                output = stdout.decode()
                # "Size: 123456" のような形式からサイズを抽出
                for line in output.splitlines():
                    if "Size:" in line:
                        size_str = line.split(":")[1].strip()
                        # バイト数をMBに変換
                        try:
                            size_bytes = int(size_str)
                            return size_bytes / 1024 / 1024
                        except ValueError:
                            pass

        except Exception as e:
            logger.error(f"Failed to measure package size: {e}")

        return 0.0

    async def _measure_startup_overhead(
        self, package_name: str, package_version: str | None = None
    ) -> float:
        """
        起動オーバーヘッドを測定

        Args:
            package_name: パッケージ名
            package_version: バージョン

        Returns:
            起動オーバーヘッド（秒）
        """
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        # Python起動時間の差分を測定
        # インポートなし vs インポートあり
        test_code_without = "import sys; sys.exit(0)"
        test_code_with = f"import {package_name}; import sys; sys.exit(0)"

        async def measure_startup(code: str) -> float:
            docker_cmd = [
                "docker",
                "run",
                "--rm",
                "-i",
                "--network=host",
                self.docker_image,
                "bash",
                "-c",
                f"pip install --no-cache-dir -q {package_spec} && "
                f"time python -c '{code}' 2>&1 | grep real",
            ]

            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                output = stdout.decode()
                # "real 0m0.123s" のような形式から時間を抽出
                for line in output.splitlines():
                    if "real" in line:
                        try:
                            time_str = line.split()[1]
                            minutes, seconds = time_str.replace("s", "").split("m")
                            return float(minutes) * 60 + float(seconds)
                        except (ValueError, IndexError):
                            pass

            return 0.0

        try:
            without_time, with_time = await asyncio.gather(
                measure_startup(test_code_without), measure_startup(test_code_with)
            )

            overhead = with_time - without_time
            return max(overhead, 0.0)  # 負の値は0にする

        except Exception as e:
            logger.error(f"Failed to measure startup overhead: {e}")
            return 0.0

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return {
            **self.stats,
            "acceptable_rate": (
                self.stats["acceptable_count"] / self.stats["tests_run"]
                if self.stats["tests_run"] > 0
                else 0.0
            ),
        }
