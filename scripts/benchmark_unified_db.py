#!/usr/bin/env python3
"""
UnifiedFailureDatabase Performance Benchmark

UnifiedFailureDatabaseのパフォーマンスを測定し、最適化ポイントを特定するベンチマークツール。

測定項目:
- 書き込み性能（record_failure）
- クエリ性能（query_failures）
- 大量データでのスケーラビリティ
- アダプター経由の性能
- メモリ使用量

使用方法:
    # 基本ベンチマーク
    python scripts/benchmark_unified_db.py

    # データ量を指定
    python scripts/benchmark_unified_db.py --records 10000

    # 詳細モード
    python scripts/benchmark_unified_db.py --verbose

    # レポートをファイルに保存
    python scripts/benchmark_unified_db.py --output benchmark_report.md
"""

import argparse
import shutil
import statistics
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import psutil

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.unified_systems import (
    FailureSeverity,
    SourceSystem,
    create_kairos_adapter,
    create_pdca_adapter,
    create_rca_adapter,
    get_database,
)


class BenchmarkResult:
    """ベンチマーク結果"""

    def __init__(self, name: str) -> None:
        self.name = name
        self.times: list[float] = []
        self.memory_before = 0
        self.memory_after = 0
        self.errors = 0

    def add_time(self, elapsed: float) -> None:
        """実行時間を記録"""
        self.times.append(elapsed)

    def set_memory(self, before: int, after: int) -> None:
        """メモリ使用量を記録"""
        self.memory_before = before
        self.memory_after = after

    def avg_time(self) -> float:
        """平均実行時間（秒）"""
        return statistics.mean(self.times) if self.times else 0

    def median_time(self) -> float:
        """中央値実行時間（秒）"""
        return statistics.median(self.times) if self.times else 0

    def min_time(self) -> float:
        """最小実行時間（秒）"""
        return min(self.times) if self.times else 0

    def max_time(self) -> float:
        """最大実行時間（秒）"""
        return max(self.times) if self.times else 0

    def throughput(self) -> float:
        """スループット（件/秒）"""
        return len(self.times) / sum(self.times) if self.times else 0

    def memory_delta_mb(self) -> float:
        """メモリ増加量（MB）"""
        return (self.memory_after - self.memory_before) / 1024 / 1024

    def __str__(self) -> str:
        lines = [
            f"## {self.name}",
            f"- 実行回数: {len(self.times)}",
            f"- 平均時間: {self.avg_time()*1000:.2f} ms",
            f"- 中央値: {self.median_time()*1000:.2f} ms",
            f"- 最小/最大: {self.min_time()*1000:.2f} / {self.max_time()*1000:.2f} ms",
            f"- スループット: {self.throughput():.2f} ops/sec",
            f"- メモリ増加: {self.memory_delta_mb():.2f} MB",
        ]
        if self.errors > 0:
            lines.append(f"- ⚠️ エラー: {self.errors}件")
        return "\n".join(lines)


class UnifiedDBBenchmark:
    """UnifiedFailureDatabase ベンチマークツール"""

    def __init__(self, num_records: int = 1000, verbose: bool = False) -> None:
        """
        初期化

        Args:
            num_records: テストレコード数
            verbose: 詳細ログ出力
        """
        self.num_records = num_records
        self.verbose = verbose
        self.results: dict[str, BenchmarkResult] = {}

        # 一時ディレクトリ
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = Path(self.temp_dir) / ".unified_db"

        # データベース初期化
        self.database = get_database(str(self.db_path))

        # アダプター初期化
        self.kairos_adapter = create_kairos_adapter(self.database)
        self.rca_adapter = create_rca_adapter(self.database)
        self.pdca_adapter = create_pdca_adapter(self.database)

        print("=" * 70)
        print("🚀 UnifiedFailureDatabase Performance Benchmark")
        print("=" * 70)
        print(f"テストレコード数: {num_records:,}")
        print(f"一時ディレクトリ: {self.temp_dir}")
        print(f"詳細モード: {'有効' if verbose else '無効'}")
        print()

    def cleanup(self) -> None:
        """一時ディレクトリのクリーンアップ"""
        if Path(self.temp_dir).exists():
            shutil.rmtree(self.temp_dir)

        # シングルトンリセット
        from src.unified_systems import failure_database
        failure_database._database = None

    def get_memory_usage(self) -> int:
        """現在のメモリ使用量（bytes）"""
        process = psutil.Process()
        return process.memory_info().rss

    def benchmark(self, name: str, func: Callable, iterations: int | None = None) -> None:
        """
        ベンチマーク実行

        Args:
            name: ベンチマーク名
            func: 測定する関数
            iterations: 反復回数（Noneの場合はnum_records）
        """
        if iterations is None:
            iterations = self.num_records

        result = BenchmarkResult(name)
        result.memory_before = self.get_memory_usage()

        print(f"⏱️  {name} ({iterations:,}回)...", end="", flush=True)

        for i in range(iterations):
            try:
                start = time.time()
                func(i)
                elapsed = time.time() - start
                result.add_time(elapsed)

                if self.verbose and (i + 1) % 100 == 0:
                    print(f"\n  進捗: {i+1}/{iterations}", end="", flush=True)

            except Exception as e:
                result.errors += 1
                if self.verbose:
                    print(f"\n  エラー #{result.errors}: {e}", end="", flush=True)

        result.memory_after = self.get_memory_usage()
        self.results[name] = result

        print(f" 完了 ({result.avg_time()*1000:.2f} ms avg)")

    def benchmark_write_performance(self) -> None:
        """書き込み性能ベンチマーク"""
        print("\n📝 書き込み性能テスト")
        print("-" * 70)

        def write_failure(i) -> None:
            self.database.record_failure(
                source_system=SourceSystem.KAIROS,
                failure_type=f"test_failure_{i % 10}",
                description=f"Test failure #{i}",
                severity=FailureSeverity.MEDIUM,
                context={"iteration": i, "test": True},
                tags=[f"tag_{i % 5}", "benchmark"],
            )

        self.benchmark("Direct Write (record_failure)", write_failure)

    def benchmark_adapter_performance(self) -> None:
        """アダプター経由の書き込み性能"""
        print("\n🔄 アダプター性能テスト")
        print("-" * 70)

        # KAIROS adapter
        def write_via_kairos(i) -> None:
            self.kairos_adapter.record_failure({
                "task_id": f"task_{i}",
                "task_description": f"Task {i}",
                "failure_type": "test_error",
                "error_details": f"Error #{i}",
                "context": {"iteration": i},
                "timestamp": datetime.now().isoformat(),
                "resolved": False,
            })

        # RCA adapter
        def write_via_rca(i) -> None:
            self.rca_adapter.record_startup_issue(
                issue_type="test_issue",
                service_name=f"service_{i % 3}",
                description=f"Issue #{i}",
                severity="WARNING",
                metadata={"iteration": i},
            )

        # PDCA adapter
        def write_via_pdca(i) -> None:
            self.pdca_adapter.record_rule_violation(
                rule_violated=f"RULE_{i % 10:03d}",
                pattern="test_pattern",
                description=f"Violation #{i}",
                severity="medium",
                context={"iteration": i},
            )

        # 各アダプターを1/3のデータ量でテスト
        iterations = self.num_records // 3
        self.benchmark("KAIROS Adapter", write_via_kairos, iterations)
        self.benchmark("RCA Adapter", write_via_rca, iterations)
        self.benchmark("PDCA Adapter", write_via_pdca, iterations)

    def benchmark_query_performance(self) -> None:
        """クエリ性能ベンチマーク"""
        print("\n🔍 クエリ性能テスト")
        print("-" * 70)

        # まずデータを準備（既に書き込みテストで作成済み）
        total_records = len(self.database.query_failures())
        print(f"  データベース内のレコード数: {total_records:,}")

        # 各種クエリをテスト
        queries = {
            "全件取得 (query_failures)": lambda i: self.database.query_failures(),
            "ソース別 (source=KAIROS)": lambda i: self.database.query_failures(source=SourceSystem.KAIROS),
            "タイプ別 (failure_type)": lambda i: self.database.query_failures(failure_type="test_failure_0"),
            "重要度別 (severity=HIGH)": lambda i: self.database.query_failures(severity=FailureSeverity.HIGH),
            "タグ検索 (tags=['tag_0'])": lambda i: self.database.query_failures(tags=["tag_0"]),
            "日付範囲 (last 1 day)": lambda i: self.database.query_failures(
                start_time=datetime.now() - timedelta(days=1)
            ),
            "制限付き (limit=100)": lambda i: self.database.query_failures(limit=100),
        }

        # 各クエリを少ない回数で測定
        for name, query_func in queries.items():
            self.benchmark(f"Query: {name}", query_func, iterations=10)

    def benchmark_scalability(self) -> None:
        """スケーラビリティテスト"""
        print("\n📊 スケーラビリティテスト")
        print("-" * 70)

        # 異なるデータ量でのクエリ性能を測定
        data_sizes = [100, 500, 1000, 5000]

        for size in data_sizes:
            if size > len(self.database.query_failures()):
                # 不足分を追加
                needed = size - len(self.database.query_failures())
                print(f"  {needed}件のレコードを追加中...")
                for i in range(needed):
                    self.database.record_failure(
                        source_system=SourceSystem.KAIROS,
                        failure_type="scalability_test",
                        description=f"Scalability test #{i}",
                        severity=FailureSeverity.LOW,
                    )

            # クエリ性能測定
            def query_all(i) -> None:
                self.database.query_failures()

            self.benchmark(f"Scalability: {size} records", query_all, iterations=5)

    def benchmark_concurrent_access(self) -> None:
        """並行アクセステスト"""
        print("\n🔀 並行アクセステスト")
        print("-" * 70)

        # 読み書き混在のシミュレーション
        def mixed_operations(i) -> None:
            if i % 2 == 0:
                # 書き込み
                self.database.record_failure(
                    source_system=SourceSystem.RCA_KAIZEN,
                    failure_type="concurrent_test",
                    description=f"Concurrent write #{i}",
                    severity=FailureSeverity.MEDIUM,
                )
            else:
                # 読み込み
                self.database.query_failures(limit=10)

        self.benchmark("Mixed Read/Write", mixed_operations, iterations=100)

    def generate_report(self) -> str:
        """ベンチマークレポート生成"""
        lines = [
            "=" * 70,
            "# UnifiedFailureDatabase Performance Benchmark Report",
            "=" * 70,
            f"実行時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"テストレコード数: {self.num_records:,}",
            f"データベースパス: {self.db_path}",
            "",
            "## 📊 ベンチマーク結果",
            "",
        ]

        # カテゴリ別に結果を整理
        categories = {
            "書き込み性能": ["Direct Write"],
            "アダプター性能": ["KAIROS Adapter", "RCA Adapter", "PDCA Adapter"],
            "クエリ性能": [k for k in self.results.keys() if k.startswith("Query:")],
            "スケーラビリティ": [k for k in self.results.keys() if k.startswith("Scalability:")],
            "並行アクセス": ["Mixed Read/Write"],
        }

        for category, result_names in categories.items():
            matching_results = [
                result for name, result in self.results.items()
                if any(pattern in name for pattern in result_names)
            ]

            if matching_results:
                lines.append(f"### {category}")
                lines.append("")
                for result in matching_results:
                    lines.append(str(result))
                    lines.append("")

        # 総合統計
        total_operations = sum(len(r.times) for r in self.results.values())
        total_time = sum(sum(r.times) for r in self.results.values())
        total_errors = sum(r.errors for r in self.results.values())
        total_memory = sum(r.memory_delta_mb() for r in self.results.values())

        lines.extend([
            "## 📈 総合統計",
            "",
            f"- 総操作数: {total_operations:,}",
            f"- 総実行時間: {total_time:.2f} 秒",
            f"- 総スループット: {total_operations/total_time:.2f} ops/sec",
            f"- 総メモリ増加: {total_memory:.2f} MB",
            f"- エラー数: {total_errors}",
            "",
        ])

        # 最適化提案
        lines.extend([
            "## 💡 最適化提案",
            "",
        ])

        # 書き込み性能の評価
        write_result = self.results.get("Direct Write (record_failure)")
        if write_result and write_result.throughput() < 1000:
            lines.append("⚠️ **書き込み性能**: 1000 ops/sec未満です。バッチ書き込みAPIの実装を検討してください。")

        # クエリ性能の評価
        query_results = [r for n, r in self.results.items() if "Query:" in n]
        if query_results:
            avg_query_time = statistics.mean([r.avg_time() for r in query_results])
            if avg_query_time > 0.1:  # 100ms以上
                lines.append("⚠️ **クエリ性能**: 平均100ms以上です。インデックスの追加を検討してください。")

        # メモリ使用量の評価
        if total_memory > 100:  # 100MB以上
            lines.append("⚠️ **メモリ使用量**: 100MB以上増加しています。メモリ効率の改善を検討してください。")

        # エラー発生の評価
        if total_errors > 0:
            lines.append(f"⚠️ **エラー**: {total_errors}件のエラーが発生しました。エラーハンドリングを確認してください。")

        # 良好な場合
        if (write_result and write_result.throughput() >= 1000 and
            avg_query_time <= 0.1 and
            total_memory <= 100 and
            total_errors == 0):
            lines.append("✅ **パフォーマンス良好**: 現在の実装で十分な性能が出ています。")

        lines.append("")
        lines.append("=" * 70)

        return "\n".join(lines)

    def run_all_benchmarks(self) -> None:
        """全ベンチマークを実行"""
        try:
            self.benchmark_write_performance()
            self.benchmark_adapter_performance()
            self.benchmark_query_performance()
            self.benchmark_scalability()
            self.benchmark_concurrent_access()

            print("\n" + "=" * 70)
            print("✅ 全ベンチマーク完了")
            print("=" * 70)

        finally:
            self.cleanup()


def main() -> None:
    """メイン実行"""
    parser = argparse.ArgumentParser(
        description="UnifiedFailureDatabase Performance Benchmark",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        '--records',
        type=int,
        default=1000,
        help='テストレコード数 (デフォルト: 1000)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='詳細ログ出力'
    )

    parser.add_argument(
        '--output',
        type=str,
        help='レポートを保存するファイル名'
    )

    args = parser.parse_args()

    # ベンチマーク実行
    benchmark = UnifiedDBBenchmark(
        num_records=args.records,
        verbose=args.verbose,
    )

    benchmark.run_all_benchmarks()

    # レポート生成
    report = benchmark.generate_report()
    print("\n" + report)

    # ファイルに保存
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n📄 レポートを保存しました: {args.output}")


if __name__ == "__main__":
    main()
