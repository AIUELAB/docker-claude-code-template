#!/usr/bin/env python3
"""
Claude Code + Codex MCP ライブ協議システム デモ

実際のプログラミング課題で協議システムをテストします。
このデモでは、実際のコード問題を両システムで解決します。
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

# srcディレクトリをパスに追加
sys.path.append(str(Path(__file__).parent.parent / "src"))

from claude_codex_live_integration import (
    LiveConsultationSystem,
    LiveTask,
    TaskType,
    ConsultationUI
)


async def demo_real_debugging_task():
    """実際のバグ修正タスクをデモ"""
    print("\n" + "=" * 60)
    print("🔧 実際のデバッグタスク")
    print("=" * 60)

    # バグのあるコードを作成
    buggy_code = """
# バグのあるPythonコード
class DataProcessor:
    def __init__(self):
        self.data = []

    def add_item(self, item):
        # バグ: リストが共有される
        self.data = self.data + [item]

    def process_batch(self, items):
        results = []
        for i in range(len(items)):
            # バグ: IndexErrorの可能性
            if items[i] > items[i+1]:
                results.append(items[i])
        return results

    def calculate_average(self, numbers):
        # バグ: 空のリストでZeroDivisionError
        return sum(numbers) / len(numbers)

    def find_max_recursive(self, lst, max_val=None):
        # バグ: 無限再帰の可能性
        if not lst:
            return max_val
        if max_val is None or lst[0] > max_val:
            max_val = lst[0]
        return self.find_max_recursive(lst[1:], max_val)
"""

    # ファイルに保存
    bug_file = Path("/tmp/buggy_processor.py")
    bug_file.write_text(buggy_code)

    # 協議システムを初期化
    system = LiveConsultationSystem()

    # デバッグタスクを作成
    task = LiveTask(
        id="debug_001",
        type=TaskType.DEBUGGING,
        description=f"""
        {bug_file}のコードにある複数のバグを特定して修正してください。
        以下のステップで分析してください：
        1. コード全体の構造を理解
        2. 各メソッドの潜在的な問題を特定
        3. エッジケースとエラー処理を確認
        4. 修正案とベストプラクティスを提示
        """,
        files=[str(bug_file)],
        requirements=[
            "すべてのバグを特定",
            "各バグの原因を説明",
            "修正されたコードを提供",
            "将来のバグを防ぐためのアドバイス"
        ]
    )

    # プログレス表示
    async def show_progress(msg: str, percent: int):
        print(f"  [{percent:3d}%] {msg}")

    # タスクを実行
    print("\n🔍 両システムで協議中...")
    result = await system.process_live_task(task, show_progress)

    # 結果を表示
    print("\n📊 協議結果:")
    print(f"  信頼度: {result.confidence:.2%}")
    print(f"  実行時間: {result.execution_time:.2f}秒")
    print("\n" + result.consensus)

    return result


async def demo_architecture_design_task():
    """実際のアーキテクチャ設計タスクをデモ"""
    print("\n" + "=" * 60)
    print("🏗️ 実際のアーキテクチャ設計タスク")
    print("=" * 60)

    system = LiveConsultationSystem()

    # アーキテクチャ設計タスク
    task = LiveTask(
        id="arch_001",
        type=TaskType.ARCHITECTURE,
        description="""
        リアルタイムチャットアプリケーションのバックエンドアーキテクチャを設計してください。
        複数の観点から検討し、潜在的な問題点も含めて分析してください。
        """,
        context="""
        要件:
        - 10万人の同時接続ユーザーサポート
        - メッセージ配信遅延 < 100ms
        - 99.99%の可用性
        - E2E暗号化
        - マルチプラットフォーム対応（Web、iOS、Android）
        - メディア（画像、動画、音声）共有機能
        """,
        requirements=[
            "技術スタックの選定と理由",
            "スケーラビリティ戦略",
            "データベース設計",
            "セキュリティ実装",
            "障害対策とフォールバック",
            "コスト最適化"
        ]
    )

    print("\n🏗️ 両システムで設計を協議中...")
    result = await system.process_live_task(task)

    print("\n📐 設計結果:")
    print(f"  信頼度: {result.confidence:.2%}")
    print("\n" + result.consensus)

    return result


async def demo_optimization_task():
    """実際の最適化タスクをデモ"""
    print("\n" + "=" * 60)
    print("⚡ 実際のパフォーマンス最適化タスク")
    print("=" * 60)

    # 最適化が必要なコード
    slow_code = """
# パフォーマンスに問題があるコード
import time

class SlowDataAnalyzer:
    def __init__(self):
        self.cache = {}

    def find_prime_numbers(self, limit):
        '''素数を見つける - 非効率な実装'''
        primes = []
        for num in range(2, limit + 1):
            is_prime = True
            for i in range(2, num):
                if num % i == 0:
                    is_prime = False
                    break
            if is_prime:
                primes.append(num)
        return primes

    def process_large_dataset(self, data):
        '''大規模データセットの処理 - O(n³)の複雑度'''
        results = []
        for i in range(len(data)):
            for j in range(len(data)):
                for k in range(len(data)):
                    if data[i] + data[j] == data[k]:
                        results.append((i, j, k))
        return results

    def fibonacci_recursive(self, n):
        '''フィボナッチ数列 - 指数時間複雑度'''
        if n <= 1:
            return n
        return self.fibonacci_recursive(n-1) + self.fibonacci_recursive(n-2)

    def search_in_list(self, data, target):
        '''リスト検索 - 線形探索'''
        for i in range(len(data)):
            if data[i] == target:
                return i
        return -1

    def matrix_multiply(self, A, B):
        '''行列乗算 - 基本実装'''
        rows_A = len(A)
        cols_A = len(A[0])
        cols_B = len(B[0])

        result = [[0 for _ in range(cols_B)] for _ in range(rows_A)]

        for i in range(rows_A):
            for j in range(cols_B):
                for k in range(cols_A):
                    result[i][j] += A[i][k] * B[k][j]
        return result
"""

    # ファイルに保存
    perf_file = Path("/tmp/slow_analyzer.py")
    perf_file.write_text(slow_code)

    system = LiveConsultationSystem()

    # 最適化タスク
    task = LiveTask(
        id="opt_001",
        type=TaskType.OPTIMIZATION,
        description=f"""
        {perf_file}のコードのパフォーマンスを最適化してください。
        各メソッドについて：
        1. 現在の時間計算量を分析
        2. ボトルネックを特定
        3. 最適化されたアルゴリズムを提案
        4. ビフォー・アフターのベンチマーク方法を提示
        """,
        files=[str(perf_file)],
        requirements=[
            "時間計算量の大幅な改善",
            "メモリ効率も考慮",
            "Pythonのベストプラクティスに従う",
            "NumPy等のライブラリ使用も検討",
            "並列処理の活用可能性を評価"
        ]
    )

    print("\n⚡ 両システムで最適化を協議中...")

    # プログレス表示付きで実行
    async def show_optimization_progress(msg: str, percent: int):
        bar = '▓' * (percent // 5) + '░' * (20 - percent // 5)
        print(f"\r  [{bar}] {msg}", end="", flush=True)

    result = await system.process_live_task(task, show_optimization_progress)

    print("\n\n🚀 最適化結果:")
    print(f"  信頼度: {result.confidence:.2%}")
    print(f"  実行時間: {result.execution_time:.2f}秒")
    print("\n" + result.consensus)

    return result


async def demo_code_generation_task():
    """実際のコード生成タスクをデモ"""
    print("\n" + "=" * 60)
    print("💻 実際のコード生成タスク")
    print("=" * 60)

    system = LiveConsultationSystem()

    # コード生成タスク
    task = LiveTask(
        id="gen_001",
        type=TaskType.CODE_GENERATION,
        description="""
        REST APIのレート制限ミドルウェアを実装してください。
        以下の機能を含めてください：
        1. IPベースとユーザーベースの制限
        2. スライディングウィンドウアルゴリズム
        3. カスタマイズ可能な制限値
        4. Redis/メモリキャッシュのサポート
        5. デコレーターパターンでの使用
        """,
        requirements=[
            "Python 3.8+互換",
            "FastAPIとFlaskの両方をサポート",
            "非同期対応",
            "包括的なエラーハンドリング",
            "単体テスト付き",
            "使用例とドキュメント"
        ]
    )

    print("\n💻 両システムでコード生成中...")
    result = await system.process_live_task(task)

    print("\n📝 生成結果:")
    print(f"  信頼度: {result.confidence:.2%}")
    print("\n" + result.consensus)

    # Codexが生成したコードがある場合は表示
    import json
    try:
        codex_data = json.loads(result.codex_response)
        if codex_data.get("code_blocks"):
            print("\n📦 生成されたコード:")
            for i, code_block in enumerate(codex_data["code_blocks"][:2], 1):
                print(f"\n--- コードブロック {i} ---")
                print(code_block[:500] + "..." if len(code_block) > 500 else code_block)
    except:
        pass

    return result


async def run_all_demos():
    """すべてのデモを実行"""
    print("\n" + "=" * 70)
    print("🤝 Claude Code + Codex MCP ライブ協議システム")
    print("      実践的プログラミング課題デモンストレーション")
    print("=" * 70)
    print("\n実際のプログラミング課題を両システムで協議して解決します。")

    # 各デモを実行
    results = []

    # 1. デバッグタスク
    debug_result = await demo_real_debugging_task()
    results.append(("デバッグ", debug_result))

    # 2. アーキテクチャ設計タスク
    arch_result = await demo_architecture_design_task()
    results.append(("アーキテクチャ設計", arch_result))

    # 3. 最適化タスク
    opt_result = await demo_optimization_task()
    results.append(("最適化", opt_result))

    # 4. コード生成タスク
    gen_result = await demo_code_generation_task()
    results.append(("コード生成", gen_result))

    # サマリーを表示
    print("\n" + "=" * 60)
    print("📊 実行結果サマリー")
    print("=" * 60)

    total_time = 0
    total_confidence = 0

    for task_name, result in results:
        print(f"\n{task_name}:")
        print(f"  タスクID: {result.task_id}")
        print(f"  実行時間: {result.execution_time:.2f}秒")
        print(f"  信頼度: {result.confidence:.2%}")
        total_time += result.execution_time
        total_confidence += result.confidence

    avg_confidence = total_confidence / len(results) if results else 0

    print("\n" + "-" * 60)
    print(f"総実行時間: {total_time:.2f}秒")
    print(f"平均信頼度: {avg_confidence:.2%}")
    print("=" * 60)

    print("\n✅ すべてのデモが完了しました！")
    print("\n💡 重要なポイント:")
    print("  1. Claude CodeとCodex MCPが協議して最適解を提供")
    print("  2. 各タスクタイプに最適な分析モードを自動選択")
    print("  3. 両システムの強みを活かした統合結果")
    print("  4. 信頼度スコアによる結果の評価")


async def interactive_demo():
    """インタラクティブデモ"""
    print("\n" + "=" * 60)
    print("🎮 インタラクティブデモモード")
    print("=" * 60)

    system = LiveConsultationSystem()
    ui = ConsultationUI(system)

    print("\n自由にタスクを入力して、両システムの協議を体験してください。")
    await ui.interactive_session()


async def main():
    """メイン実行関数"""
    print("\nデモモードを選択してください:")
    print("  1. すべてのデモを自動実行")
    print("  2. インタラクティブモード（自由にタスクを入力）")

    choice = input("\n選択 (1/2) > ").strip()

    if choice == "1":
        await run_all_demos()
    elif choice == "2":
        await interactive_demo()
    else:
        print("1または2を入力してください。")


if __name__ == "__main__":
    # イベントループで実行
    asyncio.run(main())