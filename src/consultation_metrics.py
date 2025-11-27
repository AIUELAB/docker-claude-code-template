#!/usr/bin/env python3
"""
協議システムメトリクス収集

Prometheus互換のメトリクスを収集・公開します。
"""

import asyncio
import logging
import os
import time
from collections.abc import Callable
from datetime import datetime
from functools import wraps
from typing import Any

import psutil
import redis
from aiohttp import web
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    Info,
    Summary,
    generate_latest,
)
from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# メトリクスレジストリ
registry = CollectorRegistry()

# ===========================================
# カスタムメトリクス定義
# ===========================================

# カウンター
consultation_requests_total = Counter(
    "consultation_requests_total",
    "Total number of consultation requests",
    ["method", "endpoint", "status"],
    registry=registry,
)

consultation_errors_total = Counter(
    "consultation_errors_total",
    "Total number of consultation errors",
    ["error_type", "component"],
    registry=registry,
)

cache_hits_total = Counter("cache_hits_total", "Total number of cache hits", registry=registry)

cache_misses_total = Counter(
    "cache_misses_total", "Total number of cache misses", registry=registry
)

# ヒストグラム
consultation_duration_seconds = Histogram(
    "consultation_duration_seconds",
    "Consultation request duration in seconds",
    ["operation"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=registry,
)

response_size_bytes = Histogram(
    "response_size_bytes",
    "Response size in bytes",
    buckets=(100, 1000, 10000, 100000, 1000000),
    registry=registry,
)

# ゲージ
consultation_confidence = Gauge(
    "consultation_confidence", "Current consultation confidence level", registry=registry
)

consultation_complexity_total = Gauge(
    "consultation_complexity_total",
    "Total consultations by complexity level",
    ["complexity_level"],
    registry=registry,
)

active_consultations = Gauge(
    "active_consultations", "Number of active consultations", registry=registry
)

redis_queue_length = Gauge("redis_queue_length", "Redis queue length", ["queue"], registry=registry)

memory_usage_bytes = Gauge(
    "memory_usage_bytes", "Memory usage in bytes", ["type"], registry=registry
)

# サマリー
consultation_processing_time = Summary(
    "consultation_processing_time_seconds", "Time spent processing consultations", registry=registry
)

# Info
system_info = Info("consultation_system", "Consultation system information", registry=registry)

# ===========================================
# カスタムコレクター
# ===========================================


class ConsultationCollector:
    """協議システム専用コレクター"""

    def __init__(self, redis_client: redis.Redis | None = None) -> None:
        self.redis_client = redis_client
        self.consultation_stats = {}

    def collect(self) -> Any:
        """メトリクス収集"""
        # システムメトリクス
        yield self._collect_system_metrics()

        # Redis メトリクス
        if self.redis_client:
            yield from self._collect_redis_metrics()

        # カスタムメトリクス
        yield from self._collect_custom_metrics()

    def _collect_system_metrics(self):
        """システムメトリクス収集"""
        process = psutil.Process()

        # CPU使用率
        cpu_percent = process.cpu_percent()
        yield GaugeMetricFamily(
            "process_cpu_percent", "Process CPU usage percentage", value=cpu_percent
        )

        # メモリ使用量
        memory_info = process.memory_info()
        yield GaugeMetricFamily(
            "process_memory_rss_bytes", "Process RSS memory in bytes", value=memory_info.rss
        )
        yield GaugeMetricFamily(
            "process_memory_vms_bytes", "Process VMS memory in bytes", value=memory_info.vms
        )

        # オープンファイル数
        open_files = len(process.open_files())
        yield GaugeMetricFamily("process_open_files", "Number of open files", value=open_files)

        # スレッド数
        num_threads = process.num_threads()
        yield GaugeMetricFamily("process_threads", "Number of threads", value=num_threads)

    def _collect_redis_metrics(self):
        """Redisメトリクス収集"""
        try:
            # Redis情報
            info = self.redis_client.info()

            yield GaugeMetricFamily(
                "redis_connected_clients",
                "Number of connected Redis clients",
                value=info.get("connected_clients", 0),
            )

            yield GaugeMetricFamily(
                "redis_used_memory_bytes",
                "Redis memory usage in bytes",
                value=info.get("used_memory", 0),
            )

            yield CounterMetricFamily(
                "redis_total_commands_processed",
                "Total Redis commands processed",
                value=info.get("total_commands_processed", 0),
            )

            # キュー長
            for queue_name in ["consultation_tasks", "high_priority", "low_priority"]:
                queue_length = self.redis_client.llen(queue_name)
                redis_queue_length.labels(queue=queue_name).set(queue_length)

        except Exception as e:
            logger.error(f"Failed to collect Redis metrics: {e}")

    def _collect_custom_metrics(self):
        """カスタムメトリクス収集"""
        # 協議統計
        if self.consultation_stats:
            for stat_name, value in self.consultation_stats.items():
                yield GaugeMetricFamily(
                    f"consultation_{stat_name}", f"Consultation {stat_name}", value=value
                )

    def update_stats(self, stats: dict[str, Any]) -> None:
        """統計更新"""
        self.consultation_stats.update(stats)


# ===========================================
# メトリクスデコレータ
# ===========================================


def track_request_metrics(method: str, endpoint: str) -> Callable:
    """リクエストメトリクストラッキング"""

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"

            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                consultation_errors_total.labels(error_type=type(e).__name__, component="api").inc()
                raise
            finally:
                duration = time.time() - start_time
                consultation_requests_total.labels(
                    method=method, endpoint=endpoint, status=status
                ).inc()
                consultation_duration_seconds.labels(operation=endpoint).observe(duration)

        return wrapper

    return decorator


def track_consultation_metrics() -> Callable:
    """協議メトリクストラッキング"""

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            active_consultations.inc()

            with consultation_processing_time.time():
                try:
                    result = await func(*args, **kwargs)

                    # 信頼度を記録
                    if hasattr(result, "confidence"):
                        consultation_confidence.set(result.confidence)

                    # 複雑度を記録
                    if hasattr(result, "complexity_level"):
                        consultation_complexity_total.labels(
                            complexity_level=result.complexity_level.name
                        ).inc()

                    return result
                finally:
                    active_consultations.dec()

        return wrapper

    return decorator


def track_cache_metrics(func) -> Callable:
    """キャッシュメトリクストラッキング"""

    @wraps(func)
    def wrapper(self, key, *args, **kwargs):
        result = func(self, key, *args, **kwargs)

        if result is not None:
            cache_hits_total.inc()
        else:
            cache_misses_total.inc()

        return result

    return wrapper


# ===========================================
# メトリクスエクスポーター
# ===========================================


class MetricsExporter:
    """メトリクスエクスポーター"""

    def __init__(self, port: int = 9090, redis_client: redis.Redis | None = None) -> None:
        self.port = port
        self.app = web.Application()
        self.collector = ConsultationCollector(redis_client)

        # カスタムコレクター登録
        registry.register(self.collector)

        # ルート設定
        self.app.router.add_get("/metrics", self.metrics_handler)
        self.app.router.add_get("/health", self.health_handler)

        # システム情報設定
        system_info.info(
            {
                "version": "1.0.0",
                "environment": "production",
                "start_time": datetime.now().isoformat(),
            }
        )

    async def metrics_handler(self, request) -> web.Response:
        """メトリクスエンドポイント"""
        # メモリ使用量更新
        process = psutil.Process()
        memory_info = process.memory_info()
        memory_usage_bytes.labels(type="rss").set(memory_info.rss)
        memory_usage_bytes.labels(type="vms").set(memory_info.vms)

        # メトリクス生成
        metrics = generate_latest(registry)

        return web.Response(body=metrics, content_type=CONTENT_TYPE_LATEST)

    async def health_handler(self, request) -> web.Response:
        """ヘルスチェックエンドポイント"""
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "active_consultations": active_consultations._value.get(),
                "error_rate": self._calculate_error_rate(),
                "cache_hit_rate": self._calculate_cache_hit_rate(),
            },
        }

        return web.json_response(health_status)

    def _calculate_error_rate(self) -> float:
        """エラー率計算"""
        try:
            total_errors = sum(consultation_errors_total._metrics.values())
            total_requests = sum(consultation_requests_total._metrics.values())

            if total_requests == 0:
                return 0.0

            return total_errors / total_requests
        except Exception:
            return 0.0

    def _calculate_cache_hit_rate(self) -> float:
        """キャッシュヒット率計算"""
        try:
            hits = cache_hits_total._value.get()
            misses = cache_misses_total._value.get()
            total = hits + misses

            if total == 0:
                return 0.0

            return hits / total
        except Exception:
            return 0.0

    def update_consultation_stats(self, stats: dict[str, Any]) -> None:
        """協議統計更新"""
        self.collector.update_stats(stats)

    async def start(self) -> None:
        """サーバー起動"""
        # 環境変数からホストを取得（デフォルトはローカルのみ）
        host = os.getenv("METRICS_HOST", "127.0.0.1")
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, host, self.port)
        await site.start()
        logger.info(f"Metrics server started on {host}:{self.port}")


# ===========================================
# 統合メトリクスマネージャー
# ===========================================


class MetricsManager:
    """統合メトリクスマネージャー"""

    def __init__(self, redis_client: redis.Redis | None = None) -> None:
        self.exporter = MetricsExporter(redis_client=redis_client)
        self.start_time = time.time()
        self._stats_task: asyncio.Task | None = None

    async def start(self) -> None:
        """メトリクスシステム起動"""
        await self.exporter.start()

        # 定期的な統計更新
        self._stats_task = asyncio.create_task(self._update_stats_periodically())

    async def _update_stats_periodically(self) -> None:
        """定期統計更新"""
        while True:
            try:
                # アップタイム
                uptime = time.time() - self.start_time

                stats = {
                    "uptime_seconds": uptime,
                    "requests_per_second": self._calculate_rps(),
                    "average_confidence": consultation_confidence._value.get(),
                }

                self.exporter.update_consultation_stats(stats)

            except Exception as e:
                logger.error(f"Failed to update stats: {e}")

            await asyncio.sleep(10)  # 10秒ごとに更新

    def _calculate_rps(self) -> float:
        """RPS計算"""
        # 簡略化された実装
        return 0.0

    @track_request_metrics("POST", "/api/consult")
    @track_consultation_metrics()
    async def track_consultation(self, consultation_func: Callable) -> Any:
        """協議トラッキング"""
        return await consultation_func()


# ===========================================
# メイン実行
# ===========================================


async def main() -> None:
    """メトリクスサーバー起動"""
    # Redis接続（オプション）
    try:
        redis_client = redis.Redis(host="localhost", port=6379, db=0)
        redis_client.ping()
    except Exception:
        redis_client = None
        logger.warning("Redis not available, some metrics will be disabled")

    # メトリクスマネージャー起動
    manager = MetricsManager(redis_client)
    await manager.start()

    # 無限ループ
    while True:
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
