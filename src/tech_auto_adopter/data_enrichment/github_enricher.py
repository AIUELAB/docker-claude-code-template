#!/usr/bin/env python3
"""
GitHub データ拡充モジュール
GitHubリポジトリのメタデータ（スター数、フォーク数、Issue数等）を取得
"""

import os
import re
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from pathlib import Path
import json

import aiohttp
from dotenv import load_dotenv

# 環境変数読み込み
load_dotenv()

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
CACHE_DIR = PROJECT_ROOT / ".tech_cache"
GITHUB_CACHE = CACHE_DIR / "github_metadata_cache.json"

# GitHub API設定
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN") or os.getenv("GITHUB_PAT")
GITHUB_API_BASE = "https://api.github.com"

# レート制限対策
RATE_LIMIT_DELAY = 1.0  # 秒（API呼び出し間隔）
CACHE_TTL = timedelta(days=7)  # キャッシュの有効期限


class GitHubEnricher:
    """GitHub データ拡充クラス"""

    def __init__(self, github_token: Optional[str] = None):
        """
        初期化

        Args:
            github_token: GitHub Personal Access Token
        """
        self.github_token = github_token or GITHUB_TOKEN
        if not self.github_token:
            raise ValueError("GITHUB_TOKEN が設定されていません (.env ファイルを確認)")

        self.session: Optional[aiohttp.ClientSession] = None
        self.cache: Dict[str, Any] = {}
        self.rate_limit_remaining = 5000
        self.rate_limit_reset_at: Optional[datetime] = None

        # キャッシュ読み込み
        self._load_cache()

    def _load_cache(self):
        """キャッシュファイルを読み込み"""
        if GITHUB_CACHE.exists():
            try:
                with open(GITHUB_CACHE, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
                print(f"✅ GitHubキャッシュ読み込み: {len(self.cache)}件")
            except Exception as e:
                print(f"⚠️  キャッシュ読み込みエラー: {e}")
                self.cache = {}
        else:
            print("📝 新規GitHubキャッシュを作成")
            self.cache = {}

    def _save_cache(self):
        """キャッシュファイルに保存"""
        try:
            GITHUB_CACHE.parent.mkdir(exist_ok=True)
            with open(GITHUB_CACHE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  キャッシュ保存エラー: {e}")

    def extract_github_repo_info(self, url: str) -> Optional[Dict[str, str]]:
        """
        URLからGitHubリポジトリ情報を抽出

        Args:
            url: GitHub URL (リポジトリ、Commit、Issue、PR等)

        Returns:
            {"owner": "...", "repo": "..."} or None
        """
        # パターン: https://github.com/owner/repo/...
        # Commit、Issue、PR、Discussionsなど全てに対応
        pattern = r'https?://github\.com/([^/]+)/([^/]+)'
        match = re.search(pattern, url)

        if match:
            owner, repo = match.groups()
            # .git 拡張子を削除
            repo = repo.replace('.git', '')
            # URLパラメータを削除
            repo = repo.split('?')[0].split('#')[0]
            return {"owner": owner, "repo": repo}

        return None

    async def _init_session(self):
        """aiohttp セッション初期化"""
        if self.session is None:
            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github.v3+json"
            }
            self.session = aiohttp.ClientSession(headers=headers)

    async def _close_session(self):
        """aiohttp セッション終了"""
        if self.session:
            await self.session.close()
            self.session = None

    async def _check_rate_limit(self):
        """レート制限をチェック"""
        if self.rate_limit_remaining < 10:
            if self.rate_limit_reset_at:
                wait_seconds = (self.rate_limit_reset_at - datetime.now()).total_seconds()
                if wait_seconds > 0:
                    print(f"⏳ レート制限待機: {wait_seconds:.0f}秒")
                    await asyncio.sleep(wait_seconds + 5)

        # API呼び出し間隔を設定
        await asyncio.sleep(RATE_LIMIT_DELAY)

    async def fetch_repo_metadata(self, owner: str, repo: str) -> Optional[Dict[str, Any]]:
        """
        GitHubリポジトリのメタデータを取得

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名

        Returns:
            メタデータ辞書 or None
        """
        cache_key = f"{owner}/{repo}"

        # キャッシュチェック
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            cached_at = datetime.fromisoformat(cached_data.get("cached_at", "2000-01-01"))
            if datetime.now() - cached_at < CACHE_TTL:
                print(f"💾 キャッシュヒット: {cache_key}")
                return cached_data.get("metadata")

        # セッション初期化
        await self._init_session()

        # レート制限チェック
        await self._check_rate_limit()

        # GitHub API 呼び出し
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"

        try:
            async with self.session.get(url) as response:
                # レート制限情報を更新
                self.rate_limit_remaining = int(response.headers.get("X-RateLimit-Remaining", 5000))
                reset_timestamp = int(response.headers.get("X-RateLimit-Reset", 0))
                if reset_timestamp:
                    self.rate_limit_reset_at = datetime.fromtimestamp(reset_timestamp)

                if response.status == 200:
                    data = await response.json()

                    metadata = {
                        "stars": data.get("stargazers_count", 0),
                        "forks": data.get("forks_count", 0),
                        "watchers": data.get("watchers_count", 0),
                        "open_issues": data.get("open_issues_count", 0),
                        "language": data.get("language", ""),
                        "description": data.get("description", ""),
                        "created_at": data.get("created_at", ""),
                        "updated_at": data.get("updated_at", ""),
                        "pushed_at": data.get("pushed_at", ""),
                        "size": data.get("size", 0),
                        "default_branch": data.get("default_branch", "main"),
                        "license": data.get("license", {}).get("name", "") if data.get("license") else "",
                        "topics": data.get("topics", []),
                        "has_wiki": data.get("has_wiki", False),
                        "has_discussions": data.get("has_discussions", False),
                        "archived": data.get("archived", False),
                    }

                    # キャッシュに保存
                    self.cache[cache_key] = {
                        "metadata": metadata,
                        "cached_at": datetime.now().isoformat()
                    }
                    self._save_cache()

                    print(f"✅ 取得成功: {cache_key} (⭐{metadata['stars']})")
                    return metadata

                elif response.status == 404:
                    print(f"❌ リポジトリが見つかりません: {cache_key}")
                    return None

                elif response.status == 403:
                    print(f"🚫 レート制限またはアクセス拒否: {cache_key}")
                    return None

                else:
                    print(f"⚠️  APIエラー ({response.status}): {cache_key}")
                    return None

        except Exception as e:
            print(f"❌ 取得エラー: {cache_key} - {e}")
            return None

    async def enrich_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        URLからGitHubメタデータを取得

        Args:
            url: GitHub URL

        Returns:
            メタデータ辞書 or None
        """
        repo_info = self.extract_github_repo_info(url)
        if not repo_info:
            return None

        return await self.fetch_repo_metadata(
            owner=repo_info["owner"],
            repo=repo_info["repo"]
        )

    async def enrich_batch(self, urls: list[str]) -> Dict[str, Optional[Dict[str, Any]]]:
        """
        複数URLのメタデータを一括取得

        Args:
            urls: GitHub URLs のリスト

        Returns:
            {url: metadata} の辞書
        """
        results = {}

        for url in urls:
            metadata = await self.enrich_url(url)
            results[url] = metadata

        return results

    async def close(self):
        """リソースのクリーンアップ"""
        await self._close_session()
        self._save_cache()


async def test_github_enricher():
    """テスト関数"""
    print("=" * 80)
    print("GitHub データ拡充テスト")
    print("=" * 80)

    enricher = GitHubEnricher()

    # テストURL
    test_urls = [
        "https://github.com/anthropics/anthropic-sdk-python",
        "https://github.com/openai/openai-python",
        "https://github.com/microsoft/vscode",
    ]

    print(f"\n📊 {len(test_urls)}件のリポジトリをテスト中...\n")

    results = await enricher.enrich_batch(test_urls)

    # 結果表示
    for url, metadata in results.items():
        print(f"\n{'='*80}")
        print(f"URL: {url}")
        if metadata:
            print(f"⭐ Stars: {metadata['stars']:,}")
            print(f"🍴 Forks: {metadata['forks']:,}")
            print(f"📝 Issues: {metadata['open_issues']:,}")
            print(f"🔤 Language: {metadata['language']}")
            print(f"📅 Updated: {metadata['updated_at']}")
        else:
            print("❌ メタデータ取得失敗")

    await enricher.close()

    print("\n" + "=" * 80)
    print("✅ テスト完了")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_github_enricher())
