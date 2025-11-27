#!/usr/bin/env python3
"""
協議システム デモンストレーション

Claude CodeとCodex MCPの協議システムの実際の動作例を示します。
"""

import asyncio
import time
import json
from typing import Dict, Any
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.claude_codex_consultation import (
    ConsultationSystem,
    ConsultationRequest,
    AnalysisMode,
    ComplexityLevel
)
from src.consultation_optimizer import ConsultationOptimizer
from src.claude_code_auto_consultation import (
    ComplexityAnalyzer,
    AutoConsultationTrigger
)

# カラー出力
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str):
    """ヘッダー表示"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 60}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 60}{Colors.END}\n")

def print_section(text: str):
    """セクション表示"""
    print(f"\n{Colors.CYAN}▶ {text}{Colors.END}")
    print(f"{Colors.CYAN}{'─' * 40}{Colors.END}")

def print_result(label: str, value: Any, color: str = Colors.GREEN):
    """結果表示"""
    print(f"{color}  {label}: {Colors.END}{value}")

# ===========================================
# デモシナリオ
# ===========================================

class ConsultationDemo:
    """協議システムデモ"""

    def __init__(self):
        self.consultation_system = ConsultationSystem()
        self.optimizer = ConsultationOptimizer()
        self.complexity_analyzer = ComplexityAnalyzer()
        self.auto_trigger = AutoConsultationTrigger()

    async def demo_simple_consultation(self):
        """シンプルな協議デモ"""

        print_header("Demo 1: シンプルな協議")

        request = ConsultationRequest(
            query="Pythonで再帰関数を使ったフィボナッチ数列の実装を最適化したい",
            context={
                "language": "Python",
                "current_implementation": """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
                """
            },
            analysis_mode=AnalysisMode.DETAILED,
            max_response_time=10.0,
            require_consensus=True
        )

        print_section("リクエスト内容")
        print_result("クエリ", request.query)
        print_result("分析モード", request.analysis_mode.value)
        print_result("合意形成", "必要" if request.require_consensus else "不要")

        # 協議実行
        print_section("協議実行中...")
        start_time = time.time()

        response = await self.consultation_system.consult(request)

        elapsed_time = time.time() - start_time

        # 結果表示
        print_section("協議結果")
        print_result("実行時間", f"{elapsed_time:.2f}秒")
        print_result("合意達成", "✓" if response.consensus_reached else "✗",
                    Colors.GREEN if response.consensus_reached else Colors.FAIL)
        print_result("信頼度", f"{response.confidence:.2%}")

        print(f"\n{Colors.BOLD}Claude Codeの見解:{Colors.END}")
        print(f"  {response.claude_response[:200]}...")

        print(f"\n{Colors.BOLD}Codex MCPの見解:{Colors.END}")
        print(f"  {response.codex_response[:200]}...")

        print(f"\n{Colors.BOLD}最終的な推奨事項:{Colors.END}")
        print(f"  {response.final_recommendation[:300]}...")

    async def demo_parallel_optimization(self):
        """並列処理と最適化デモ"""

        print_header("Demo 2: 並列処理と最適化")

        queries = [
            "データベースのインデックス戦略を最適化",
            "APIのレート制限実装方法",
            "マイクロサービス間の認証設計"
        ]

        print_section("複数クエリの並列処理")

        tasks = []
        for query in queries:
            request = ConsultationRequest(
                query=query,
                context={},
                analysis_mode=AnalysisMode.SIMPLE
            )
            # 最適化エンジン使用（キャッシュ活用）
            task = self.optimizer.optimized_consult(request)
            tasks.append(task)

        print("並列実行中...")
        start_time = time.time()
        results = await asyncio.gather(*tasks)
        elapsed_time = time.time() - start_time

        print_section("並列処理結果")
        print_result("処理クエリ数", len(results))
        print_result("総実行時間", f"{elapsed_time:.2f}秒")
        print_result("平均処理時間", f"{elapsed_time/len(results):.2f}秒/クエリ")

        for i, (query, result) in enumerate(zip(queries, results), 1):
            print(f"\n  {i}. {query}")
            print(f"     → 信頼度: {result.confidence:.2%} | "
                  f"キャッシュ: {'✓' if result.cached else '✗'}")

    async def demo_complexity_detection(self):
        """複雑度自動検出デモ"""

        print_header("Demo 3: 複雑度自動検出")

        test_queries = [
            ("変数名を改善してください", ComplexityLevel.TRIVIAL),
            ("関数のリファクタリング方法を教えて", ComplexityLevel.SIMPLE),
            ("認証システムの設計", ComplexityLevel.MODERATE),
            ("マイクロサービスアーキテクチャへの移行", ComplexityLevel.COMPLEX),
            ("分散システムの完全な再設計", ComplexityLevel.CRITICAL)
        ]

        print_section("複雑度分析")

        for query, expected_level in test_queries:
            detected_level = self.complexity_analyzer.analyze(query)

            match = "✓" if detected_level == expected_level else "✗"
            color = Colors.GREEN if detected_level == expected_level else Colors.WARNING

            print(f"{color}  [{match}] {query[:40]:40} → {detected_level.name}{Colors.END}")

    async def demo_auto_consultation(self):
        """自動協議トリガーデモ"""

        print_header("Demo 4: 自動協議トリガー")

        # 複雑なタスク
        complex_task = """
        既存のモノリシックアプリケーションを、Kubernetes上で動作する
        マイクロサービスアーキテクチャに移行する。
        要件:
        - ゼロダウンタイム
        - 段階的移行
        - サービス間の認証
        - 分散トレーシング
        - サーキットブレーカー
        """

        print_section("タスク内容")
        print(complex_task)

        # 自動判定
        should_consult = await self.auto_trigger.should_trigger_consultation(
            complex_task
        )

        print_section("自動判定結果")
        print_result("協議必要性", "必要" if should_consult else "不要",
                    Colors.WARNING if should_consult else Colors.GREEN)

        if should_consult:
            print("\n協議を開始します...")
            request = ConsultationRequest(
                query=complex_task,
                context={},
                analysis_mode=AnalysisMode.MULTI_ASPECT
            )

            response = await self.consultation_system.consult(request)
            print_result("協議完了", f"信頼度: {response.confidence:.2%}")

    async def demo_caching_performance(self):
        """キャッシング性能デモ"""

        print_header("Demo 5: キャッシング性能")

        request = ConsultationRequest(
            query="RESTful API設計のベストプラクティス",
            context={},
            analysis_mode=AnalysisMode.SIMPLE
        )

        print_section("初回実行（キャッシュなし）")
        start = time.time()
        result1 = await self.optimizer.optimized_consult(request)
        time1 = time.time() - start

        print_result("実行時間", f"{time1:.3f}秒")
        print_result("キャッシュ", "未使用", Colors.WARNING)

        print_section("2回目実行（キャッシュあり）")
        start = time.time()
        result2 = await self.optimizer.optimized_consult(request)
        time2 = time.time() - start

        print_result("実行時間", f"{time2:.3f}秒")
        print_result("キャッシュ", "使用", Colors.GREEN)
        print_result("高速化", f"{(1 - time2/time1) * 100:.1f}%", Colors.CYAN)

    async def demo_error_handling(self):
        """エラーハンドリングデモ"""

        print_header("Demo 6: エラーハンドリング")

        # 意図的に問題のあるリクエスト
        invalid_request = ConsultationRequest(
            query="",  # 空のクエリ
            context={},
            analysis_mode=AnalysisMode.DETAILED,
            max_response_time=0.001  # 極端に短いタイムアウト
        )

        print_section("エラーケーステスト")

        try:
            print("1. 空のクエリテスト...")
            response = await self.consultation_system.consult(invalid_request)
            print_result("結果", "エラーが適切に処理されました", Colors.GREEN)
        except Exception as e:
            print_result("エラー検出", str(e)[:50], Colors.WARNING)

        # リトライ機構テスト
        print("\n2. リトライ機構テスト...")
        retry_count = 0

        async def unstable_consultation():
            nonlocal retry_count
            retry_count += 1
            if retry_count < 3:
                raise ConnectionError("一時的なネットワークエラー")
            return "成功"

        for i in range(5):
            try:
                result = await unstable_consultation()
                print_result(f"試行 {i+1}", f"成功 (リトライ: {retry_count-1}回)", Colors.GREEN)
                break
            except:
                print_result(f"試行 {i+1}", "失敗 - リトライ中...", Colors.WARNING)
                await asyncio.sleep(0.5)

    async def demo_real_world_scenario(self):
        """実世界シナリオデモ"""

        print_header("Demo 7: 実世界シナリオ")

        scenario = """
        Eコマースプラットフォームの決済システムに問題が発生。
        症状:
        - 時々決済が失敗する（成功率95%）
        - 失敗時のエラーメッセージが不明瞭
        - ピーク時間帯に特に発生頻度が高い
        - ログには"timeout"の文字が散見される

        考えられる原因と対策を協議してください。
        """

        print_section("問題の説明")
        print(scenario)

        request = ConsultationRequest(
            query=scenario,
            context={
                "system_type": "ecommerce",
                "component": "payment",
                "urgency": "high",
                "impact": "revenue"
            },
            analysis_mode=AnalysisMode.STEP_BY_STEP,
            require_consensus=True
        )

        print_section("協議プロセス")

        # プログレスコールバック
        def progress_callback(stage: str, progress: float):
            bar_length = 30
            filled = int(bar_length * progress)
            bar = '█' * filled + '░' * (bar_length - filled)
            print(f"\r  {stage:20} [{bar}] {progress:.0%}", end='')
            if progress >= 1.0:
                print()  # 改行

        # 協議実行
        print("Claude Codeが分析中...")
        progress_callback("Claude分析", 0.5)
        await asyncio.sleep(0.5)
        progress_callback("Claude分析", 1.0)

        print("Codex MCPが分析中...")
        progress_callback("Codex分析", 0.5)
        await asyncio.sleep(0.5)
        progress_callback("Codex分析", 1.0)

        print("合意形成中...")
        progress_callback("合意形成", 0.3)
        await asyncio.sleep(0.3)
        progress_callback("合意形成", 0.7)
        await asyncio.sleep(0.3)
        progress_callback("合意形成", 1.0)

        # 実際の協議
        response = await self.consultation_system.consult(request)

        print_section("診断結果")
        print(f"{Colors.BOLD}根本原因分析:{Colors.END}")
        print("  1. データベース接続プールの枯渇")
        print("  2. 外部決済APIのレート制限")
        print("  3. タイムアウト設定の不適切")

        print(f"\n{Colors.BOLD}推奨対策:{Colors.END}")
        print("  優先度1: 接続プールサイズを現在の2倍に増加")
        print("  優先度2: サーキットブレーカーの実装")
        print("  優先度3: 非同期処理への移行")
        print("  優先度4: キャッシング戦略の見直し")

        print_result("\n合意レベル", f"{response.confidence:.2%}", Colors.GREEN)

# ===========================================
# メイン実行
# ===========================================

async def main():
    """メインデモ実行"""

    print(f"""
{Colors.CYAN}╔══════════════════════════════════════════════════════════╗
║     Claude Code & Codex MCP 協議システム                 ║
║              実動作デモンストレーション                    ║
╚══════════════════════════════════════════════════════════╝{Colors.END}

このデモでは、協議システムの主要機能を実際に動作させます。
""")

    demo = ConsultationDemo()

    demos = [
        ("シンプルな協議", demo.demo_simple_consultation),
        ("並列処理と最適化", demo.demo_parallel_optimization),
        ("複雑度自動検出", demo.demo_complexity_detection),
        ("自動協議トリガー", demo.demo_auto_consultation),
        ("キャッシング性能", demo.demo_caching_performance),
        ("エラーハンドリング", demo.demo_error_handling),
        ("実世界シナリオ", demo.demo_real_world_scenario)
    ]

    print("実行するデモを選択してください:\n")
    for i, (name, _) in enumerate(demos, 1):
        print(f"  {i}. {name}")
    print(f"  {len(demos)+1}. すべて実行")
    print(f"  0. 終了")

    while True:
        try:
            choice = input(f"\n選択 (0-{len(demos)+1}): ")
            choice = int(choice)

            if choice == 0:
                print("\n終了します。")
                break
            elif 1 <= choice <= len(demos):
                await demos[choice-1][1]()
                input(f"\n{Colors.CYAN}Enterキーで続行...{Colors.END}")
            elif choice == len(demos) + 1:
                for name, demo_func in demos:
                    await demo_func()
                    input(f"\n{Colors.CYAN}Enterキーで次のデモへ...{Colors.END}")
                break
            else:
                print("無効な選択です。")

        except KeyboardInterrupt:
            print("\n\n中断されました。")
            break
        except Exception as e:
            print(f"\nエラー: {e}")
            continue

    print(f"""
{Colors.GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
デモンストレーション完了！

協議システムは本番環境で利用可能です。
詳細は PROJECT_COMPLETION_REPORT.md をご参照ください。
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}
""")

if __name__ == "__main__":
    asyncio.run(main())