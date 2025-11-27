#!/usr/bin/env python3
"""
Phase 10: GitHub Search API統合スクリプト

GitHub Search APIを使って、Claude/Anthropic関連のリポジトリを
直接検索・収集し、評価データに追加します。

これにより、記事抽出の限界（9.3%）を超えて、GitHubプロジェクトを
直接発見できます。
"""

import os
import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Set
from dotenv import load_dotenv
import aiohttp

# 環境変数読み込み
load_dotenv()

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# GitHub API設定
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN") or os.getenv("GITHUB_PAT")
GITHUB_API_BASE = "https://api.github.com"

# 出力ファイル
OUTPUT_FILE = TECH_CACHE / "github_search_discoveries.json"

# レート制限対策
RATE_LIMIT_DELAY = 2.0  # 秒


class GitHubSearchDiscovery:
    """GitHub Search APIを使った発見システム"""

    def __init__(self, github_token: str):
        self.github_token = github_token
        self.session: aiohttp.ClientSession = None
        self.discovered_repos: Set[str] = set()

    async def _init_session(self):
        """セッション初期化"""
        if not self.session:
            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github.v3+json"
            }
            self.session = aiohttp.ClientSession(headers=headers)

    async def close(self):
        """セッションクローズ"""
        if self.session:
            await self.session.close()

    async def search_repositories(
        self,
        query: str,
        max_results: int = 100,
        sort: str = "stars",
        order: str = "desc"
    ) -> List[Dict]:
        """
        GitHub Search APIでリポジトリを検索

        Args:
            query: 検索クエリ
            max_results: 最大結果数
            sort: ソート基準（stars, forks, updated）
            order: ソート順（desc, asc）

        Returns:
            リポジトリ情報のリスト
        """
        await self._init_session()

        results = []
        per_page = 30  # GitHub APIの推奨値
        page = 1

        while len(results) < max_results:
            url = f"{GITHUB_API_BASE}/search/repositories"
            params = {
                "q": query,
                "sort": sort,
                "order": order,
                "per_page": per_page,
                "page": page
            }

            print(f"  🔍 検索中: ページ {page} ({len(results)}/{max_results}件)")

            try:
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        items = data.get("items", [])

                        if not items:
                            break

                        for item in items:
                            if len(results) >= max_results:
                                break

                            repo_url = item["html_url"]
                            if repo_url not in self.discovered_repos:
                                results.append({
                                    "url": repo_url,
                                    "name": item["full_name"],
                                    "description": item.get("description"),
                                    "stars": item["stargazers_count"],
                                    "forks": item["forks_count"],
                                    "watchers": item["watchers_count"],
                                    "language": item.get("language"),
                                    "topics": item.get("topics", []),
                                    "created_at": item["created_at"],
                                    "updated_at": item["updated_at"],
                                    "homepage": item.get("homepage"),
                                    "license": item.get("license", {}).get("name") if item.get("license") else None
                                })
                                self.discovered_repos.add(repo_url)

                        page += 1

                        # レート制限対策
                        await asyncio.sleep(RATE_LIMIT_DELAY)
                    elif response.status == 403:
                        print(f"  ⚠️  レート制限に達しました")
                        break
                    else:
                        print(f"  ❌ エラー: {response.status}")
                        break
            except Exception as e:
                print(f"  ❌ 例外: {e}")
                break

        return results


async def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 10: GitHub Search API統合")
    print("=" * 80)

    if not GITHUB_TOKEN:
        print("\n❌ GITHUB_TOKEN が設定されていません")
        print("   .env ファイルまたは環境変数を確認してください")
        return

    print(f"\n✅ GitHub Token: {GITHUB_TOKEN[:10]}...")

    # GitHub Search Discovery初期化
    discovery = GitHubSearchDiscovery(GITHUB_TOKEN)

    # 検索クエリ定義
    search_queries = [
        {
            "name": "claude-topic",
            "query": "topic:claude stars:>5",
            "description": "topic:claudeで5スター以上",
            "max_results": 100
        },
        {
            "name": "anthropic-topic",
            "query": "topic:anthropic stars:>5",
            "description": "topic:anthropicで5スター以上",
            "max_results": 50
        },
        {
            "name": "claude-code",
            "query": "claude-code in:name,description stars:>3",
            "description": "claude-codeを含む（3スター以上）",
            "max_results": 50
        },
        {
            "name": "claude-ai",
            "query": "claude ai in:name,description stars:>10 language:python",
            "description": "claude aiを含むPythonプロジェクト（10スター以上）",
            "max_results": 50
        },
        {
            "name": "mcp-server",
            "query": "mcp server claude in:name,description stars:>3",
            "description": "MCPサーバー関連",
            "max_results": 30
        }
    ]

    all_results = {}
    total_discovered = 0

    print("\n" + "=" * 80)
    print("GitHub Search APIで検索中...")
    print("=" * 80)

    for query_config in search_queries:
        print(f"\n📊 クエリ: {query_config['name']}")
        print(f"   説明: {query_config['description']}")
        print(f"   検索式: {query_config['query']}")

        results = await discovery.search_repositories(
            query=query_config['query'],
            max_results=query_config['max_results']
        )

        all_results[query_config['name']] = {
            'query': query_config['query'],
            'description': query_config['description'],
            'count': len(results),
            'repositories': results
        }

        total_discovered += len(results)
        print(f"   ✅ {len(results)}件のリポジトリを発見")

    await discovery.close()

    # 統計情報
    unique_repos = len(discovery.discovered_repos)
    total_stars = sum(
        repo['stars']
        for query_results in all_results.values()
        for repo in query_results['repositories']
    )

    # 結果を保存
    output_data = {
        'created_at': datetime.now().isoformat(),
        'total_discovered': total_discovered,
        'unique_repositories': unique_repos,
        'total_stars': total_stars,
        'queries': all_results
    }

    print(f"\n💾 結果を保存中: {OUTPUT_FILE}")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    # 統計レポート
    print("\n" + "=" * 80)
    print("📊 発見統計")
    print("=" * 80)

    print(f"\n総発見数: {total_discovered}件")
    print(f"ユニークリポジトリ数: {unique_repos}件")
    print(f"総スター数: {total_stars:,}")
    print(f"平均スター数: {total_stars/unique_repos if unique_repos > 0 else 0:.1f}")

    # クエリ別統計
    print(f"\n【クエリ別統計】")
    for query_name, query_data in all_results.items():
        print(f"  {query_name}: {query_data['count']}件")

    # スター数トップ10
    all_repos_list = []
    for query_results in all_results.values():
        all_repos_list.extend(query_results['repositories'])

    # URLでユニーク化
    unique_repos_dict = {}
    for repo in all_repos_list:
        if repo['url'] not in unique_repos_dict:
            unique_repos_dict[repo['url']] = repo

    sorted_repos = sorted(
        unique_repos_dict.values(),
        key=lambda x: x['stars'],
        reverse=True
    )[:10]

    print(f"\n【スター数トップ10】")
    for i, repo in enumerate(sorted_repos, 1):
        print(f"\n  {i}. {repo['name']}")
        print(f"     ⭐ {repo['stars']:,} stars")
        print(f"     📝 {repo['description'][:60] if repo['description'] else 'N/A'}...")

    print("\n" + "=" * 80)
    print("✅ Phase 10 - GitHub Search API統合完了")
    print("=" * 80)
    print(f"\n結果ファイル: {OUTPUT_FILE}")
    print(f"\n次のステップ: 発見したリポジトリを評価データに追加")


if __name__ == "__main__":
    asyncio.run(main())
