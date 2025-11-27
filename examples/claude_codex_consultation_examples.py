#!/usr/bin/env python3
"""
Claude Code + Codex MCP 協議システム 使用例

このスクリプトは、協議システムの実践的な使用例を示します。
段階的分析、複数観点分析、詳細分析などの各モードをデモンストレーションします。
"""

import asyncio
import sys
from pathlib import Path

# srcディレクトリをパスに追加
sys.path.append(str(Path(__file__).parent.parent / "src"))

from claude_codex_consultation import (
    ClaudeCodexConsultation,
    ConsultationRequest,
    AnalysisMode
)


async def example_programming_problem():
    """
    プログラミング問題の段階的分析例
    「このコードの問題点を見つけてください」パターン
    """
    print("\n" + "=" * 60)
    print("📝 例1: プログラミング問題の段階的分析")
    print("=" * 60)

    # 問題のあるコードサンプル
    problematic_code = """
def calculate_average(numbers):
    total = 0
    for i in range(len(numbers)):
        total = total + numbers[i]
    average = total / len(numbers)
    return average

def process_user_data(data):
    result = []
    for i in range(len(data)):
        if data[i]['age'] > 0:
            result.append(data[i]['name'])
    return result
"""

    # ファイルに保存
    code_file = Path("/tmp/problematic_code.py")
    code_file.write_text(problematic_code)

    consultation = ClaudeCodexConsultation(codex_profile="default")

    request = ConsultationRequest(
        query=f"""
        このコードの問題点を見つけてください: {code_file}
        1. まずコード全体の構造を理解
        2. 各関数の動作を検証
        3. 潜在的なバグやエッジケースを特定
        4. 改善案を提示
        以上のステップで詳細に分析してください
        """,
        mode=AnalysisMode.STEP_BY_STEP,
        files=[str(code_file)],
        requirements=[
            "Pythonのベストプラクティスに従う",
            "エラーハンドリングを改善",
            "パフォーマンスを最適化"
        ]
    )

    result = await consultation.consult(request)

    print("\n🔍 分析結果:")
    print(f"信頼度: {result.confidence:.2%}")
    print(f"\n推論過程:\n{result.reasoning}")
    print(f"\n最終回答:\n{result.consensus.get('final_answer', 'N/A')[:500]}...")

    if result.consensus.get('agreements'):
        print(f"\n✅ 合意点:")
        for agreement in result.consensus['agreements']:
            print(f"  - {agreement}")

    if result.consensus.get('best_practices'):
        print(f"\n📌 ベストプラクティス:")
        for practice in result.consensus['best_practices'][:3]:
            print(f"  - {practice}")


async def example_architecture_design():
    """
    アーキテクチャ設計の複数観点分析例
    「複数の観点から検討し、潜在的な問題点も含めて分析」パターン
    """
    print("\n" + "=" * 60)
    print("📝 例2: システムアーキテクチャの複数観点分析")
    print("=" * 60)

    consultation = ClaudeCodexConsultation(codex_profile="powerful")

    request = ConsultationRequest(
        query="""
        ECサイトのマイクロサービス アーキテクチャを設計してください。
        複数の観点から検討し、潜在的な問題点も含めて分析してください。
        根拠と推論過程を明確にして回答してください。
        """,
        mode=AnalysisMode.MULTI_ASPECT,
        context="""
        - 想定ユーザー数: 100万人
        - ピーク時同時アクセス: 10,000人
        - 商品数: 50万点
        - 決済方法: クレジットカード、電子マネー、後払い
        - 国際展開予定あり
        """,
        requirements=[
            "高可用性（99.99%以上）",
            "レスポンス時間 < 200ms",
            "水平スケーラビリティ",
            "GDPR/PCI DSS準拠",
            "マルチリージョン対応"
        ]
    )

    result = await consultation.consult(request)

    print("\n🏗️ アーキテクチャ分析:")
    print(f"信頼度: {result.confidence:.2%}")

    # Claude側の分析
    if result.claude_result.get('status') == 'success':
        print("\n💡 Claude Codeの視点:")
        claude_analysis = result.claude_result.get('analysis', {})
        if claude_analysis.get('detailed_breakdown'):
            breakdown = claude_analysis['detailed_breakdown']
            print(f"  問題理解: {breakdown.get('problem_understanding', 'N/A')[:200]}...")

    # Codex側の分析
    if result.codex_result.get('status') == 'success':
        print("\n🤖 Codex MCPの視点:")
        codex_analysis = result.codex_result.get('analysis', {})
        if codex_analysis.get('code_generated'):
            print("  コード/設定ファイルが生成されました")

    print(f"\n📊 統合された結論:")
    print(result.consensus.get('final_answer', 'N/A')[:600])


async def example_debugging_session():
    """
    デバッグセッションの詳細分析例
    「まず問題を分解して、各要素を慎重に分析」パターン
    """
    print("\n" + "=" * 60)
    print("📝 例3: 複雑なバグの詳細デバッグ")
    print("=" * 60)

    consultation = ClaudeCodexConsultation(codex_profile="safe")

    request = ConsultationRequest(
        query="""
        本番環境で断続的に発生するメモリリークの問題を調査してください。
        まず問題を分解して、各要素を慎重に分析してから結論を出してください。

        症状:
        - アプリケーションが24-48時間で応答しなくなる
        - メモリ使用量が徐々に増加
        - 再起動で一時的に回復
        - 特定の操作との相関は不明
        """,
        mode=AnalysisMode.DETAILED,
        context="""
        技術スタック:
        - Python 3.11 + FastAPI
        - PostgreSQL 14
        - Redis 7.0
        - Docker + Kubernetes
        - 非同期処理多用
        """,
        requirements=[
            "根本原因の特定",
            "再現手順の確立",
            "緊急対処法と恒久対策",
            "監視・アラートの改善"
        ]
    )

    result = await consultation.consult(request)

    print("\n🔍 デバッグ分析結果:")
    print(f"信頼度: {result.confidence:.2%}")

    # 推論過程を詳細表示
    print(f"\n🧠 推論過程:")
    for line in result.reasoning.split('\n'):
        if line.strip():
            print(f"  {line}")

    # 不一致点があれば表示
    if result.consensus.get('disagreements'):
        print(f"\n⚠️ システム間の見解の相違:")
        for disagreement in result.consensus['disagreements']:
            print(f"  - {disagreement}")

    # アクションアイテム
    if result.consensus.get('action_items'):
        print(f"\n📋 推奨アクション:")
        for i, action in enumerate(result.consensus['action_items'], 1):
            print(f"  {i}. {action}")


async def example_performance_optimization():
    """
    パフォーマンス最適化の分析例
    複雑な問題を両システムで協議
    """
    print("\n" + "=" * 60)
    print("📝 例4: パフォーマンス最適化の協議")
    print("=" * 60)

    # 最適化対象のコード
    slow_code = """
import time

def find_duplicates(data):
    duplicates = []
    for i in range(len(data)):
        for j in range(i + 1, len(data)):
            if data[i] == data[j] and data[i] not in duplicates:
                duplicates.append(data[i])
    return duplicates

def process_large_file(filename):
    with open(filename, 'r') as f:
        lines = f.readlines()

    results = []
    for line in lines:
        processed = line.strip().upper().split(',')
        for item in processed:
            if len(item) > 5:
                results.append(item)
    return results

class DataProcessor:
    def __init__(self):
        self.cache = {}

    def calculate(self, n):
        if n in self.cache:
            return self.cache[n]

        # 重い計算をシミュレート
        result = 0
        for i in range(n):
            for j in range(i):
                result += i * j

        self.cache[n] = result
        return result
"""

    # ファイルに保存
    perf_file = Path("/tmp/performance_issue.py")
    perf_file.write_text(slow_code)

    consultation = ClaudeCodexConsultation(codex_profile="powerful")

    request = ConsultationRequest(
        query=f"""
        {perf_file}のパフォーマンスを最適化してください。
        1. ボトルネックを特定
        2. 時間計算量を分析
        3. 最適化案を提示
        4. ベンチマーク方法を提案
        段階的に詳細に検討してください。
        """,
        mode=AnalysisMode.STEP_BY_STEP,
        files=[str(perf_file)],
        requirements=[
            "時間計算量をO(n²)からO(n log n)以下に",
            "メモリ効率も考慮",
            "Pythonicなコードスタイル維持",
            "並列処理の活用検討"
        ]
    )

    result = await consultation.consult(request)

    print("\n⚡ パフォーマンス最適化分析:")
    print(f"信頼度: {result.confidence:.2%}")

    print(f"\n📊 統合された最適化案:")
    print(result.consensus.get('final_answer', 'N/A')[:800])

    # ベストプラクティス
    if result.consensus.get('best_practices'):
        print(f"\n💎 パフォーマンス最適化のベストプラクティス:")
        for practice in result.consensus['best_practices'][:5]:
            print(f"  ✓ {practice}")


async def main():
    """メイン実行関数"""
    print("=" * 60)
    print("🤝 Claude Code + Codex MCP 協議システム 実践例")
    print("=" * 60)
    print("\n両システムで協議して最適解を導き出します")
    print("各例は異なる分析モードと要件を示しています\n")

    # すべての例を実行
    await example_programming_problem()
    await example_architecture_design()
    await example_debugging_session()
    await example_performance_optimization()

    print("\n" + "=" * 60)
    print("✅ すべての実践例が完了しました")
    print("=" * 60)

    print("\n💡 ヒント:")
    print("1. AnalysisMode.STEP_BY_STEP - 段階的な詳細分析")
    print("2. AnalysisMode.MULTI_ASPECT - 複数観点からの検討")
    print("3. AnalysisMode.DETAILED - 深い詳細分析")
    print("4. codex_profile - safe/default/powerful から選択")
    print("\n協議システムにより、より信頼性の高い解決策が得られます！")


if __name__ == "__main__":
    # イベントループで実行
    asyncio.run(main())