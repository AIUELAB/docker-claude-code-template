#!/usr/bin/env python3
"""
YouTube Discovery Pipeline 統合テスト

YouTube監視 → AI評価 → 自動採用パイプラインのE2Eテスト
"""

import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent / "src"))

from tech_auto_adopter.discovery.youtube_monitor import YouTubeMonitor
from tech_auto_adopter.discovery.youtube_to_article import YouTubeToArticleConverter
from tech_auto_adopter.evaluator import TechEvaluator

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def test_youtube_monitor():
    """YouTubeMonitor単独テスト"""
    print("\n" + "=" * 60)
    print("🧪 Test 1: YouTube Monitor")
    print("=" * 60)

    project_root = Path(__file__).parent
    load_dotenv(project_root / ".env")

    monitor = YouTubeMonitor(project_root)

    # 過去24時間の動画をチェック（dry run的なテスト）
    print("⏳ Checking channels for new videos...")
    discoveries = await monitor.check_all_channels(hours_back=24)

    print(f"\n✅ Found {len(discoveries)} videos")
    if discoveries:
        print("\n📺 Sample discoveries:")
        for i, disc in enumerate(discoveries[:3], 1):
            print(f"  [{i}] {disc['title']}")
            print(f"      Channel: {disc['channel']}")
            print(f"      Tags: {', '.join(disc['tags'][:5])}")
            print(f"      URL: {disc['url']}\n")

    return discoveries


async def test_article_conversion(discoveries):
    """TechArticle変換テスト"""
    print("\n" + "=" * 60)
    print("🧪 Test 2: TechArticle Conversion")
    print("=" * 60)

    if not discoveries:
        print("⚠️  No discoveries to convert")
        return []

    print(f"⏳ Converting {len(discoveries)} discoveries to TechArticles...")
    articles = YouTubeToArticleConverter.convert_batch(discoveries)

    print(f"\n✅ Converted {len(articles)} articles")
    if articles:
        print("\n📄 Sample articles:")
        for i, article in enumerate(articles[:3], 1):
            print(f"  [{i}] {article.title}")
            print(f"      Source: {article.source.value}")
            print(f"      Category: {article.category.value}")
            print(f"      Author: {article.author}")
            print(f"      Tags: {', '.join(article.tags[:5])}\n")

    return articles


async def test_evaluation(articles):
    """AI評価テスト"""
    print("\n" + "=" * 60)
    print("🧪 Test 3: AI Evaluation")
    print("=" * 60)

    if not articles:
        print("⚠️  No articles to evaluate")
        return []

    project_root = Path(__file__).parent
    evaluator = TechEvaluator(project_root)

    # 最初の3件のみ評価（時間短縮のため）
    test_articles = articles[:3]
    print(f"⏳ Evaluating {len(test_articles)} articles...")

    evaluations = []
    for i, article in enumerate(test_articles, 1):
        print(f"\n[{i}/{len(test_articles)}] Evaluating: {article.title}")
        try:
            evaluation = await evaluator.evaluate(article)
            evaluations.append(evaluation)

            print(f"  人気度:     {evaluation.popularity_score:.1f}/100")
            print(f"  品質:       {evaluation.quality_score:.1f}/100")
            print(f"  セキュリティ: {evaluation.security_score:.1f}/100")
            print(f"  適合性:     {evaluation.compatibility_score:.1f}/100")
            print(f"  総合スコア: {evaluation.total_score:.1f}/100")
            print(f"  採用推奨:   {'✅ Yes' if evaluation.should_adopt else '❌ No'}")

        except Exception as e:
            print(f"  ❌ Error: {e}")

    # 統計表示
    stats = evaluator.get_stats()
    print("\n" + "=" * 60)
    print("📊 Evaluation Statistics")
    print("=" * 60)
    print(f"  評価実行回数:   {stats['evaluations_performed']}")
    print(f"  高スコア件数:   {stats['high_score_count']}")
    print(f"  AI評価実行:     {stats.get('ai_evaluations', 0)}")
    print(f"  AI評価エラー:   {stats.get('ai_errors', 0)}")

    return evaluations


async def run_all_tests():
    """全テストを実行"""
    print("\n")
    print("=" * 60)
    print("🚀 YouTube Discovery Pipeline - Integration Tests")
    print("=" * 60)

    try:
        # Test 1: YouTube監視
        discoveries = await test_youtube_monitor()

        # Test 2: TechArticle変換
        articles = await test_article_conversion(discoveries)

        # Test 3: AI評価
        evaluations = await test_evaluation(articles)

        # 最終サマリー
        print("\n" + "=" * 60)
        print("✅ All Tests Completed Successfully!")
        print("=" * 60)
        print(f"  Videos discovered:     {len(discoveries)}")
        print(f"  Articles converted:    {len(articles)}")
        print(f"  Evaluations performed: {len(evaluations)}")

        # 高スコア候補
        high_score = [e for e in evaluations if e.should_adopt]
        if high_score:
            print(f"\n🎯 High Score Candidates ({len(high_score)}):")
            for evaluation in high_score:
                print(f"  - {evaluation.article.title}")
                print(f"    Score: {evaluation.total_score:.1f}/100")

    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
