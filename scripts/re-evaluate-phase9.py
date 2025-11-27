#!/usr/bin/env python3
"""
Phase 9: 記事抽出リポジトリを含む再評価スクリプト

Phase 8-9で検出・拡充したGitHubリポジトリ情報を使用して
Popularityスコアを再計算し、効果を検証します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from typing import Dict, List

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent

# データパス
TECH_CACHE = PROJECT_ROOT / ".tech_cache"
EVALUATIONS_WITH_REPOS = TECH_CACHE / "auto_evaluations_with_repos.jsonl"
ORIGINAL_EVALUATIONS = TECH_CACHE / "auto_evaluations.jsonl"
OUTPUT_FILE = TECH_CACHE / "phase9_re_evaluation_comparison.json"


def calculate_popularity_score(eval_data: Dict) -> float:
    """
    Popularityスコアを計算（Phase 9版）

    記事から検出したGitHubリポジトリのスター数も含めて計算
    """
    score = 0.0

    # 1. いいね数（10点満点）
    likes = eval_data.get('likes_count', 0)
    like_score = min(likes / 100 * 10, 10)  # 100いいね = 10点
    score += like_score

    # 2. GitHubスター数（10点満点）
    # Phase 5-6: 直接URLからのスター数
    github_stars = eval_data.get('github_stars', 0)

    # Phase 9: 記事から検出したリポジトリの最大スター数
    max_article_stars = eval_data.get('max_github_stars', 0)

    # より大きい方を採用
    total_stars = max(github_stars, max_article_stars)

    if total_stars > 0:
        star_score = min(total_stars / 1000 * 10, 10)  # 1000スター = 10点
        score += star_score

    return round(score, 2)


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 9: 記事抽出リポジトリを含む再評価")
    print("=" * 80)

    # 1. Phase 9で更新された評価データを読み込み
    print(f"\n📂 Phase 9更新評価データを読み込み中: {EVALUATIONS_WITH_REPOS}")
    evaluations_new = []
    with open(EVALUATIONS_WITH_REPOS, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                evaluations_new.append(data)
            except json.JSONDecodeError:
                pass

    print(f"  ✅ {len(evaluations_new)}件の評価データを読み込み")

    # 2. オリジナルの評価データを読み込み（比較用）
    print(f"\n📂 オリジナル評価データを読み込み中: {ORIGINAL_EVALUATIONS}")
    evaluations_old = []
    with open(ORIGINAL_EVALUATIONS, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                evaluations_old.append(data)
            except json.JSONDecodeError:
                pass

    print(f"  ✅ {len(evaluations_old)}件の評価データを読み込み")

    # 3. Popularityスコアを再計算
    print("\n📊 Popularityスコアを再計算中...")

    for eval_data in evaluations_new:
        # 新しいPopularityスコアを計算
        new_popularity = calculate_popularity_score(eval_data)
        old_popularity = eval_data.get('popularity_score', 0)

        eval_data['popularity_score_old'] = old_popularity
        eval_data['popularity_score'] = new_popularity
        eval_data['popularity_improvement'] = round(new_popularity - old_popularity, 2)

        # 総合スコアも再計算
        relevance = eval_data.get('relevance_score', 0)
        novelty = eval_data.get('novelty_score', 0)
        old_total = eval_data.get('total_score', 0)

        new_total = round((relevance + novelty + new_popularity) / 3, 2)
        eval_data['total_score_old'] = old_total
        eval_data['total_score'] = new_total
        eval_data['total_improvement'] = round(new_total - old_total, 2)

    # 4. 改善統計を計算
    print("\n📈 改善統計を計算中...")

    improved_items = [
        e for e in evaluations_new
        if e.get('popularity_improvement', 0) > 0
    ]

    comparison_data = {
        'phase': 'Phase 9',
        'timestamp': datetime.now().isoformat(),
        'total_items': len(evaluations_new),
        'improved_items': len(improved_items),
        'improvement_rate': len(improved_items) / len(evaluations_new) * 100,
        'statistics': {
            'old': {
                'avg_popularity': sum(e.get('popularity_score_old', 0) for e in evaluations_new) / len(evaluations_new),
                'avg_total': sum(e.get('total_score_old', 0) for e in evaluations_new) / len(evaluations_new),
                'score_70plus': len([e for e in evaluations_new if e.get('total_score_old', 0) >= 70]),
                'score_60plus': len([e for e in evaluations_new if e.get('total_score_old', 0) >= 60]),
            },
            'new': {
                'avg_popularity': sum(e.get('popularity_score', 0) for e in evaluations_new) / len(evaluations_new),
                'avg_total': sum(e.get('total_score', 0) for e in evaluations_new) / len(evaluations_new),
                'score_70plus': len([e for e in evaluations_new if e.get('total_score', 0) >= 70]),
                'score_60plus': len([e for e in evaluations_new if e.get('total_score', 0) >= 60]),
            }
        },
        'github_stats': {
            'total_with_github': len([e for e in evaluations_new if e.get('github_stars', 0) > 0 or e.get('max_github_stars', 0) > 0]),
            'from_direct_url': len([e for e in evaluations_new if e.get('github_stars', 0) > 0]),
            'from_article_extraction': len([e for e in evaluations_new if e.get('max_github_stars', 0) > 0]),
            'total_stars': sum(max(e.get('github_stars', 0), e.get('max_github_stars', 0)) for e in evaluations_new),
        },
        'top_improvements': []
    }

    # トップ10改善項目
    sorted_improvements = sorted(
        evaluations_new,
        key=lambda x: x.get('total_improvement', 0),
        reverse=True
    )[:10]

    for item in sorted_improvements:
        comparison_data['top_improvements'].append({
            'title': item.get('title', 'N/A'),
            'url': item.get('url', 'N/A'),
            'old_score': item.get('total_score_old', 0),
            'new_score': item.get('total_score', 0),
            'improvement': item.get('total_improvement', 0),
            'github_repos': item.get('github_repo_count', 0),
            'max_stars': max(item.get('github_stars', 0), item.get('max_github_stars', 0))
        })

    # 5. 結果を保存
    print(f"\n💾 比較結果を保存中: {OUTPUT_FILE}")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(comparison_data, f, indent=2, ensure_ascii=False)

    # 6. レポート表示
    print("\n" + "=" * 80)
    print("📊 Phase 9 再評価結果")
    print("=" * 80)

    stats_old = comparison_data['statistics']['old']
    stats_new = comparison_data['statistics']['new']
    github_stats = comparison_data['github_stats']

    print(f"\n【総合統計】")
    print(f"  総評価数: {comparison_data['total_items']}件")
    print(f"  改善件数: {comparison_data['improved_items']}件 ({comparison_data['improvement_rate']:.1f}%)")

    print(f"\n【スコア変化】")
    print(f"  平均Popularityスコア: {stats_old['avg_popularity']:.2f} → {stats_new['avg_popularity']:.2f} ({stats_new['avg_popularity'] - stats_old['avg_popularity']:+.2f})")
    print(f"  平均総合スコア: {stats_old['avg_total']:.2f} → {stats_new['avg_total']:.2f} ({stats_new['avg_total'] - stats_old['avg_total']:+.2f})")
    print(f"  70点以上: {stats_old['score_70plus']}件 → {stats_new['score_70plus']}件 ({stats_new['score_70plus'] - stats_old['score_70plus']:+d}件)")
    print(f"  60点以上: {stats_old['score_60plus']}件 → {stats_new['score_60plus']}件 ({stats_new['score_60plus'] - stats_old['score_60plus']:+d}件)")

    print(f"\n【GitHub統計】")
    print(f"  GitHub情報あり: {github_stats['total_with_github']}件")
    print(f"    - 直接URL: {github_stats['from_direct_url']}件")
    print(f"    - 記事抽出: {github_stats['from_article_extraction']}件")
    print(f"  総スター数: {github_stats['total_stars']:,}")

    print(f"\n【トップ5改善項目】")
    for i, item in enumerate(comparison_data['top_improvements'][:5], 1):
        print(f"\n  {i}. {item['title'][:60]}...")
        print(f"     スコア: {item['old_score']:.1f} → {item['new_score']:.1f} ({item['improvement']:+.1f})")
        print(f"     GitHubリポジトリ: {item['github_repos']}件")
        print(f"     最大スター数: {item['max_stars']:,}")

    print("\n" + "=" * 80)
    print("✅ Phase 9 再評価完了")
    print("=" * 80)
    print(f"\n結果ファイル: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
