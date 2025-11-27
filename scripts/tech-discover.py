#!/usr/bin/env python3
"""
Tech Auto-Adopter CLI

最新技術の発見・評価・導入を支援するCLIツール
"""

import asyncio
import json
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.crawler import TechCrawler
from src.tech_auto_adopter.evaluator import TechEvaluator


async def discover_tech():
    """技術情報を発見・評価"""
    print("🚀 Tech Auto-Adopter - 技術発見システム")
    print("=" * 60)

    # クローラーとエバリュエーターを初期化
    crawler = TechCrawler(cache_dir=str(project_root / ".tech_cache"))
    evaluator = TechEvaluator(project_root=str(project_root))

    # Phase 1: 情報収集
    print("\n📡 Phase 1: 技術情報収集中...")
    articles = await crawler.crawl_all()

    if not articles:
        print("❌ 記事が見つかりませんでした")
        return

    print(f"✅ {len(articles)}件の記事を発見")

    # Phase 2: 評価
    print("\n📊 Phase 2: 評価中...")
    evaluations = []

    for article in articles[:10]:  # 最初の10件を評価
        try:
            evaluation = await evaluator.evaluate(article)
            evaluations.append(evaluation)
        except Exception as e:
            print(f"⚠️ 評価エラー: {article.title} - {e}")

    # 評価結果をスコア順にソート
    evaluations.sort(key=lambda e: e.total_score, reverse=True)

    # Phase 3: 結果表示
    print("\n" + "=" * 60)
    print("📈 評価結果トップ10")
    print("=" * 60)

    for i, evaluation in enumerate(evaluations[:10], 1):
        article = evaluation.article
        score = evaluation.total_score

        # スコアに応じた絵文字
        if score >= 80:
            emoji = "🔥"
        elif score >= 70:
            emoji = "⭐"
        elif score >= 60:
            emoji = "👍"
        else:
            emoji = "📌"

        print(f"\n{i}. {emoji} {article.title}")
        print(f"   URL: {article.url}")
        print(f"   ソース: {article.source.value}")
        print(f"   スコア: {score:.1f}/100")
        print(f"   └─ 人気度: {evaluation.popularity_score:.1f}")
        print(f"   └─ 品質: {evaluation.quality_score:.1f}")
        print(f"   └─ セキュリティ: {evaluation.security_score:.1f}")
        print(f"   └─ 適合性: {evaluation.compatibility_score:.1f}")

        if evaluation.should_adopt:
            print(f"   ✅ 導入推奨")
        else:
            print(f"   ⏸️ 保留")

    # 統計情報
    print("\n" + "=" * 60)
    print("📊 統計情報")
    print("=" * 60)

    crawler_stats = crawler.get_stats()
    evaluator_stats = evaluator.get_stats()

    print(f"発見記事数: {crawler_stats['articles_discovered']}")
    print(f"評価実行数: {evaluator_stats['evaluations_performed']}")
    print(f"高評価数 (≥70点): {evaluator_stats['high_score_count']}")
    print(f"API呼び出し: {crawler_stats['api_calls']}")

    # 結果をJSONで保存
    results_file = project_root / ".tech_cache" / "latest_evaluations.json"
    results_file.parent.mkdir(exist_ok=True)

    with results_file.open("w") as f:
        json.dump(
            {"evaluations": [e.to_dict() for e in evaluations], "stats": {**crawler_stats, **evaluator_stats}},
            f,
            indent=2,
            ensure_ascii=False,
        )

    print(f"\n💾 結果を保存: {results_file}")


async def show_adoption_candidates():
    """導入候補を表示"""
    results_file = project_root / ".tech_cache" / "latest_evaluations.json"

    if not results_file.exists():
        print("❌ 評価結果が見つかりません。先に 'discover' を実行してください。")
        return

    with results_file.open() as f:
        data = json.load(f)

    evaluations = data["evaluations"]
    candidates = [e for e in evaluations if e["should_adopt"]]

    print("🎯 導入候補一覧")
    print("=" * 60)

    if not candidates:
        print("現在、導入候補はありません。")
        return

    for i, evaluation in enumerate(candidates, 1):
        article = evaluation["article"]
        scores = evaluation["scores"]

        print(f"\n{i}. {article['title']}")
        print(f"   URL: {article['url']}")
        print(f"   スコア: {scores['total']:.1f}/100")
        print(f"   カテゴリ: {article.get('category', 'unknown')}")


def main():
    """メイン関数"""
    import argparse

    parser = argparse.ArgumentParser(description="Tech Auto-Adopter CLI")
    parser.add_argument(
        "command",
        choices=["discover", "candidates", "adopt"],
        help="コマンド: discover (発見), candidates (候補表示), adopt (導入)",
    )
    parser.add_argument("--limit", type=int, default=20, help="取得記事数")

    args = parser.parse_args()

    if args.command == "discover":
        asyncio.run(discover_tech())
    elif args.command == "candidates":
        asyncio.run(show_adoption_candidates())
    elif args.command == "adopt":
        print("🚧 導入機能は開発中です")


if __name__ == "__main__":
    main()
