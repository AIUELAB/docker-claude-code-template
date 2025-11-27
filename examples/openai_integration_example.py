"""
OpenAI API統合の使用例

GPT-5 Pro、コスト追跡、予算アラートの実践的な使い方
"""

import asyncio
from pathlib import Path

from src.openai_integration import get_openai_integration
from src.openai_cost_tracker import get_cost_tracker, OpenAIModel
from src.openai_budget_alerts import monitor_budget, get_alert_manager


def example_basic_usage():
    """基本的な使い方"""
    print("=" * 60)
    print("例1: 基本的なGPT-5 Pro呼び出し")
    print("=" * 60)

    # 初期化（コスト表示有効）
    openai = get_openai_integration(show_cost=True, show_jpy=True)

    # GPT-5 Pro呼び出し
    result = openai.gpt5_pro(
        prompt="Pythonで簡単なHTTPサーバーを作る方法を教えてください",
        purpose="Python学習"
    )

    print("\n【応答】")
    print(result['content'])
    print("\n【使用統計】")
    print(f"入力トークン: {result['usage'].input_tokens}")
    print(f"出力トークン: {result['usage'].output_tokens}")
    print(f"コスト: ${result['usage'].total_cost_usd:.6f}")


async def example_async_usage():
    """非同期呼び出しの例"""
    print("\n" + "=" * 60)
    print("例2: 非同期並列呼び出し")
    print("=" * 60)

    openai = get_openai_integration(show_cost=True)

    # 複数のプロンプトを並列実行
    prompts = [
        "Pythonの特徴を3つ挙げてください",
        "Goの特徴を3つ挙げてください",
        "Rustの特徴を3つ挙げてください",
    ]

    tasks = [
        openai.gpt5_pro_async(prompt, purpose=f"言語比較 {i+1}")
        for i, prompt in enumerate(prompts)
    ]

    # 並列実行
    results = await asyncio.gather(*tasks)

    print("\n【応答】")
    for i, result in enumerate(results):
        print(f"\n{i+1}. {result['content'][:100]}...")


def example_cost_tracking():
    """コスト追跡の例"""
    print("\n" + "=" * 60)
    print("例3: コスト追跡とサマリー")
    print("=" * 60)

    openai = get_openai_integration(show_cost=False)  # 個別表示OFF

    # 複数回呼び出し
    for i in range(3):
        openai.gpt5_pro(
            prompt=f"こんにちは {i+1}回目です",
            purpose=f"テスト呼び出し {i+1}"
        )

    # コストサマリー表示
    print("\n【24時間のコストサマリー】")
    openai.show_cost_summary(hours=24)


def example_budget_monitoring():
    """予算監視の例"""
    print("\n" + "=" * 60)
    print("例4: 予算監視とアラート")
    print("=" * 60)

    # 月間予算$50で監視
    monthly_budget = 50.0

    # アラートチェック（デスクトップ通知有効）
    alert = monitor_budget(
        monthly_budget_usd=monthly_budget,
        enable_desktop=True
    )

    if alert:
        print(f"\n⚠️ アラート発生: {alert.message}")
        print(f"レベル: {alert.level}")
        print(f"使用率: {alert.usage_percentage:.1f}%")
    else:
        print("\n✅ 予算内です")

    # 予算状況詳細表示
    tracker = get_cost_tracker()
    status = tracker.get_budget_status(monthly_budget)

    print("\n【予算状況】")
    print(f"月間予算: ${status['budget_usd']:.2f}")
    print(f"使用額: ${status['used_usd']:.4f}")
    print(f"残額: ${status['remaining_usd']:.4f}")
    print(f"使用率: {status['used_percentage']:.1f}%")
    print(f"状態: {status['warning_level']}")


def example_alert_history():
    """アラート履歴の例"""
    print("\n" + "=" * 60)
    print("例5: アラート履歴の確認")
    print("=" * 60)

    manager = get_alert_manager(monthly_budget_usd=100.0)

    # 過去24時間のアラート取得
    recent_alerts = manager.get_recent_alerts(hours=24)

    if recent_alerts:
        print(f"\n過去24時間に{len(recent_alerts)}件のアラートがあります:\n")
        for alert in recent_alerts:
            status = "✓ 確認済み" if alert.acknowledged else "未確認"
            print(f"[{alert.level}] {alert.timestamp}")
            print(f"  {alert.message}")
            print(f"  {status}")
            print()
    else:
        print("\nアラート履歴はありません")


def example_gpt4o_comparison():
    """GPT-4oとの比較例"""
    print("\n" + "=" * 60)
    print("例6: GPT-5 Pro vs GPT-4o コスト比較")
    print("=" * 60)

    openai = get_openai_integration(show_cost=True)

    prompt = "機械学習の基礎を簡単に説明してください"

    # GPT-4o（コスト効率版）
    print("\n【GPT-4o】")
    result_4o = openai.gpt4o(prompt, purpose="GPT-4oテスト")

    # GPT-5 Pro（高精度版）
    print("\n【GPT-5 Pro】")
    result_5 = openai.gpt5_pro(prompt, purpose="GPT-5 Proテスト")

    # コスト比較
    print("\n【コスト比較】")
    print(f"GPT-4o: ${result_4o['usage'].total_cost_usd:.6f}")
    print(f"GPT-5 Pro: ${result_5['usage'].total_cost_usd:.6f}")
    ratio = result_5['usage'].total_cost_usd / result_4o['usage'].total_cost_usd
    print(f"コスト比: {ratio:.2f}倍")


def example_system_prompt():
    """システムプロンプト活用例"""
    print("\n" + "=" * 60)
    print("例7: システムプロンプトの活用")
    print("=" * 60)

    openai = get_openai_integration(show_cost=True)

    # カスタムシステムプロンプト
    system_prompt = """
あなたは親切なPythonプログラミング講師です。
初心者にもわかりやすく、具体例を交えて説明してください。
コード例は必ず含めてください。
"""

    result = openai.gpt5_pro(
        prompt="リスト内包表記とは何ですか？",
        system_prompt=system_prompt,
        temperature=0.7,
        purpose="Python教育"
    )

    print("\n【応答】")
    print(result['content'])


def main():
    """すべての例を実行"""
    print("\n🚀 OpenAI API統合 - 使用例デモ\n")

    # 例1: 基本的な使い方
    example_basic_usage()

    # 例2: 非同期並列呼び出し
    asyncio.run(example_async_usage())

    # 例3: コスト追跡
    example_cost_tracking()

    # 例4: 予算監視
    example_budget_monitoring()

    # 例5: アラート履歴
    example_alert_history()

    # 例6: GPT-4oとの比較
    example_gpt4o_comparison()

    # 例7: システムプロンプト
    example_system_prompt()

    print("\n" + "=" * 60)
    print("✅ すべての例を実行しました")
    print("=" * 60)
    print("\n💡 ダッシュボードを起動するには:")
    print("   ./bin/openai-cost-dashboard")
    print("\n📊 コストデータベース: .openai_cost/usage.db")
    print("🔔 アラート履歴: .openai_cost/alerts/alerts.jsonl")


if __name__ == "__main__":
    main()
