#!/usr/bin/env python3
"""
協議システム パフォーマンス最適化モジュール

このモジュールは、Claude Code + Codex MCP協議システムの
パフォーマンスを最適化し、エラー処理を強化します。

フェーズ3実装:
- キャッシング戦略
- 並列処理の最適化
- エラーリカバリー
- タイムアウト管理
- リソース最適化
"""

import asyncio
import builtins
import concurrent.futures
import hashlib
import logging
import time
from asyncio import Queue, QueueFull
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, TypeVar

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

T = TypeVar("T")

# 定数定義
DEFAULT_CACHE_SIZE = 100
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_MAX_CONCURRENT_TASKS = 10
RECENT_ERROR_HISTORY_SIZE = 100
DEFAULT_DEMO_CACHE_SIZE = 50
DEFAULT_DEMO_TASK_COUNT = 10
HIGH_COMPLEXITY_THRESHOLD = 10
SCORE_DIVISOR_OFFSET = 1  # スコア計算時の0除算回避用


class CacheStrategy(Enum):
    """キャッシュ戦略"""

    LRU = "lru"  # Least Recently Used
    TTL = "ttl"  # Time To Live
    ADAPTIVE = "adaptive"  # 適応的キャッシング


@dataclass
class PerformanceMetrics:
    """パフォーマンスメトリクス"""

    cache_hits: int = 0
    cache_misses: int = 0
    avg_response_time: float = 0.0
    max_response_time: float = 0.0
    min_response_time: float = float("inf")
    total_requests: int = 0
    failed_requests: int = 0
    timeout_count: int = 0
    concurrent_requests: int = 0
    memory_usage_mb: float = 0.0


class OptimizedCache:
    """最適化されたキャッシュシステム"""

    def __init__(
        self,
        strategy: CacheStrategy = CacheStrategy.ADAPTIVE,
        max_size: int = DEFAULT_CACHE_SIZE,
        ttl: timedelta = timedelta(hours=1),
    ) -> None:
        """初期化"""
        self.strategy = strategy
        self.max_size = max_size
        self.ttl = ttl
        self._cache = OrderedDict()
        self._access_counts = {}
        self._creation_times = {}
        self.metrics = PerformanceMetrics()

    def _generate_key(self, *args, **kwargs) -> str:
        """キャッシュキーを生成"""
        key_data = f"{args}{sorted(kwargs.items())}"
        return hashlib.sha256(key_data.encode()).hexdigest()

    def get(self, key: str) -> Any | None:
        """キャッシュから取得"""
        if key in self._cache:
            # TTLチェック
            if self.strategy in [CacheStrategy.TTL, CacheStrategy.ADAPTIVE]:
                created_at = self._creation_times.get(key)
                if created_at and datetime.now() - created_at > self.ttl:
                    self.invalidate(key)
                    self.metrics.cache_misses += 1
                    return None

            # LRU更新
            if self.strategy in [CacheStrategy.LRU, CacheStrategy.ADAPTIVE]:
                self._cache.move_to_end(key)

            # アクセスカウント更新
            self._access_counts[key] = self._access_counts.get(key, 0) + 1
            self.metrics.cache_hits += 1
            return self._cache[key]

        self.metrics.cache_misses += 1
        return None

    def set(self, key: str, value: Any) -> None:
        """キャッシュに設定"""
        # サイズ制限チェック
        if len(self._cache) >= self.max_size:
            self._evict()

        self._cache[key] = value
        self._creation_times[key] = datetime.now()
        self._access_counts[key] = 0

    def _evict(self) -> None:
        """エビクション（退去）処理"""
        if self.strategy == CacheStrategy.LRU:
            # 最も古いアイテムを削除
            self._cache.popitem(last=False)
        elif self.strategy == CacheStrategy.ADAPTIVE:
            # アクセス頻度と経過時間を考慮
            candidates = []
            now = datetime.now()

            for key in self._cache:
                age = (now - self._creation_times[key]).total_seconds()
                access_count = self._access_counts.get(key, 0)
                score = access_count / (age + SCORE_DIVISOR_OFFSET)  # スコアが低いほど削除候補
                candidates.append((score, key))

            # スコアが最も低いアイテムを削除
            candidates.sort()
            if candidates:
                _, key_to_remove = candidates[0]
                self.invalidate(key_to_remove)

    def invalidate(self, key: str) -> None:
        """キャッシュを無効化"""
        self._cache.pop(key, None)
        self._creation_times.pop(key, None)
        self._access_counts.pop(key, None)

    def clear(self) -> None:
        """キャッシュをクリア"""
        self._cache.clear()
        self._creation_times.clear()
        self._access_counts.clear()

    def get_hit_rate(self) -> float:
        """ヒット率を取得"""
        total = self.metrics.cache_hits + self.metrics.cache_misses
        return self.metrics.cache_hits / total if total > 0 else 0.0


class ErrorHandler:
    """高度なエラーハンドリング"""

    def __init__(self, max_retries: int = 3, backoff_factor: float = 2.0) -> None:
        """初期化"""
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.error_history = []

    async def execute_with_retry(self, func: Callable, *args, **kwargs) -> Any:
        """リトライ付きで実行"""
        last_error = None
        retry_delay = 1.0

        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            except builtins.TimeoutError as e:
                logger.warning(f"Timeout on attempt {attempt + 1}: {e}")
                last_error = e
            except Exception as e:
                logger.error(f"Error on attempt {attempt + 1}: {e}")
                last_error = e
                self.error_history.append(
                    {"timestamp": datetime.now(), "error": str(e), "attempt": attempt + 1}
                )

            if attempt < self.max_retries - 1:
                await asyncio.sleep(retry_delay)
                retry_delay *= self.backoff_factor

        raise last_error or Exception("Max retries exceeded")

    def get_error_summary(self) -> dict[str, Any]:
        """エラーサマリーを取得"""
        if not self.error_history:
            return {"total_errors": 0}

        recent_errors = self.error_history[-RECENT_ERROR_HISTORY_SIZE:]  # 最新100件
        error_types = {}

        for error in recent_errors:
            error_msg = error["error"]
            error_type = error_msg.split(":")[0] if ":" in error_msg else "Unknown"
            error_types[error_type] = error_types.get(error_type, 0) + 1

        return {
            "total_errors": len(self.error_history),
            "recent_errors": len(recent_errors),
            "error_types": error_types,
            "last_error": self.error_history[-1] if self.error_history else None,
        }


class ResourcePool:
    """リソースプール管理"""

    def __init__(self, max_size: int = DEFAULT_MAX_CONCURRENT_TASKS) -> None:
        """初期化"""
        self.max_size = max_size
        self._pool: Queue = Queue(maxsize=max_size)
        self._semaphore = asyncio.Semaphore(max_size)
        self._active_resources = 0

    async def acquire(self, timeout: float | None = None) -> Any:
        """リソースを取得"""
        try:
            async with asyncio.timeout(timeout or DEFAULT_TIMEOUT_SECONDS):
                await self._semaphore.acquire()
                self._active_resources += 1

                # プールからリソースを取得または新規作成
                try:
                    resource = self._pool.get_nowait()
                except asyncio.QueueEmpty:
                    resource = await self._create_resource()

                return resource
        except builtins.TimeoutError:
            raise builtins.TimeoutError(f"Resource acquisition timed out after {timeout} seconds")

    async def release(self, resource: Any) -> None:
        """リソースを解放"""
        try:
            self._pool.put_nowait(resource)
        except QueueFull:
            # プールが満杯の場合はリソースを破棄
            await self._destroy_resource(resource)
        finally:
            self._active_resources -= 1
            self._semaphore.release()

    async def _create_resource(self) -> Any:
        """新しいリソースを作成"""
        # 実装に応じてカスタマイズ
        return {}

    async def _destroy_resource(self, resource: Any) -> None:
        """リソースを破棄"""
        # 実装に応じてカスタマイズ
        pass

    def get_usage(self) -> dict[str, int]:
        """使用状況を取得"""
        return {
            "active": self._active_resources,
            "available": self.max_size - self._active_resources,
            "pool_size": self._pool.qsize(),
        }


class OptimizedConsultationExecutor:
    """最適化された協議実行エンジン"""

    def __init__(
        self, cache: OptimizedCache, error_handler: ErrorHandler, resource_pool: ResourcePool
    ) -> None:
        """初期化"""
        self.cache = cache
        self.error_handler = error_handler
        self.resource_pool = resource_pool
        self.metrics = PerformanceMetrics()
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=5)

    async def execute_optimized(
        self,
        func: Callable,
        *args,
        use_cache: bool = True,
        timeout: float = float(DEFAULT_TIMEOUT_SECONDS),
        **kwargs,
    ) -> Any:
        """最適化された実行"""
        start_time = time.time()
        cache_key = None

        try:
            # キャッシュチェック
            if use_cache:
                cache_key = self.cache._generate_key(func.__name__, *args, **kwargs)
                cached_result = self.cache.get(cache_key)
                if cached_result is not None:
                    logger.info(f"Cache hit for {func.__name__}")
                    return cached_result

            # リソース取得
            resource = await self.resource_pool.acquire(timeout=timeout / 2)

            try:
                # エラーハンドリング付きで実行
                result = await asyncio.wait_for(
                    self.error_handler.execute_with_retry(func, *args, **kwargs), timeout=timeout
                )

                # キャッシュに保存
                if use_cache and cache_key:
                    self.cache.set(cache_key, result)

                # メトリクス更新
                self._update_metrics(start_time, success=True)

                return result

            finally:
                # リソース解放
                await self.resource_pool.release(resource)

        except builtins.TimeoutError:
            logger.error(f"Timeout executing {func.__name__}")
            self.metrics.timeout_count += 1
            self._update_metrics(start_time, success=False)
            raise
        except Exception as e:
            logger.error(f"Error executing {func.__name__}: {e}")
            self.metrics.failed_requests += 1
            self._update_metrics(start_time, success=False)
            raise

    def _update_metrics(self, start_time: float, success: bool) -> None:
        """メトリクスを更新"""
        elapsed = time.time() - start_time
        self.metrics.total_requests += 1

        if success:
            # 平均応答時間を更新
            n = self.metrics.total_requests
            self.metrics.avg_response_time = (
                self.metrics.avg_response_time * (n - 1) + elapsed
            ) / n
            self.metrics.max_response_time = max(self.metrics.max_response_time, elapsed)
            self.metrics.min_response_time = min(self.metrics.min_response_time, elapsed)

    async def execute_parallel(
        self, tasks: list[tuple[Callable, tuple, dict]], max_concurrent: int = 5
    ) -> list[Any]:
        """並列実行"""
        semaphore = asyncio.Semaphore(max_concurrent)
        results = []

        async def execute_with_semaphore(func, args, kwargs):
            async with semaphore:
                return await self.execute_optimized(func, *args, **kwargs)

        # すべてのタスクを並列実行
        tasks_to_execute = [
            execute_with_semaphore(func, args, kwargs) for func, args, kwargs in tasks
        ]

        results = await asyncio.gather(*tasks_to_execute, return_exceptions=True)

        # エラーチェック
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Task {i} failed: {result}")

        return results

    def get_performance_report(self) -> dict[str, Any]:
        """パフォーマンスレポートを取得"""
        cache_hit_rate = self.cache.get_hit_rate()
        error_summary = self.error_handler.get_error_summary()
        resource_usage = self.resource_pool.get_usage()

        return {
            "metrics": {
                "total_requests": self.metrics.total_requests,
                "failed_requests": self.metrics.failed_requests,
                "timeout_count": self.metrics.timeout_count,
                "avg_response_time": f"{self.metrics.avg_response_time:.3f}s",
                "max_response_time": f"{self.metrics.max_response_time:.3f}s",
                "min_response_time": f"{self.metrics.min_response_time:.3f}s",
            },
            "cache": {
                "hit_rate": f"{cache_hit_rate:.2%}",
                "hits": self.cache.metrics.cache_hits,
                "misses": self.cache.metrics.cache_misses,
                "size": len(self.cache._cache),
            },
            "errors": error_summary,
            "resources": resource_usage,
        }


async def demonstration() -> None:
    """最適化システムのデモンストレーション"""
    print("\n" + "=" * 70)
    print("⚡ 協議システム パフォーマンス最適化 デモ")
    print("=" * 70)

    # 最適化コンポーネントを初期化
    cache = OptimizedCache(strategy=CacheStrategy.ADAPTIVE, max_size=50)
    error_handler = ErrorHandler(max_retries=3, backoff_factor=2.0)
    resource_pool = ResourcePool(max_size=5)
    executor = OptimizedConsultationExecutor(cache, error_handler, resource_pool)

    # テスト関数
    async def simulate_consultation(task_id: str, complexity: int) -> dict:
        """協議をシミュレート"""
        await asyncio.sleep(0.1 * complexity)  # 複雑度に応じた処理時間

        if complexity > 8:
            # 高複雑度はエラーの可能性
            import random

            if random.random() < 0.3:
                raise Exception(f"Complex task {task_id} failed")

        return {
            "task_id": task_id,
            "result": f"Completed with complexity {complexity}",
            "timestamp": datetime.now().isoformat(),
        }

    print("\n📊 最適化テスト開始...")

    # 1. キャッシュ効果のテスト
    print("\n1️⃣ キャッシュ効果のテスト")
    for i in range(3):
        print(f"\n  実行 {i + 1}回目:")
        start = time.time()
        await executor.execute_optimized(simulate_consultation, "cache_test", 3, use_cache=True)
        elapsed = time.time() - start
        print(f"    時間: {elapsed:.3f}秒")

    # 2. 並列実行のテスト
    print("\n2️⃣ 並列実行のテスト")
    tasks = [(simulate_consultation, (f"task_{i}", i % 5 + 1), {}) for i in range(10)]

    start = time.time()
    results = await executor.execute_parallel(tasks, max_concurrent=5)
    elapsed = time.time() - start
    print(f"  10タスクの並列実行: {elapsed:.3f}秒")
    print(f"  成功: {sum(1 for r in results if not isinstance(r, Exception))}/10")

    # 3. エラーハンドリングのテスト
    print("\n3️⃣ エラーハンドリングのテスト")
    try:
        await executor.execute_optimized(
            simulate_consultation,
            "error_test",
            10,  # 高複雑度（エラーの可能性）
            use_cache=False,
        )
        print("  成功")
    except Exception as e:
        print(f"  エラー処理済み: {e}")

    # パフォーマンスレポート
    print("\n" + "=" * 60)
    print("📈 パフォーマンスレポート")
    print("=" * 60)

    report = executor.get_performance_report()

    print("\n🎯 メトリクス:")
    for key, value in report["metrics"].items():
        print(f"  {key}: {value}")

    print("\n💾 キャッシュ:")
    for key, value in report["cache"].items():
        print(f"  {key}: {value}")

    print("\n⚠️ エラー:")
    print(f"  総エラー数: {report['errors']['total_errors']}")

    print("\n🔧 リソース:")
    for key, value in report["resources"].items():
        print(f"  {key}: {value}")

    print("\n" + "=" * 60)
    print("✅ 最適化デモ完了")


if __name__ == "__main__":
    asyncio.run(demonstration())
