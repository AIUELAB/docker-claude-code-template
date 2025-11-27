#!/usr/bin/env python3
"""
Phase 9: 拡充されたリポジトリ情報を評価データに統合

Phase 9で取得したGitHub情報を評価データ(auto_evaluations.jsonl)に
追加し、記事URLとGitHubリポジトリのマッピングを作成します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# 入力ファイル
EXTRACTION_RESULTS = TECH_CACHE / "article_github_extraction_results.json"
ENRICHED_REPOS = TECH_CACHE / "enriched_detected_repos.json"
EVALUATIONS_JSONL = TECH_CACHE / "auto_evaluations.jsonl"

# 出力ファイル
INTEGRATED_REPOS_MAP = TECH_CACHE / "article_github_mapping.json"
NEW_EVALUATIONS = TECH_CACHE / "auto_evaluations_with_repos.jsonl"


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 9: 拡充リポジトリ情報の評価データ統合")
    print("=" * 80)

    # 1. Phase 8の抽出結果を読み込み
    print(f"\n📂 Phase 8の抽出結果を読み込み中: {EXTRACTION_RESULTS}")
    with open(EXTRACTION_RESULTS, 'r', encoding='utf-8') as f:
        extraction_data = json.load(f)

    # 2. Phase 9の拡充結果を読み込み
    print(f"📂 Phase 9の拡充結果を読み込み中: {ENRICHED_REPOS}")
    with open(ENRICHED_REPOS, 'r', encoding='utf-8') as f:
        enriched_data = json.load(f)

    # 3. 記事URL → GitHubリポジトリのマッピングを作成
    print("\n🔗 記事URLとGitHubリポジトリのマッピングを作成中...")
    article_to_repos: Dict[str, List[Dict]] = {}

    for category in ['reddit', 'qiita', 'zenn']:
        for article_url, article_data in extraction_data.get(category, {}).items():
            github_urls = article_data.get('github_urls', [])

            repos_info = []
            for repo_url in github_urls:
                if repo_url in enriched_data['repositories']:
                    repo_data = enriched_data['repositories'][repo_url]
                    if 'error' not in repo_data:
                        repos_info.append({
                            'url': repo_url,
                            'stars': repo_data.get('stars', 0),
                            'forks': repo_data.get('forks', 0),
                            'watchers': repo_data.get('watchers', 0),
                            'description': repo_data.get('description'),
                            'language': repo_data.get('language'),
                            'topics': repo_data.get('topics', [])
                        })

            if repos_info:
                article_to_repos[article_url] = repos_info

    print(f"  ✅ {len(article_to_repos)}件の記事URLにGitHubリポジトリをマッピング")

    # 4. マッピング結果を保存
    mapping_data = {
        'created_at': datetime.now().isoformat(),
        'total_articles_with_repos': len(article_to_repos),
        'total_repos': sum(len(repos) for repos in article_to_repos.values()),
        'mapping': article_to_repos
    }

    print(f"\n💾 マッピング結果を保存中: {INTEGRATED_REPOS_MAP}")
    with open(INTEGRATED_REPOS_MAP, 'w', encoding='utf-8') as f:
        json.dump(mapping_data, f, indent=2, ensure_ascii=False)

    # 5. 既存の評価データを読み込み、GitHubリポジトリ情報を追加
    print(f"\n📂 既存の評価データを読み込み中: {EVALUATIONS_JSONL}")
    evaluations = []
    with open(EVALUATIONS_JSONL, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                evaluations.append(data)
            except json.JSONDecodeError:
                pass

    print(f"  ✅ {len(evaluations)}件の評価データを読み込み")

    # 6. 評価データにGitHubリポジトリ情報を追加
    print("\n🔗 評価データにGitHubリポジトリ情報を追加中...")
    updated_count = 0
    github_url_count = 0

    for eval_data in evaluations:
        url = eval_data.get('url', '')

        # 記事URLからGitHubリポジトリを検索
        if url in article_to_repos:
            repos = article_to_repos[url]
            eval_data['detected_github_repos'] = repos
            eval_data['has_github_repos'] = True
            eval_data['github_repo_count'] = len(repos)

            # Popularityスコア計算用の最大スター数を追加
            max_stars = max(repo['stars'] for repo in repos) if repos else 0
            eval_data['max_github_stars'] = max_stars

            updated_count += 1
            github_url_count += len(repos)

    print(f"  ✅ {updated_count}件の評価データを更新")
    print(f"  ✅ {github_url_count}個のGitHubリポジトリ情報を追加")

    # 7. 更新された評価データを保存
    print(f"\n💾 更新された評価データを保存中: {NEW_EVALUATIONS}")
    with open(NEW_EVALUATIONS, 'w', encoding='utf-8') as f:
        for eval_data in evaluations:
            f.write(json.dumps(eval_data, ensure_ascii=False) + '\n')

    # 8. 統計レポート
    print("\n" + "=" * 80)
    print("📊 統合結果統計")
    print("=" * 80)

    print(f"\n総評価データ数: {len(evaluations)}件")
    print(f"GitHubリポジトリ追加: {updated_count}件 ({updated_count/len(evaluations)*100:.1f}%)")
    print(f"総GitHubリポジトリ数: {github_url_count}個")

    # スター数統計
    all_stars = [
        repo['stars']
        for eval_data in evaluations
        if 'detected_github_repos' in eval_data
        for repo in eval_data['detected_github_repos']
    ]

    if all_stars:
        print(f"\n【GitHubスター数統計】")
        print(f"  総スター数: {sum(all_stars):,}")
        print(f"  平均スター数: {sum(all_stars)/len(all_stars):.1f}")
        print(f"  最大スター数: {max(all_stars):,}")
        print(f"  最小スター数: {min(all_stars):,}")

    print("\n" + "=" * 80)
    print("✅ Phase 9 - 拡充データ統合完了")
    print("=" * 80)
    print(f"\n出力ファイル:")
    print(f"  - マッピング: {INTEGRATED_REPOS_MAP}")
    print(f"  - 更新評価データ: {NEW_EVALUATIONS}")
    print(f"\n次のステップ: 再評価スクリプト実行")


if __name__ == "__main__":
    main()
