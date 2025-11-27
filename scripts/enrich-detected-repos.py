#!/usr/bin/env python3
"""
Phase 9: 検出されたGitHubリポジトリの拡充スクリプト

Phase 8で検出した10件のGitHubリポジトリ情報をGitHub APIで取得し、
評価データに統合します。
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Dict, List

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.data_enrichment.github_enricher import GitHubEnricher

# データパス
TECH_CACHE = PROJECT_ROOT / ".tech_cache"
EXTRACTION_RESULTS = TECH_CACHE / "article_github_extraction_results.json"
ENRICHED_REPOS = TECH_CACHE / "enriched_detected_repos.json"


async def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 9: 検出されたGitHubリポジトリの拡充")
    print("=" * 80)

    # Phase 8の抽出結果を読み込み
    print(f"\n📂 Phase 8の抽出結果を読み込み中: {EXTRACTION_RESULTS}")
    with open(EXTRACTION_RESULTS, 'r', encoding='utf-8') as f:
        extraction_data = json.load(f)

    unique_repos = extraction_data['statistics']['unique_github_repos']
    print(f"\n📊 検出されたユニークリポジトリ数: {len(unique_repos)}件")

    # GitHub Enricherインスタンス作成
    enricher = GitHubEnricher()

    # 各リポジトリの情報を取得
    enriched_data = {
        'repositories': {},
        'statistics': {
            'total_repos': len(unique_repos),
            'enriched_successfully': 0,
            'enrichment_failed': 0,
            'total_stars': 0,
            'total_forks': 0,
            'total_watchers': 0
        }
    }

    print("\n" + "=" * 80)
    print("GitHub API でリポジトリ情報を取得中...")
    print("=" * 80)

    for i, repo_url in enumerate(unique_repos, 1):
        print(f"\n[{i}/{len(unique_repos)}] {repo_url}")

        repo_info = await enricher.enrich_url(repo_url)

        if repo_info and 'stars' in repo_info:
            enriched_data['repositories'][repo_url] = repo_info
            enriched_data['statistics']['enriched_successfully'] += 1
            enriched_data['statistics']['total_stars'] += repo_info.get('stars', 0)
            enriched_data['statistics']['total_forks'] += repo_info.get('forks', 0)
            enriched_data['statistics']['total_watchers'] += repo_info.get('watchers', 0)

            print(f"  ✅ 取得成功")
            print(f"     ⭐ Stars: {repo_info.get('stars', 0):,}")
            print(f"     🔱 Forks: {repo_info.get('forks', 0):,}")
            print(f"     👁️  Watchers: {repo_info.get('watchers', 0):,}")
            description = repo_info.get('description') or 'N/A'
            print(f"     📝 Description: {description[:60]}...")
        else:
            enriched_data['repositories'][repo_url] = {'error': 'Failed to fetch'}
            enriched_data['statistics']['enrichment_failed'] += 1
            print(f"  ❌ 取得失敗")

    await enricher.close()

    # 結果を保存
    print(f"\n💾 結果を保存中: {ENRICHED_REPOS}")
    with open(ENRICHED_REPOS, 'w', encoding='utf-8') as f:
        json.dump(enriched_data, f, indent=2, ensure_ascii=False)

    # 統計レポート
    print("\n" + "=" * 80)
    print("📊 拡充結果統計")
    print("=" * 80)

    stats = enriched_data['statistics']
    print(f"\n総リポジトリ数: {stats['total_repos']}件")
    print(f"拡充成功: {stats['enriched_successfully']}件")
    print(f"拡充失敗: {stats['enrichment_failed']}件")

    if stats['enriched_successfully'] > 0:
        print(f"\n【GitHub統計】")
        print(f"  総スター数: {stats['total_stars']:,}")
        print(f"  総フォーク数: {stats['total_forks']:,}")
        print(f"  総ウォッチャー数: {stats['total_watchers']:,}")
        print(f"  平均スター数: {stats['total_stars'] / stats['enriched_successfully']:.1f}")
        print(f"  平均フォーク数: {stats['total_forks'] / stats['enriched_successfully']:.1f}")

    # トップ5リポジトリ表示
    if enriched_data['repositories']:
        print("\n【スター数トップ5】")
        sorted_repos = sorted(
            [(url, data) for url, data in enriched_data['repositories'].items()
             if 'stars' in data],
            key=lambda x: x[1].get('stars', 0),
            reverse=True
        )[:5]

        for rank, (url, data) in enumerate(sorted_repos, 1):
            repo_name = url.replace('https://github.com/', '')
            print(f"\n  {rank}. {repo_name}")
            print(f"     ⭐ {data['stars']:,} stars")
            description = data.get('description') or 'N/A'
            print(f"     📝 {description[:60]}...")

    print("\n" + "=" * 80)
    print("✅ Phase 9 - リポジトリ拡充完了")
    print("=" * 80)
    print(f"\n結果ファイル: {ENRICHED_REPOS}")


if __name__ == "__main__":
    asyncio.run(main())
