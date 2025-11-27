#!/usr/bin/env python3
"""
Phase 11: 統合データの再評価

Phase 11で統合したデータを再評価し、
Phase 5-10との比較統計を生成します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List
from collections import defaultdict

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# 入力ファイル
PHASE11_INTEGRATED = TECH_CACHE / "auto_evaluations_phase11.jsonl"
ORIGINAL_EVALUATIONS = TECH_CACHE / "auto_evaluations.jsonl"

# 出力ファイル
OUTPUT_FILE = TECH_CACHE / "phase11_final_comparison.json"


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 11: 統合データの再評価と比較")
    print("=" * 80)

    # 1. Phase 11統合データを読み込み
    print(f"\n📂 Phase 11統合データを読み込み中: {PHASE11_INTEGRATED}")

    if not PHASE11_INTEGRATED.exists():
        print(f"\n❌ エラー: {PHASE11_INTEGRATED} が見つかりません")
        return

    phase11_evaluations = []
    with open(PHASE11_INTEGRATED, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                phase11_evaluations.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    print(f"  ✅ {len(phase11_evaluations)}件の評価データを読み込み")

    # 2. オリジナル評価データを読み込み（比較用）
    print(f"\n📂 オリジナル評価データを読み込み中: {ORIGINAL_EVALUATIONS}")

    original_evaluations = []
    if ORIGINAL_EVALUATIONS.exists():
        with open(ORIGINAL_EVALUATIONS, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    original_evaluations.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    print(f"  ✅ {len(original_evaluations)}件のオリジナルデータを読み込み")

    # 3. 統計情報を計算
    print("\n📊 統計情報を計算中...")

    # Phase 11統計
    phase11_stats = {
        "total": len(phase11_evaluations),
        "with_github": sum(1 for e in phase11_evaluations if e.get("github_url") or e.get("github_stars", 0) > 0),
        "high_quality": sum(1 for e in phase11_evaluations if e.get("is_high_quality", False)),
        "medium_quality": sum(1 for e in phase11_evaluations if e.get("is_medium_quality", False)),
        "official": sum(1 for e in phase11_evaluations if e.get("is_official", False)),
        "total_github_stars": sum(e.get("github_stars", 0) for e in phase11_evaluations),
        "average_score": round(sum(e.get("total_score", 0) for e in phase11_evaluations if "total_score" in e) / len([e for e in phase11_evaluations if "total_score" in e]), 2) if phase11_evaluations else 0
    }

    # オリジナル統計
    original_stats = {
        "total": len(original_evaluations),
        "with_github": sum(1 for e in original_evaluations if e.get("github_url") or e.get("github_stars", 0) > 0),
        "total_github_stars": sum(e.get("github_stars", 0) for e in original_evaluations)
    }

    # ソース別統計（Phase 11）
    source_stats = defaultdict(lambda: {"count": 0, "high_quality": 0})
    for evaluation in phase11_evaluations:
        source = evaluation.get("source", "unknown")
        source_stats[source]["count"] += 1
        if evaluation.get("is_high_quality", False):
            source_stats[source]["high_quality"] += 1

    # 4. 比較レポート作成
    comparison = {
        "phase": "Phase 11 Final Comparison",
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "phase_5_10": {
                "total_evaluations": original_stats["total"],
                "github_repos": original_stats["with_github"],
                "github_coverage": round(original_stats["with_github"] / original_stats["total"] * 100, 2) if original_stats["total"] > 0 else 0,
                "total_stars": original_stats["total_github_stars"]
            },
            "phase_11": {
                "total_evaluations": phase11_stats["total"],
                "github_repos": phase11_stats["with_github"],
                "github_coverage": round(phase11_stats["with_github"] / phase11_stats["total"] * 100, 2) if phase11_stats["total"] > 0 else 0,
                "total_stars": phase11_stats["total_github_stars"],
                "high_quality": phase11_stats["high_quality"],
                "medium_quality": phase11_stats["medium_quality"],
                "official_repos": phase11_stats["official"],
                "average_score": phase11_stats["average_score"]
            },
            "improvement": {
                "total_evaluations": phase11_stats["total"] - original_stats["total"],
                "github_repos": phase11_stats["with_github"] - original_stats["with_github"],
                "total_stars": phase11_stats["total_github_stars"] - original_stats["total_github_stars"],
                "github_coverage_change": round(
                    (phase11_stats["with_github"] / phase11_stats["total"] * 100 if phase11_stats["total"] > 0 else 0) -
                    (original_stats["with_github"] / original_stats["total"] * 100 if original_stats["total"] > 0 else 0),
                    2
                )
            }
        },
        "source_breakdown": dict(source_stats),
        "quality_distribution": {
            "high_quality": phase11_stats["high_quality"],
            "medium_quality": phase11_stats["medium_quality"],
            "low_quality": phase11_stats["total"] - phase11_stats["high_quality"] - phase11_stats["medium_quality"]
        }
    }

    # トップ10リポジトリ
    github_repos = [e for e in phase11_evaluations if e.get("github_stars", 0) > 0]
    sorted_repos = sorted(github_repos, key=lambda x: x.get("github_stars", 0), reverse=True)[:10]

    comparison["top_repositories"] = [
        {
            "name": repo.get("title", "N/A"),
            "url": repo.get("github_url") or repo.get("url"),
            "stars": repo.get("github_stars", 0),
            "total_score": repo.get("total_score", 0),
            "language": repo.get("github_language"),
            "is_high_quality": repo.get("is_high_quality", False)
        }
        for repo in sorted_repos
    ]

    # 5. 結果を保存
    print(f"\n💾 比較結果を保存中: {OUTPUT_FILE}")

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False)

    # 6. レポート表示
    print("\n" + "=" * 80)
    print("📊 Phase 5-11 総合比較結果")
    print("=" * 80)

    print(f"\n【Phase 5-10の結果】")
    print(f"  総評価データ数: {comparison['summary']['phase_5_10']['total_evaluations']}件")
    print(f"  GitHub情報あり: {comparison['summary']['phase_5_10']['github_repos']}件 ({comparison['summary']['phase_5_10']['github_coverage']:.1f}%)")
    print(f"  総スター数: {comparison['summary']['phase_5_10']['total_stars']:,}")

    print(f"\n【Phase 11の結果】")
    print(f"  総評価データ数: {comparison['summary']['phase_11']['total_evaluations']}件")
    print(f"  GitHub情報あり: {comparison['summary']['phase_11']['github_repos']}件 ({comparison['summary']['phase_11']['github_coverage']:.1f}%)")
    print(f"  総スター数: {comparison['summary']['phase_11']['total_stars']:,}")
    print(f"  高品質（70%以上）: {comparison['summary']['phase_11']['high_quality']}件")
    print(f"  中品質（60-70%）: {comparison['summary']['phase_11']['medium_quality']}件")
    print(f"  公式リポジトリ: {comparison['summary']['phase_11']['official_repos']}件")
    print(f"  平均スコア: {comparison['summary']['phase_11']['average_score']:.2f}/60")

    print(f"\n【Phase 5-10 → Phase 11 改善効果】")
    print(f"  評価データ増加: +{comparison['summary']['improvement']['total_evaluations']}件")
    print(f"  GitHub情報増加: +{comparison['summary']['improvement']['github_repos']}件")
    print(f"  総スター数増加: +{comparison['summary']['improvement']['total_stars']:,}")
    print(f"  GitHub カバレッジ変化: {comparison['summary']['improvement']['github_coverage_change']:+.2f}%")

    print(f"\n【ソース別内訳】")
    for source, stats in comparison["source_breakdown"].items():
        print(f"  {source}:")
        print(f"    件数: {stats['count']}件")
        print(f"    高品質: {stats['high_quality']}件")

    print(f"\n【品質分布】")
    print(f"  高品質（70%以上）: {comparison['quality_distribution']['high_quality']}件")
    print(f"  中品質（60-70%）: {comparison['quality_distribution']['medium_quality']}件")
    print(f"  低品質（60%未満）: {comparison['quality_distribution']['low_quality']}件")

    print(f"\n【トップ10リポジトリ（スター数順）】")
    for i, repo in enumerate(comparison["top_repositories"], 1):
        quality_mark = "⭐" if repo["is_high_quality"] else ""
        print(f"\n  {i}. {repo['name']} {quality_mark}")
        print(f"     スター: {repo['stars']:,} | スコア: {repo['total_score']:.1f}/60")
        print(f"     言語: {repo['language']} | URL: {repo['url']}")

    print("\n" + "=" * 80)
    print("✅ Phase 11 - 再評価完了")
    print("=" * 80)
    print(f"\n結果ファイル: {OUTPUT_FILE}")
    print(f"\n次のステップ: Phase 11完了レポート作成")


if __name__ == "__main__":
    main()
