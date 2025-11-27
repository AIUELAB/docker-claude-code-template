#!/usr/bin/env python3
"""
Auto Performance Tuner for Claude Code
自動パフォーマンスチューニングシステム
"""

import asyncio
import os
import time
from pathlib import Path
from typing import Any

import psutil
import yaml
from loguru import logger

from .cache_manager import get_cache_manager
from .performance_optimizer import get_connection_pool, get_memory_cache
from .superclaude_project_config import get_config_manager


class AutoPerformanceTuner:
    """自動パフォーマンスチューニング"""

    def __init__(self) -> None:
        self.project_root = Path(os.environ.get("CLAUDE_PROJECT_ROOT", "."))
        self.project_type = os.environ.get("CLAUDE_PROJECT_TYPE", "generic")
        self.config_manager = get_config_manager()
        self.cache_manager = get_cache_manager()
        self.memory_cache = get_memory_cache()
        self.connection_pool = get_connection_pool()

        # Load orchestration config
        self.orchestration_config = self._load_orchestration_config()

        # Performance metrics
        self.metrics = {
            "startup_time": 0,
            "cache_hit_rate": 0,
            "memory_usage": 0,
            "response_times": [],
            "error_count": 0,
        }

        self.performance_mode = "standard"
        self._monitor_task: asyncio.Task | None = None

    def _load_orchestration_config(self) -> dict[str, Any]:
        """オーケストレーション設定を読み込み"""
        config_path = self.project_root / ".claude" / "mcp-orchestration.yaml"
        if config_path.exists():
            with open(config_path) as f:
                return yaml.safe_load(f)
        return {}

    async def analyze_project(self) -> dict[str, Any]:
        """プロジェクトを分析して最適な設定を決定"""
        analysis = {
            "file_count": 0,
            "total_size": 0,
            "complexity": "low",
            "recommended_mode": "standard",
        }

        # Count source files
        extensions = {
            "python": [".py"],
            "node": [".js", ".ts", ".jsx", ".tsx"],
            "rust": [".rs"],
            "go": [".go"],
        }.get(self.project_type, [".py", ".js", ".ts"])

        file_count = 0
        total_size = 0

        for ext in extensions:
            for file in self.project_root.rglob(f"*{ext}"):
                if not any(part.startswith(".") for part in file.parts):
                    file_count += 1
                    total_size += file.stat().st_size

        analysis["file_count"] = file_count
        analysis["total_size"] = total_size

        # Determine complexity and recommended mode
        if file_count > 1000:
            analysis["complexity"] = "high"
            analysis["recommended_mode"] = "ultra"
        elif file_count > 100:
            analysis["complexity"] = "medium"
            analysis["recommended_mode"] = "fast"
        else:
            analysis["complexity"] = "low"
            analysis["recommended_mode"] = "standard"

        logger.info(f"Project analysis: {file_count} files, {total_size/1024/1024:.1f}MB")

        return analysis

    async def auto_tune(self) -> None:
        """自動チューニングを実行"""
        start_time = time.time()

        # Analyze project
        analysis = await self.analyze_project()
        self.performance_mode = analysis["recommended_mode"]

        logger.info(f"Auto-tuning for {self.performance_mode} mode")

        # Apply performance profile
        await self._apply_performance_profile(self.performance_mode)

        # Warm up cache
        await self._warmup_cache()

        # Optimize MCP servers
        await self._optimize_mcp_servers()

        # Monitor and adjust
        self._monitor_task = asyncio.create_task(self._monitor_and_adjust())

        self.metrics["startup_time"] = time.time() - start_time
        logger.info(f"Auto-tuning completed in {self.metrics['startup_time']:.2f}s")

    async def _apply_performance_profile(self, mode: str) -> None:
        """パフォーマンスプロファイルを適用"""
        profiles = self.orchestration_config.get("performance_profiles", {})
        profile = profiles.get(mode, profiles.get("standard", {}))

        # Apply cache settings
        cache_size = profile.get("cache_size", 100)
        self.cache_manager.memory_max_size = cache_size
        self.memory_cache.max_size = cache_size
        logger.debug(f"Cache size set to {cache_size}")

        # Apply connection pool settings
        pool_size = profile.get("connection_pool", 5)
        self.connection_pool.max_connections = pool_size
        logger.debug(f"Connection pool size set to {pool_size}")

        # Apply parallel operation settings
        max_parallel = profile.get("parallel_operations", 5)
        os.environ["CLAUDE_MAX_PARALLEL_TASKS"] = str(max_parallel)
        logger.debug(f"Max parallel tasks set to {max_parallel}")

        # Apply batch size
        batch_size = profile.get("batch_size", 5)
        os.environ["CLAUDE_BATCH_SIZE"] = str(batch_size)

        # Apply async workers
        async_workers = profile.get("async_workers", 3)
        os.environ["CLAUDE_ASYNC_WORKERS"] = str(async_workers)

    async def _warmup_cache(self) -> None:
        """キャッシュをウォームアップ"""
        warmup_config = self.orchestration_config.get("startup_optimization", {}).get(
            "warmup_patterns", []
        )

        # Pre-warm common patterns
        common_data = [
            ("project_type", self.project_type),
            ("project_root", str(self.project_root)),
            ("performance_mode", self.performance_mode),
        ]

        # Add project-specific patterns
        if "project_config" in warmup_config:
            config = self.config_manager.detect_project_config(str(self.project_root))
            if config:
                common_data.append(("project_config", config.project_name))

        # Warm up cache
        await self.cache_manager.warmup(common_data)
        logger.debug(f"Cache warmed up with {len(common_data)} entries")

    async def _optimize_mcp_servers(self) -> None:
        """MCPサーバーを最適化"""
        project_config = self.orchestration_config.get("project_types", {}).get(
            self.project_type, {}
        )

        # Get priority servers
        priority_servers = project_config.get("priority_servers", ["serena"])
        disabled_servers = project_config.get("disabled_servers", [])

        logger.info(f"Priority MCP servers: {priority_servers}")
        if disabled_servers:
            logger.info(f"Disabled MCP servers: {disabled_servers}")

        # Update environment for MCP servers
        os.environ["CLAUDE_MCP_PRIORITY"] = ",".join(priority_servers)
        os.environ["CLAUDE_MCP_DISABLED"] = ",".join(disabled_servers)

    async def _monitor_and_adjust(self) -> None:
        """パフォーマンスを監視して自動調整"""
        while True:
            await asyncio.sleep(30)  # Check every 30 seconds

            # Get current metrics
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            process.cpu_percent()

            self.metrics["memory_usage"] = memory_mb

            # Get cache stats
            cache_stats = self.cache_manager.get_stats()
            if cache_stats["memory_size"] > 0:
                hit_rate = float(cache_stats["hit_rate"].rstrip("%"))
                self.metrics["cache_hit_rate"] = hit_rate

            # Apply recovery rules
            recovery_rules = self.orchestration_config.get("recovery_rules", [])

            for rule in recovery_rules:
                condition = rule.get("condition", "")
                action = rule.get("action", "")

                # Check memory usage
                if "memory_usage > 80%" in condition and memory_mb > 0.8 * 512:
                    if action == "clear_cache":
                        await self.cache_manager.cleanup_expired()
                        logger.warning("High memory usage, cleared expired cache")

                # Check cache hit rate
                if "cache_hit_rate < 50%" in condition and self.metrics["cache_hit_rate"] < 50:
                    # Increase cache size
                    self.cache_manager.memory_max_size = min(
                        self.cache_manager.memory_max_size * 2, 1000
                    )
                    logger.info(
                        f"Low hit rate, increased cache to {self.cache_manager.memory_max_size}"
                    )

                # Check response time (if available)
                if self.metrics["response_times"]:
                    avg_response = sum(self.metrics["response_times"][-10:]) / min(
                        10, len(self.metrics["response_times"])
                    )
                    if "response_time > 5s" in condition and avg_response > 5:
                        if action == "reduce_parallel_operations":
                            current = int(os.environ.get("CLAUDE_MAX_PARALLEL_TASKS", "10"))
                            os.environ["CLAUDE_MAX_PARALLEL_TASKS"] = str(max(1, current - 2))
                            logger.warning(
                                f"Slow response, reduced parallel tasks to {current - 2}"
                            )

    def get_performance_report(self) -> dict[str, Any]:
        """パフォーマンスレポートを取得"""
        cache_stats = self.cache_manager.get_stats()

        return {
            "mode": self.performance_mode,
            "startup_time": f"{self.metrics['startup_time']:.2f}s",
            "cache": {
                "size": cache_stats["memory_size"],
                "max_size": cache_stats["memory_max_size"],
                "hit_rate": cache_stats["hit_rate"],
                "hits": cache_stats["hits"],
                "misses": cache_stats["misses"],
            },
            "memory_usage": f"{self.metrics['memory_usage']:.1f}MB",
            "error_count": self.metrics["error_count"],
            "avg_response_time": (
                f"{sum(self.metrics['response_times'][-10:]) / min(10, len(self.metrics['response_times'])):.2f}s"
                if self.metrics["response_times"]
                else "N/A"
            ),
        }

    async def benchmark(self) -> dict[str, float]:
        """パフォーマンスベンチマークを実行"""
        results = {}

        # Cache benchmark
        start = time.time()
        for i in range(100):
            await self.cache_manager.set(f"bench_{i}", f"value_{i}")
        for i in range(100):
            await self.cache_manager.get(f"bench_{i}")
        results["cache_ops_per_sec"] = 200 / (time.time() - start)

        # Memory allocation benchmark
        start = time.time()
        data = [list(range(1000)) for _ in range(100)]
        results["memory_alloc_time"] = time.time() - start
        del data

        # File I/O benchmark (if applicable)
        test_file = self.project_root / ".benchmark_test"
        start = time.time()
        test_file.write_text("test" * 1000)
        _ = test_file.read_text()
        test_file.unlink()
        results["file_io_time"] = time.time() - start

        return results


# Singleton instance
_tuner: AutoPerformanceTuner | None = None


def get_performance_tuner() -> AutoPerformanceTuner:
    """Get singleton performance tuner"""
    global _tuner
    if _tuner is None:
        _tuner = AutoPerformanceTuner()
    return _tuner


async def auto_tune_performance():
    """Entry point for auto-tuning"""
    tuner = get_performance_tuner()
    await tuner.auto_tune()
    return tuner.get_performance_report()


# CLI entry point
async def main() -> None:
    """Main entry point for testing"""
    import json

    # Auto-tune
    report = await auto_tune_performance()
    print("Performance Tuning Report:")
    print(json.dumps(report, indent=2))

    # Run benchmark
    tuner = get_performance_tuner()
    benchmark = await tuner.benchmark()
    print("\nBenchmark Results:")
    print(json.dumps(benchmark, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
