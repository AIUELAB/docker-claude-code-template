#!/usr/bin/env python3
"""
マルチプロジェクト対応のテストスクリプト

複数プロジェクトのコスト追跡をテスト
"""

import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.openai_cost_tracker import OpenAICostTracker, OpenAIModel


def test_multiproject() -> None:
    """マルチプロジェクト機能のテスト"""
    print("=" * 60)
    print("マルチプロジェクト対応テスト")
    print("=" * 60)

    # プロジェクトA用のトラッカー
    print("\n1️⃣ プロジェクトA: AI Chatbot")
    tracker_a = OpenAICostTracker(project_id="ai-chatbot")

    usage_a1 = tracker_a.record_usage(
        model=OpenAIModel.GPT_4O,
        input_tokens=500,
        output_tokens=1000,
        request_id="chatbot_001",
        purpose="ユーザー質問応答"
    )
    print(f"   記録: {usage_a1.model} - ${usage_a1.total_cost_usd:.6f}")

    usage_a2 = tracker_a.record_usage(
        model=OpenAIModel.GPT_4O_MINI,
        input_tokens=300,
        output_tokens=500,
        request_id="chatbot_002",
        purpose="FAQ応答"
    )
    print(f"   記録: {usage_a2.model} - ${usage_a2.total_cost_usd:.6f}")

    # プロジェクトB用のトラッカー
    print("\n2️⃣ プロジェクトB: Document Analyzer")
    tracker_b = OpenAICostTracker(project_id="doc-analyzer")

    usage_b1 = tracker_b.record_usage(
        model=OpenAIModel.GPT_5_PRO,
        input_tokens=2000,
        output_tokens=1500,
        request_id="analyzer_001",
        purpose="契約書分析"
    )
    print(f"   記録: {usage_b1.model} - ${usage_b1.total_cost_usd:.6f}")

    usage_b2 = tracker_b.record_usage(
        model=OpenAIModel.GPT_5_PRO,
        input_tokens=1800,
        output_tokens=1200,
        request_id="analyzer_002",
        purpose="レポート要約"
    )
    print(f"   記録: {usage_b2.model} - ${usage_b2.total_cost_usd:.6f}")

    # プロジェクト別サマリー
    print("\n" + "=" * 60)
    print("プロジェクト別サマリー")
    print("=" * 60)

    summary_a = tracker_a.get_summary()
    print("\n🤖 AI Chatbot:")
    print(f"   リクエスト数: {summary_a.total_requests}")
    print(f"   トークン数: {summary_a.total_tokens:,}")
    print(f"   コスト: ${summary_a.total_cost_usd:.6f} (¥{summary_a.total_cost_jpy:.2f})")

    summary_b = tracker_b.get_summary()
    print("\n📄 Document Analyzer:")
    print(f"   リクエスト数: {summary_b.total_requests}")
    print(f"   トークン数: {summary_b.total_tokens:,}")
    print(f"   コスト: ${summary_b.total_cost_usd:.6f} (¥{summary_b.total_cost_jpy:.2f})")

    # 全プロジェクト一覧
    print("\n" + "=" * 60)
    print("全プロジェクト一覧")
    print("=" * 60)

    projects = tracker_a.list_projects()
    for project in projects:
        print(f"\n📊 {project['project_id']}:")
        print(f"   リクエスト数: {project['total_requests']}")
        print(f"   トークン数: {project['total_tokens']:,}")
        print(f"   コスト: ${project['total_cost_usd']:.6f} (¥{project['total_cost_jpy']:.2f})")
        print(f"   期間: {project['first_request']} 〜 {project['last_request']}")

    # 全体統計
    print("\n" + "=" * 60)
    print("全体統計")
    print("=" * 60)

    total_cost = sum(p['total_cost_usd'] for p in projects)
    total_requests = sum(p['total_requests'] for p in projects)
    total_tokens = sum(p['total_tokens'] for p in projects)

    print(f"\n総プロジェクト数: {len(projects)}")
    print(f"総リクエスト数: {total_requests}")
    print(f"総トークン数: {total_tokens:,}")
    print(f"総コスト: ${total_cost:.6f} (¥{total_cost * 150:.2f})")

    print("\n" + "=" * 60)
    print("✅ マルチプロジェクトテスト完了")
    print("=" * 60)


def main() -> int | None:
    """メイン処理"""
    try:
        test_multiproject()
        return 0
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
