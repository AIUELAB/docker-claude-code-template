#!/usr/bin/env python3
"""
News Crawler Evaluator Integration テストスクリプト

使用方法:
    python scripts/test-evaluator-integration.py       # 評価システムテスト
"""

import asyncio
import logging
import sys
from pathlib import Path

# プロジェクトルートをPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.news_crawler.evaluator_integration import NewsEvaluatorIntegration

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_evaluator_integration():
    """評価システム統合テスト"""
    print("\n" + "="*70)
    print("🧪 Testing News Crawler Evaluator Integration")
    print("="*70 + "\n")

    # 評価システム初期化
    evaluator = NewsEvaluatorIntegration(
        db_path=".tech_cache/news_articles.db",
        project_root=".",
        evaluation_threshold=70.0,
        enable_auto_adoption=False  # テストなので自動採用は無効
    )

    print("✅ Evaluator initialized\n")

    # 未評価記事を評価
    print("📊 Evaluating unevaluated articles...\n")
    evaluations = await evaluator.evaluate_new_articles()

    if not evaluations:
        print("ℹ️  No unevaluated articles found")
        return

    # 評価統計
    print("\n" + "="*70)
    print("📈 Evaluation Statistics")
    print("="*70 + "\n")

    stats = evaluator.get_stats()

    print(f"Articles Evaluated:  {stats['articles_evaluated']}")
    print(f"High Score Count:    {stats['high_score_count']}")
    print(f"Auto-Adopted Count:  {stats['adopted_count']}")
    print(f"Evaluation Errors:   {stats['evaluation_errors']}")

    # コンバーター統計
    print("\n📝 Converter Stats:")
    converter_stats = stats['converter_stats']
    print(f"  Total Converted: {converter_stats['total_converted']}")
    print(f"  By Category:")
    for category, count in converter_stats['by_category'].items():
        print(f"    - {category}: {count}")
    print(f"  By Source:")
    for source, count in converter_stats['by_source'].items():
        print(f"    - {source}: {count}")

    # 高スコア記事
    print("\n" + "="*70)
    print("🌟 High Score Articles (Top 10)")
    print("="*70 + "\n")

    high_score_articles = evaluator.get_high_score_articles(limit=10)

    if not high_score_articles:
        print("ℹ️  No high score articles found")
    else:
        for i, article in enumerate(high_score_articles, 1):
            adopted_mark = "✅" if article['is_adopted'] else "⏳"
            print(f"{i}. [{adopted_mark}] {article['article_title'][:60]}...")
            print(f"   Score: {article['total_score']:.1f} | Site: {article['site']} | URL: {article['article_url'][:50]}...")
            print()

    print("\n✅ Test completed!")


async def main():
    """メイン関数"""
    await test_evaluator_integration()


if __name__ == '__main__':
    asyncio.run(main())
