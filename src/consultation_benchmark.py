#!/usr/bin/env python3
"""
協議システム パフォーマンスベンチマークスイート

本番環境の負荷に対する性能測定と最適化ポイントの特定を行います。
"""

import asyncio
import json
import logging
import random
import statistics
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import psutil
import seaborn as sns
import uvloop
from tqdm import tqdm

from src.claude_codex_consultation import (
    AnalysisMode,
    ComplexityLevel,
    ConsultationRequest,
    ConsultationSystem,
)
from src.consultation_api_server import ConsultationAPIServer
from src.consultation_optimizer import ConsultationOptimizer

# uvloopで高速化
asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())

# ロギング設定
logger = logging.getLogger(__name__)

# ===========================================
# ベンチマーク結果の定義
# ===========================================


@dataclass
class BenchmarkMetrics:
    """ベンチマークメトリクス"""

    latency_p50: float = 0.0
    latency_p95: float = 0.0
    latency_p99: float = 0.0
    throughput_rps: float = 0.0
    error_rate: float = 0.0
    cpu_usage_avg: float = 0.0
    memory_usage_mb: float = 0.0
    cache_hit_rate: float = 0.0
    concurrent_requests: int = 0
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return asdict(self)


@dataclass
class BenchmarkScenario:
    """ベンチマークシナリオ"""

    name: str
    concurrent_users: int
    request_duration_seconds: int
    complexity_distribution: dict[str, float]
    cache_enabled: bool = True
    description: str = ""
    target_rps: float | None = None

    def __hash__(self):
        return hash(self.name)


@dataclass
class BenchmarkResult:
    """ベンチマーク結果"""

    scenario: BenchmarkScenario
    metrics: BenchmarkMetrics
    timestamp: datetime = field(default_factory=datetime.now)
    raw_latencies: list[float] = field(default_factory=list)
    error_details: list[str] = field(default_factory=list)

    def summary(self) -> str:
        """結果サマリー生成"""
        return f"""
=== {self.scenario.name} ===
並行ユーザー数: {self.scenario.concurrent_users}
実行時間: {self.scenario.request_duration_seconds}秒
総リクエスト数: {self.metrics.total_requests}
成功率: {self.metrics.successful_requests / max(1, self.metrics.total_requests) * 100:.1f}%

【レスポンス時間】
P50: {self.metrics.latency_p50:.3f}秒
P95: {self.metrics.latency_p95:.3f}秒
P99: {self.metrics.latency_p99:.3f}秒

【パフォーマンス】
スループット: {self.metrics.throughput_rps:.1f} RPS
エラー率: {self.metrics.error_rate:.2%}
キャッシュヒット率: {self.metrics.cache_hit_rate:.1%}

【リソース使用状況】
CPU使用率: {self.metrics.cpu_usage_avg:.1f}%
メモリ使用量: {self.metrics.memory_usage_mb:.1f} MB
        """


# ===========================================
# ベンチマークランナー
# ===========================================


class BenchmarkRunner:
    """ベンチマーク実行エンジン"""

    def __init__(self) -> None:
        self.consultation_system = ConsultationSystem()
        self.optimizer = ConsultationOptimizer()
        self.api_server = None
        self.results: list[BenchmarkResult] = []
        self._api_server_task: asyncio.Task | None = None

    async def setup(self) -> None:
        """セットアップ"""
        # APIサーバー起動
        self.api_server = ConsultationAPIServer()
        self._api_server_task = asyncio.create_task(self.api_server.start())
        await asyncio.sleep(2)  # サーバー起動待ち

        # ウォームアップ
        await self._warmup()

    async def teardown(self) -> None:
        """クリーンアップ"""
        if self.api_server:
            # サーバー停止
            pass

    async def _warmup(self) -> None:
        """ウォームアップ"""
        print("🔥 ウォームアップ中...")

        # 各複雑度で数回実行
        for complexity in ComplexityLevel:
            for _ in range(3):
                request = self._generate_request(complexity)
                try:
                    await self.consultation_system.consult(request)
                except Exception as e:
                    logger.debug(f"Warmup request failed (expected): {e}")

    def _generate_request(
        self, complexity: ComplexityLevel = ComplexityLevel.MODERATE
    ) -> ConsultationRequest:
        """テストリクエスト生成"""

        queries = {
            ComplexityLevel.TRIVIAL: ["変数名を改善", "コメントを追加"],
            ComplexityLevel.SIMPLE: ["関数をリファクタリング", "エラーハンドリングを追加"],
            ComplexityLevel.MODERATE: ["クラス設計を最適化", "パフォーマンスを改善"],
            ComplexityLevel.COMPLEX: ["アーキテクチャを再設計", "マイクロサービスに分割"],
            ComplexityLevel.CRITICAL: ["完全なシステム移行を計画", "分散システムを設計"],
        }

        query = random.choice(queries[complexity])

        return ConsultationRequest(
            query=query,
            context={"project": "benchmark_test", "timestamp": datetime.now().isoformat()},
            analysis_mode=AnalysisMode.DETAILED,
            max_response_time=30.0,
            require_consensus=True,
        )

    async def run_scenario(
        self, scenario: BenchmarkScenario, progress_callback: callable | None = None
    ) -> BenchmarkResult:
        """シナリオ実行"""

        print(f"\n📊 シナリオ実行: {scenario.name}")
        print(f"   並行ユーザー: {scenario.concurrent_users}")
        print(f"   実行時間: {scenario.request_duration_seconds}秒")

        # メトリクス初期化
        latencies: list[float] = []
        errors: list[str] = []
        cache_hits = 0
        cache_misses = 0

        # リソースモニタリング開始
        resource_monitor = ResourceMonitor()
        resource_task = asyncio.create_task(resource_monitor.start_monitoring())

        # 負荷生成
        start_time = time.time()
        end_time = start_time + scenario.request_duration_seconds

        async def user_simulation() -> None:
            """ユーザーシミュレーション"""
            nonlocal cache_hits, cache_misses

            while time.time() < end_time:
                # 複雑度を分布に従って選択
                complexity = self._select_complexity(scenario.complexity_distribution)

                request = self._generate_request(complexity)

                try:
                    # リクエスト実行
                    req_start = time.time()

                    if scenario.cache_enabled:
                        response = await self.optimizer.optimized_consult(request)
                        if response.cached:
                            cache_hits += 1
                        else:
                            cache_misses += 1
                    else:
                        response = await self.consultation_system.consult(request)

                    req_duration = time.time() - req_start
                    latencies.append(req_duration)

                except Exception as e:
                    errors.append(str(e))

                # レート制限
                if scenario.target_rps:
                    await asyncio.sleep(1.0 / scenario.target_rps)
                else:
                    await asyncio.sleep(random.uniform(0.1, 0.5))

        # 並行ユーザー実行
        tasks = [asyncio.create_task(user_simulation()) for _ in range(scenario.concurrent_users)]

        # プログレスバー表示
        with tqdm(total=scenario.request_duration_seconds) as pbar:
            while time.time() < end_time:
                await asyncio.sleep(1)
                pbar.update(1)
                if progress_callback:
                    progress_callback(time.time() - start_time)

        # タスク完了待ち
        await asyncio.gather(*tasks, return_exceptions=True)

        # リソースモニタリング停止
        resource_monitor.stop()
        await resource_task

        # メトリクス計算
        metrics = self._calculate_metrics(
            latencies, errors, cache_hits, cache_misses, resource_monitor, scenario
        )

        result = BenchmarkResult(
            scenario=scenario,
            metrics=metrics,
            raw_latencies=latencies,
            error_details=errors[:10],  # 最初の10エラーのみ保存
        )

        self.results.append(result)
        print(result.summary())

        return result

    def _select_complexity(self, distribution: dict[str, float]) -> ComplexityLevel:
        """複雑度を確率分布から選択"""

        complexities = []
        weights = []

        for name, weight in distribution.items():
            complexities.append(ComplexityLevel[name.upper()])
            weights.append(weight)

        return random.choices(complexities, weights=weights)[0]

    def _calculate_metrics(
        self,
        latencies: list[float],
        errors: list[str],
        cache_hits: int,
        cache_misses: int,
        resource_monitor: "ResourceMonitor",
        scenario: BenchmarkScenario,
    ) -> BenchmarkMetrics:
        """メトリクス計算"""

        if not latencies:
            latencies = [0]

        sorted_latencies = sorted(latencies)

        total_requests = len(latencies) + len(errors)
        duration = scenario.request_duration_seconds

        return BenchmarkMetrics(
            latency_p50=sorted_latencies[len(sorted_latencies) // 2],
            latency_p95=sorted_latencies[int(len(sorted_latencies) * 0.95)],
            latency_p99=sorted_latencies[int(len(sorted_latencies) * 0.99)],
            throughput_rps=len(latencies) / duration if duration > 0 else 0,
            error_rate=len(errors) / max(1, total_requests),
            cpu_usage_avg=resource_monitor.get_avg_cpu(),
            memory_usage_mb=resource_monitor.get_avg_memory_mb(),
            cache_hit_rate=cache_hits / max(1, cache_hits + cache_misses),
            concurrent_requests=scenario.concurrent_users,
            total_requests=total_requests,
            successful_requests=len(latencies),
            failed_requests=len(errors),
        )

    async def run_all_scenarios(self) -> list[BenchmarkResult]:
        """全シナリオ実行"""

        scenarios = self._get_default_scenarios()

        await self.setup()

        try:
            for scenario in scenarios:
                await self.run_scenario(scenario)
                await asyncio.sleep(5)  # シナリオ間のクールダウン
        finally:
            await self.teardown()

        return self.results

    def _get_default_scenarios(self) -> list[BenchmarkScenario]:
        """デフォルトシナリオ取得"""

        return [
            # 軽負荷
            BenchmarkScenario(
                name="軽負荷テスト",
                concurrent_users=5,
                request_duration_seconds=30,
                complexity_distribution={"trivial": 0.3, "simple": 0.5, "moderate": 0.2},
                description="通常運用時の負荷",
            ),
            # 中負荷
            BenchmarkScenario(
                name="中負荷テスト",
                concurrent_users=20,
                request_duration_seconds=60,
                complexity_distribution={"simple": 0.2, "moderate": 0.5, "complex": 0.3},
                description="ピーク時の負荷",
            ),
            # 高負荷
            BenchmarkScenario(
                name="高負荷テスト",
                concurrent_users=50,
                request_duration_seconds=30,
                complexity_distribution={"moderate": 0.3, "complex": 0.5, "critical": 0.2},
                description="最大負荷時",
            ),
            # スパイクテスト
            BenchmarkScenario(
                name="スパイクテスト",
                concurrent_users=100,
                request_duration_seconds=10,
                complexity_distribution={"trivial": 0.7, "simple": 0.3},
                description="瞬間的な高負荷",
            ),
            # キャッシュ無効テスト
            BenchmarkScenario(
                name="キャッシュ無効テスト",
                concurrent_users=10,
                request_duration_seconds=30,
                complexity_distribution={"moderate": 0.5, "complex": 0.5},
                cache_enabled=False,
                description="キャッシュ無効時の性能",
            ),
        ]


# ===========================================
# リソースモニター
# ===========================================


class ResourceMonitor:
    """リソース使用状況モニター"""

    def __init__(self) -> None:
        self.cpu_samples: list[float] = []
        self.memory_samples: list[float] = []
        self.monitoring = False
        self.process = psutil.Process()

    async def start_monitoring(self) -> None:
        """モニタリング開始"""
        self.monitoring = True

        while self.monitoring:
            # CPU使用率
            cpu_percent = self.process.cpu_percent()
            self.cpu_samples.append(cpu_percent)

            # メモリ使用量
            memory_info = self.process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            self.memory_samples.append(memory_mb)

            await asyncio.sleep(0.5)

    def stop(self) -> None:
        """モニタリング停止"""
        self.monitoring = False

    def get_avg_cpu(self) -> float:
        """平均CPU使用率"""
        return statistics.mean(self.cpu_samples) if self.cpu_samples else 0

    def get_avg_memory_mb(self) -> float:
        """平均メモリ使用量(MB)"""
        return statistics.mean(self.memory_samples) if self.memory_samples else 0


# ===========================================
# レポート生成
# ===========================================


class BenchmarkReporter:
    """ベンチマークレポート生成"""

    def __init__(self, results: list[BenchmarkResult]) -> None:
        self.results = results
        self.output_dir = Path("benchmark_reports")
        self.output_dir.mkdir(exist_ok=True)

    def generate_report(self) -> None:
        """総合レポート生成"""

        # HTMLレポート
        self._generate_html_report()

        # グラフ生成
        self._generate_charts()

        # JSON出力
        self._save_json_results()

        # マークダウンサマリー
        self._generate_markdown_summary()

    def _generate_html_report(self) -> None:
        """HTMLレポート生成"""

        html = """
<!DOCTYPE html>
<html>
<head>
    <title>協議システム ベンチマークレポート</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        h1 { color: #333; }
        table { border-collapse: collapse; width: 100%; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #4CAF50; color: white; }
        tr:nth-child(even) { background-color: #f2f2f2; }
        .metric { font-weight: bold; }
        .good { color: green; }
        .warning { color: orange; }
        .bad { color: red; }
    </style>
</head>
<body>
    <h1>🚀 協議システム パフォーマンスベンチマーク</h1>
    <p>実行日時: {timestamp}</p>

    <h2>📊 結果サマリー</h2>
    <table>
        <tr>
            <th>シナリオ</th>
            <th>並行ユーザー</th>
            <th>スループット (RPS)</th>
            <th>P95レイテンシ (秒)</th>
            <th>エラー率</th>
            <th>CPU使用率</th>
            <th>メモリ (MB)</th>
        </tr>
        {rows}
    </table>

    <h2>🎯 パフォーマンス目標との比較</h2>
    {performance_goals}

    <h2>💡 推奨事項</h2>
    {recommendations}
</body>
</html>
        """

        # テーブル行生成
        rows = []
        for result in self.results:
            m = result.metrics

            # パフォーマンス評価
            rps_class = self._get_performance_class(m.throughput_rps, 50, 20)
            latency_class = self._get_performance_class(m.latency_p95, 1, 3, reverse=True)
            error_class = self._get_performance_class(m.error_rate, 0.01, 0.05, reverse=True)

            row = f"""
        <tr>
            <td>{result.scenario.name}</td>
            <td>{m.concurrent_requests}</td>
            <td class="{rps_class}">{m.throughput_rps:.1f}</td>
            <td class="{latency_class}">{m.latency_p95:.3f}</td>
            <td class="{error_class}">{m.error_rate:.2%}</td>
            <td>{m.cpu_usage_avg:.1f}%</td>
            <td>{m.memory_usage_mb:.1f}</td>
        </tr>
            """
            rows.append(row)

        # パフォーマンス目標
        goals = self._check_performance_goals()

        # 推奨事項
        recommendations = self._generate_recommendations()

        # HTML生成
        final_html = html.format(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            rows="".join(rows),
            performance_goals=goals,
            recommendations=recommendations,
        )

        # ファイル保存
        output_path = self.output_dir / f"benchmark_{datetime.now():%Y%m%d_%H%M%S}.html"
        output_path.write_text(final_html)
        print(f"📄 HTMLレポート生成: {output_path}")

    def _get_performance_class(
        self, value: float, good_threshold: float, bad_threshold: float, reverse: bool = False
    ) -> str:
        """パフォーマンスクラス判定"""

        if reverse:
            if value <= good_threshold:
                return "good"
            elif value <= bad_threshold:
                return "warning"
            else:
                return "bad"
        elif value >= good_threshold:
            return "good"
        elif value >= bad_threshold:
            return "warning"
        else:
            return "bad"

    def _check_performance_goals(self) -> str:
        """パフォーマンス目標チェック"""

        goals = [
            ("P95レイテンシ < 2秒", all(r.metrics.latency_p95 < 2 for r in self.results)),
            ("スループット > 30 RPS", any(r.metrics.throughput_rps > 30 for r in self.results)),
            ("エラー率 < 1%", all(r.metrics.error_rate < 0.01 for r in self.results)),
            ("キャッシュヒット率 > 60%", any(r.metrics.cache_hit_rate > 0.6 for r in self.results)),
        ]

        html = "<ul>"
        for goal, achieved in goals:
            status = "✅" if achieved else "❌"
            html += f"<li>{status} {goal}</li>"
        html += "</ul>"

        return html

    def _generate_recommendations(self) -> str:
        """推奨事項生成"""

        recommendations = []

        # 高レイテンシチェック
        high_latency = [r for r in self.results if r.metrics.latency_p95 > 3]
        if high_latency:
            recommendations.append(
                "⚠️ 高レイテンシ検出: 並列処理の強化やキャッシュ戦略の見直しを推奨"
            )

        # 低スループットチェック
        low_throughput = [r for r in self.results if r.metrics.throughput_rps < 20]
        if low_throughput:
            recommendations.append(
                "⚠️ 低スループット: コネクションプーリングやバッチ処理の導入を検討"
            )

        # メモリ使用量チェック
        high_memory = [r for r in self.results if r.metrics.memory_usage_mb > 500]
        if high_memory:
            recommendations.append(
                "⚠️ 高メモリ使用: メモリリークの確認とキャッシュサイズの調整を推奨"
            )

        if not recommendations:
            recommendations.append("✅ すべてのパフォーマンス指標が正常範囲内です")

        return "<ul>" + "".join(f"<li>{r}</li>" for r in recommendations) + "</ul>"

    def _generate_charts(self) -> None:
        """グラフ生成"""

        # セットアップ
        sns.set_theme(style="whitegrid")
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        fig.suptitle("協議システム パフォーマンスベンチマーク", fontsize=16)

        # データ準備
        scenarios = [r.scenario.name for r in self.results]

        # 1. スループット
        throughputs = [r.metrics.throughput_rps for r in self.results]
        axes[0, 0].bar(scenarios, throughputs)
        axes[0, 0].set_title("スループット (RPS)")
        axes[0, 0].set_ylabel("Requests/Second")
        axes[0, 0].tick_params(axis="x", rotation=45)

        # 2. レイテンシ分布
        latencies = []
        labels = []
        for r in self.results:
            if r.raw_latencies:
                latencies.extend(r.raw_latencies[:100])  # 最初の100件
                labels.extend([r.scenario.name] * min(100, len(r.raw_latencies)))

        if latencies:
            df = pd.DataFrame({"Latency": latencies, "Scenario": labels})
            sns.boxplot(data=df, x="Scenario", y="Latency", ax=axes[0, 1])
            axes[0, 1].set_title("レイテンシ分布")
            axes[0, 1].set_ylabel("Seconds")
            axes[0, 1].tick_params(axis="x", rotation=45)

        # 3. エラー率
        error_rates = [r.metrics.error_rate * 100 for r in self.results]
        axes[0, 2].bar(scenarios, error_rates, color="red", alpha=0.7)
        axes[0, 2].set_title("エラー率 (%)")
        axes[0, 2].set_ylabel("Error Rate %")
        axes[0, 2].tick_params(axis="x", rotation=45)

        # 4. CPU使用率
        cpu_usage = [r.metrics.cpu_usage_avg for r in self.results]
        axes[1, 0].bar(scenarios, cpu_usage, color="green", alpha=0.7)
        axes[1, 0].set_title("CPU使用率 (%)")
        axes[1, 0].set_ylabel("CPU %")
        axes[1, 0].tick_params(axis="x", rotation=45)

        # 5. メモリ使用量
        memory_usage = [r.metrics.memory_usage_mb for r in self.results]
        axes[1, 1].bar(scenarios, memory_usage, color="blue", alpha=0.7)
        axes[1, 1].set_title("メモリ使用量 (MB)")
        axes[1, 1].set_ylabel("Memory (MB)")
        axes[1, 1].tick_params(axis="x", rotation=45)

        # 6. キャッシュヒット率
        cache_rates = [r.metrics.cache_hit_rate * 100 for r in self.results]
        axes[1, 2].bar(scenarios, cache_rates, color="orange", alpha=0.7)
        axes[1, 2].set_title("キャッシュヒット率 (%)")
        axes[1, 2].set_ylabel("Cache Hit Rate %")
        axes[1, 2].tick_params(axis="x", rotation=45)

        # レイアウト調整
        plt.tight_layout()

        # 保存
        output_path = self.output_dir / f"benchmark_charts_{datetime.now():%Y%m%d_%H%M%S}.png"
        plt.savefig(output_path, dpi=150)
        plt.close()
        print(f"📈 チャート生成: {output_path}")

    def _save_json_results(self) -> None:
        """JSON形式で結果保存"""

        data = {"timestamp": datetime.now().isoformat(), "results": []}

        for result in self.results:
            data["results"].append(
                {
                    "scenario": {
                        "name": result.scenario.name,
                        "concurrent_users": result.scenario.concurrent_users,
                        "duration": result.scenario.request_duration_seconds,
                        "complexity_distribution": result.scenario.complexity_distribution,
                    },
                    "metrics": result.metrics.to_dict(),
                    "timestamp": result.timestamp.isoformat(),
                }
            )

        output_path = self.output_dir / f"benchmark_{datetime.now():%Y%m%d_%H%M%S}.json"
        output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
        print(f"📋 JSON結果保存: {output_path}")

    def _generate_markdown_summary(self) -> None:
        """マークダウンサマリー生成"""

        md = """# 協議システム ベンチマーク結果

## 実行日時
{timestamp}

## 結果サマリー

| シナリオ | ユーザー数 | RPS | P95 (秒) | エラー率 | CPU | メモリ |
|---------|-----------|-----|---------|---------|-----|-------|
{table_rows}

## パフォーマンス評価

### 🎯 達成項目
{achievements}

### ⚠️ 改善推奨項目
{improvements}

## 最適化提案

{optimization_suggestions}

## 次のステップ

1. ボトルネック詳細分析
2. 最適化実装
3. 再ベンチマーク実行
        """

        # テーブル行
        table_rows = []
        for r in self.results:
            m = r.metrics
            row = f"| {r.scenario.name} | {m.concurrent_requests} | {m.throughput_rps:.1f} | {m.latency_p95:.3f} | {m.error_rate:.1%} | {m.cpu_usage_avg:.0f}% | {m.memory_usage_mb:.0f}MB |"
            table_rows.append(row)

        # 達成項目
        achievements = []
        for r in self.results:
            if r.metrics.latency_p95 < 2:
                achievements.append(f"- {r.scenario.name}: P95レイテンシ目標達成")
            if r.metrics.error_rate < 0.01:
                achievements.append(f"- {r.scenario.name}: エラー率目標達成")

        # 改善項目
        improvements = []
        for r in self.results:
            if r.metrics.latency_p95 > 3:
                improvements.append(f"- {r.scenario.name}: レイテンシ削減が必要")
            if r.metrics.throughput_rps < 20:
                improvements.append(f"- {r.scenario.name}: スループット向上が必要")

        # 最適化提案
        suggestions = self._generate_optimization_suggestions()

        # マークダウン生成
        final_md = md.format(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            table_rows="\n".join(table_rows),
            achievements="\n".join(achievements) or "- なし",
            improvements="\n".join(improvements) or "- なし",
            optimization_suggestions=suggestions,
        )

        output_path = self.output_dir / f"benchmark_summary_{datetime.now():%Y%m%d_%H%M%S}.md"
        output_path.write_text(final_md)
        print(f"📝 サマリー生成: {output_path}")

    def _generate_optimization_suggestions(self) -> str:
        """最適化提案生成"""

        suggestions = []

        # 分析
        avg_latency = statistics.mean([r.metrics.latency_p95 for r in self.results])
        avg_throughput = statistics.mean([r.metrics.throughput_rps for r in self.results])
        max_memory = max([r.metrics.memory_usage_mb for r in self.results])

        if avg_latency > 2:
            suggestions.append("""
### レイテンシ最適化
- **並列処理の強化**: Claude/Codex処理の並列度を上げる
- **キャッシュ戦略**: より積極的なキャッシュ利用
- **バッチ処理**: 複数リクエストのバッチ化
            """)

        if avg_throughput < 30:
            suggestions.append("""
### スループット最適化
- **コネクションプーリング**: DB/API接続の再利用
- **非同期処理**: I/O待機時間の削減
- **水平スケーリング**: インスタンス数の増加
            """)

        if max_memory > 500:
            suggestions.append("""
### メモリ最適化
- **キャッシュサイズ調整**: 適切な上限設定
- **オブジェクトプーリング**: 再利用可能オブジェクトのプール化
- **ガベージコレクション**: GC設定の最適化
            """)

        return "\n".join(suggestions) if suggestions else "現時点で特に大きな最適化は不要です。"


# ===========================================
# メイン実行
# ===========================================


async def main() -> None:
    """ベンチマーク実行"""

    print("""
╔══════════════════════════════════════════╗
║  協議システム パフォーマンスベンチマーク  ║
╚══════════════════════════════════════════╝
    """)

    runner = BenchmarkRunner()

    try:
        # ベンチマーク実行
        results = await runner.run_all_scenarios()

        # レポート生成
        reporter = BenchmarkReporter(results)
        reporter.generate_report()

        print("""
✅ ベンチマーク完了！

📊 生成されたレポート:
- HTMLレポート: benchmark_reports/benchmark_*.html
- パフォーマンスチャート: benchmark_reports/benchmark_charts_*.png
- JSON結果: benchmark_reports/benchmark_*.json
- サマリー: benchmark_reports/benchmark_summary_*.md
        """)

    except Exception as e:
        print(f"❌ ベンチマーク実行エラー: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
