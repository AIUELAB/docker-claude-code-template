#!/usr/bin/env python3
"""
Tech Auto-Adopter統合テスト
YouTube監視 + AI評価システムの動作確認
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# .envファイルをロード
load_dotenv()

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent / "src"))

from tech_auto_adopter.evaluator import TechEvaluator
from tech_auto_adopter.models import TechArticle, TechCategory, TechSource


async def test_basic_evaluation():
    """基本的なAI評価テスト"""
    print("=" * 60)
    print("🧪 Test 1: 基本的なAI評価")
    print("=" * 60)

    # Evaluatorインスタンス作成
    evaluator = TechEvaluator()

    # テスト用の技術記事を作成
    test_article = TechArticle(
        title="Claude Code MCP統合テンプレート",
        url="https://github.com/example/claude-code-mcp",
        source=TechSource.GITHUB,
        category=TechCategory.DEV_TOOL,
        description="Claude CodeとMCPサーバーを統合したテンプレート",
        tags=["claude", "mcp", "ai", "development"],
    )

    print(f"📄 評価対象: {test_article.title}")
    print(f"🔗 URL: {test_article.url}")
    print(f"🏷️  タグ: {', '.join(test_article.tags)}\n")

    # 評価実行
    print("⏳ AI評価実行中...\n")
    evaluation = await evaluator.evaluate(test_article)

    # 結果表示
    print("=" * 60)
    print("📊 評価結果")
    print("=" * 60)
    print(f"人気度スコア:       {evaluation.popularity_score:.1f}/100")
    print(f"品質スコア:         {evaluation.quality_score:.1f}/100")
    print(f"セキュリティスコア: {evaluation.security_score:.1f}/100")
    print(f"互換性スコア:       {evaluation.compatibility_score:.1f}/100")
    print(f"総合スコア:         {evaluation.total_score:.1f}/100")
    print()
    print(f"採用推奨:           {'✅ Yes' if evaluation.should_adopt else '❌ No'}")
    print()

    # AI評価結果
    if evaluation.ai_evaluation:
        print("🤖 AI評価結果:")
        print(f"  有用性:     {evaluation.ai_evaluation.get('usefulness', 'N/A')}")
        print(f"  推奨度:     {evaluation.ai_evaluation.get('recommendation', 'N/A')}")

        risks = evaluation.ai_evaluation.get("risks", [])
        if risks:
            print(f"  リスク:     {', '.join(risks)}")

        confidence = evaluation.ai_evaluation.get("confidence", 0.0)
        print(f"  信頼度:     {confidence:.2%}")

        if "error" in evaluation.ai_evaluation:
            print(f"  ⚠️  エラー:  {evaluation.ai_evaluation['error']}")
    else:
        print("⚠️  AI評価なし")

    print()
    print("=" * 60)

    # 統計情報
    stats = evaluator.get_stats()
    print("\n📈 統計情報:")
    print(f"  評価実行回数:   {stats['evaluations_performed']}")
    print(f"  高スコア件数:   {stats['high_score_count']}")
    print(f"  AI評価実行:     {stats.get('ai_evaluations', 0)}")
    print(f"  AI評価エラー:   {stats.get('ai_errors', 0)}")

    print("\n✅ Test 1 完了\n")
    return evaluator, stats


async def test_error_handling():
    """エラーハンドリングテスト"""
    print("=" * 60)
    print("🧪 Test 2: エラーハンドリング（APIエラー時）")
    print("=" * 60)

    # 無効なAPIエンドポイントを使用してエラーをシミュレート
    evaluator = TechEvaluator(consultation_api_url="http://localhost:9999")

    test_article = TechArticle(
        title="Test Article for Error Handling",
        url="https://github.com/test/repo",
        source=TechSource.GITHUB,
        category=TechCategory.PYTHON_PACKAGE,
        description="Testing error handling",
        tags=["test"],
    )

    print("⏳ エラーシミュレーション中...\n")
    evaluation = await evaluator.evaluate(test_article)

    # エラー時でも評価が完了することを確認
    print("📊 評価結果:")
    print(f"  総合スコア: {evaluation.total_score:.1f}/100")
    print(f"  AI評価エラー: {evaluator.stats.get('ai_errors', 0)} 件")
    print(f"  評価は完了: {'✅ Yes' if evaluation else '❌ No'}")

    # AI評価がエラーでもフォールバック値が返されることを確認
    assert evaluation.ai_evaluation is not None, "AI評価は失敗してもフォールバック値を返すべき"
    assert "error" in evaluation.ai_evaluation, "エラー情報が含まれるべき"
    assert evaluation.ai_evaluation["confidence"] == 0.0, "エラー時の信頼度は0.0であるべき"

    print("\n✅ Test 2 完了（エラー時もフォールバック動作）\n")
    return evaluator


async def test_multiple_evaluations():
    """複数評価と統計情報テスト"""
    print("=" * 60)
    print("🧪 Test 3: 複数評価と統計情報")
    print("=" * 60)

    evaluator = TechEvaluator()

    # 異なるスコアの記事を作成
    articles = [
        TechArticle(
            title="High Score MCP Server",
            url="https://github.com/example/mcp-server",
            source=TechSource.GITHUB,
            category=TechCategory.MCP_SERVER,
            description="Excellent MCP server implementation",
            tags=["mcp", "claude", "ai"],
            github_stars=500,
            likes=100,
        ),
        TechArticle(
            title="Low Score Generic Tool",
            url="https://github.com/example/tool",
            source=TechSource.GITHUB,
            category=TechCategory.DEV_TOOL,
            description="Basic tool",
            tags=["tool"],
            github_stars=10,
            likes=5,
        ),
        TechArticle(
            title="Medium Score Python Package",
            url="https://pypi.org/project/test-package/",
            source=TechSource.PYPI,
            category=TechCategory.PYTHON_PACKAGE,
            description="Useful Python package",
            tags=["python", "automation"],
            github_stars=100,
            likes=30,
        ),
    ]

    print(f"📦 評価対象: {len(articles)} 件の記事\n")

    # すべての記事を評価
    for i, article in enumerate(articles, 1):
        print(f"[{i}/{len(articles)}] 評価中: {article.title}")
        evaluation = await evaluator.evaluate(article)
        print(f"  → スコア: {evaluation.total_score:.1f}/100")
        print(f"  → 採用推奨: {'✅' if evaluation.should_adopt else '❌'}\n")

    # 統計情報を確認
    stats = evaluator.get_stats()
    print("=" * 60)
    print("📈 最終統計情報:")
    print("=" * 60)
    print(f"  総評価実行回数:     {stats['evaluations_performed']}")
    print(f"  高スコア件数:       {stats['high_score_count']}")
    print(f"  AI評価実行:         {stats.get('ai_evaluations', 0)}")
    print(f"  AI評価エラー:       {stats.get('ai_errors', 0)}")

    # 統計の整合性を確認
    assert stats["evaluations_performed"] == len(
        articles
    ), "評価実行回数が一致しない"
    assert (
        stats["high_score_count"] <= stats["evaluations_performed"]
    ), "高スコア件数が評価数を超えている"

    print("\n✅ Test 3 完了（統計情報が正しく集計）\n")
    return evaluator, stats


async def run_all_tests():
    """すべてのテストを実行"""
    print("\n")
    print("=" * 60)
    print("🚀 Tech Auto-Adopter 統合テストスイート")
    print("=" * 60)
    print()

    try:
        # Test 1: 基本評価
        evaluator1, stats1 = await test_basic_evaluation()

        # Test 2: エラーハンドリング
        evaluator2 = await test_error_handling()

        # Test 3: 複数評価と統計
        evaluator3, stats3 = await test_multiple_evaluations()

        print("=" * 60)
        print("✅ すべてのテストが成功しました！")
        print("=" * 60)

    except AssertionError as e:
        print(f"\n❌ テスト失敗: {e}")
        raise
    except Exception as e:
        print(f"\n❌ エラー発生: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(run_all_tests())
