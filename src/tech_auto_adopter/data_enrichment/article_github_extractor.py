#!/usr/bin/env python3
"""
記事中のGitHubリンク抽出モジュール
Reddit、Qiita、Zenn等の記事からGitHubリポジトリURLを抽出
"""

import asyncio
import re
from typing import Optional, List, Set
from datetime import datetime, timedelta
from pathlib import Path
import json

import aiohttp
from bs4 import BeautifulSoup

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
CACHE_DIR = PROJECT_ROOT / ".tech_cache"
ARTICLE_CACHE = CACHE_DIR / "article_github_links_cache.json"

# キャッシュ設定
CACHE_TTL = timedelta(days=7)  # 記事は更新されにくいので7日間
REQUEST_DELAY = 1.0  # リクエスト間隔（秒）


class ArticleGitHubExtractor:
    """記事中のGitHubリンク抽出クラス"""

    def __init__(self):
        """初期化"""
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache: dict = {}

        # キャッシュ読み込み
        self._load_cache()

    def _load_cache(self):
        """キャッシュファイルを読み込み"""
        if ARTICLE_CACHE.exists():
            try:
                with open(ARTICLE_CACHE, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
                print(f"✅ 記事GitHubリンクキャッシュ読み込み: {len(self.cache)}件")
            except Exception as e:
                print(f"⚠️  キャッシュ読み込みエラー: {e}")
                self.cache = {}
        else:
            print("📝 新規記事GitHubリンクキャッシュを作成")
            self.cache = {}

    def _save_cache(self):
        """キャッシュファイルに保存"""
        try:
            ARTICLE_CACHE.parent.mkdir(exist_ok=True)
            with open(ARTICLE_CACHE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  キャッシュ保存エラー: {e}")

    def _is_cache_valid(self, url: str) -> bool:
        """キャッシュが有効かチェック"""
        if url not in self.cache:
            return False

        cached_at = datetime.fromisoformat(self.cache[url].get("cached_at", "2000-01-01"))
        return datetime.now() - cached_at < CACHE_TTL

    async def _init_session(self):
        """aiohttp セッション初期化"""
        if self.session is None:
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
            }
            self.session = aiohttp.ClientSession(headers=headers)

    async def _close_session(self):
        """aiohttp セッション終了"""
        if self.session:
            await self.session.close()
            self.session = None

    def extract_github_urls_from_text(self, text: str) -> Set[str]:
        """
        テキストからGitHubリポジトリURLを抽出

        Args:
            text: 抽出対象のテキスト

        Returns:
            GitHubリポジトリURLのセット
        """
        github_urls = set()

        # パターン1: https://github.com/owner/repo
        pattern1 = r'https?://github\.com/([^/\s]+)/([^/\s]+)'
        matches = re.findall(pattern1, text)

        for owner, repo in matches:
            # 不要なパスを削除
            repo = repo.split('?')[0].split('#')[0].split('/')[0]
            repo = repo.replace('.git', '')

            # 除外パターン（GitHubのメタページ等）
            if owner.lower() in ['topics', 'search', 'trending', 'explore', 'marketplace']:
                continue

            # リポジトリURLを構築
            repo_url = f"https://github.com/{owner}/{repo}"
            github_urls.add(repo_url)

        return github_urls

    async def fetch_article_html(self, url: str) -> Optional[str]:
        """
        記事のHTMLを取得

        Args:
            url: 記事URL

        Returns:
            HTML文字列 or None
        """
        # セッション初期化
        await self._init_session()

        # リクエスト間隔
        await asyncio.sleep(REQUEST_DELAY)

        try:
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    html = await response.text()
                    return html
                else:
                    print(f"⚠️  記事取得エラー ({response.status}): {url}")
                    return None

        except asyncio.TimeoutError:
            print(f"⏱️  タイムアウト: {url}")
            return None
        except Exception as e:
            print(f"❌ 記事取得エラー: {url} - {e}")
            return None

    async def extract_from_reddit(self, url: str) -> Set[str]:
        """
        Reddit記事からGitHubリンクを抽出

        Args:
            url: Reddit記事URL

        Returns:
            GitHubリポジトリURLのセット
        """
        # キャッシュチェック
        if self._is_cache_valid(url):
            print(f"💾 キャッシュヒット: {url}")
            return set(self.cache[url].get("github_urls", []))

        html = await self.fetch_article_html(url)
        if not html:
            return set()

        soup = BeautifulSoup(html, 'html.parser')

        # Redditの投稿本文とコメントからテキストを抽出
        text_content = soup.get_text()

        # GitHubリンクを抽出
        github_urls = self.extract_github_urls_from_text(text_content)

        # キャッシュに保存
        self.cache[url] = {
            "github_urls": list(github_urls),
            "source": "reddit",
            "cached_at": datetime.now().isoformat()
        }
        self._save_cache()

        if github_urls:
            print(f"✅ Reddit取得成功: {url} ({len(github_urls)}件のGitHubリンク)")
        else:
            print(f"📭 Reddit取得: {url} (GitHubリンクなし)")

        return github_urls

    async def extract_from_qiita(self, url: str) -> Set[str]:
        """
        Qiita記事からGitHubリンクを抽出

        Args:
            url: Qiita記事URL

        Returns:
            GitHubリポジトリURLのセット
        """
        # キャッシュチェック
        if self._is_cache_valid(url):
            print(f"💾 キャッシュヒット: {url}")
            return set(self.cache[url].get("github_urls", []))

        html = await self.fetch_article_html(url)
        if not html:
            return set()

        soup = BeautifulSoup(html, 'html.parser')

        # Qiitaの記事本文からテキストを抽出
        text_content = soup.get_text()

        # GitHubリンクを抽出
        github_urls = self.extract_github_urls_from_text(text_content)

        # キャッシュに保存
        self.cache[url] = {
            "github_urls": list(github_urls),
            "source": "qiita",
            "cached_at": datetime.now().isoformat()
        }
        self._save_cache()

        if github_urls:
            print(f"✅ Qiita取得成功: {url} ({len(github_urls)}件のGitHubリンク)")
        else:
            print(f"📭 Qiita取得: {url} (GitHubリンクなし)")

        return github_urls

    async def extract_from_zenn(self, url: str) -> Set[str]:
        """
        Zenn記事からGitHubリンクを抽出

        Args:
            url: Zenn記事URL

        Returns:
            GitHubリポジトリURLのセット
        """
        # キャッシュチェック
        if self._is_cache_valid(url):
            print(f"💾 キャッシュヒット: {url}")
            return set(self.cache[url].get("github_urls", []))

        html = await self.fetch_article_html(url)
        if not html:
            return set()

        soup = BeautifulSoup(html, 'html.parser')

        # Zennの記事本文からテキストを抽出
        text_content = soup.get_text()

        # GitHubリンクを抽出
        github_urls = self.extract_github_urls_from_text(text_content)

        # キャッシュに保存
        self.cache[url] = {
            "github_urls": list(github_urls),
            "source": "zenn",
            "cached_at": datetime.now().isoformat()
        }
        self._save_cache()

        if github_urls:
            print(f"✅ Zenn取得成功: {url} ({len(github_urls)}件のGitHubリンク)")
        else:
            print(f"📭 Zenn取得: {url} (GitHubリンクなし)")

        return github_urls

    async def extract_from_url(self, url: str) -> Set[str]:
        """
        URLからGitHubリンクを抽出（自動判定）

        Args:
            url: 記事URL

        Returns:
            GitHubリポジトリURLのセット
        """
        if "reddit.com" in url:
            return await self.extract_from_reddit(url)
        elif "qiita.com" in url:
            return await self.extract_from_qiita(url)
        elif "zenn.dev" in url:
            return await self.extract_from_zenn(url)
        else:
            return set()

    async def extract_batch(self, urls: List[str]) -> dict:
        """
        複数URLからGitHubリンクを一括抽出

        Args:
            urls: 記事URLのリスト

        Returns:
            {url: set(github_urls)} の辞書
        """
        results = {}

        for url in urls:
            github_urls = await self.extract_from_url(url)
            results[url] = github_urls

        return results

    async def close(self):
        """リソースのクリーンアップ"""
        await self._close_session()
        self._save_cache()


async def test_article_github_extractor():
    """テスト関数"""
    print("=" * 80)
    print("記事中のGitHubリンク抽出テスト")
    print("=" * 80)

    extractor = ArticleGitHubExtractor()

    # テストURL（実際のReddit投稿から）
    test_urls = [
        "https://www.reddit.com/r/ClaudeAI/comments/1oh0wv9/claude_ai_upload_failed_due_to_a_network_issue/",
        "https://qiita.com/jg1mnv/items/1861c5b67765afbf2c61",
        "https://zenn.dev/nexta_/articles/playwright-mcp-blazor-test",
    ]

    print(f"\n📊 {len(test_urls)}件の記事をテスト中...\n")

    results = await extractor.extract_batch(test_urls)

    # 結果表示
    total_github_urls = 0
    for url, github_urls in results.items():
        print(f"\n{'='*80}")
        print(f"記事URL: {url}")
        if github_urls:
            print(f"📦 検出されたGitHubリポジトリ: {len(github_urls)}件")
            for github_url in list(github_urls)[:5]:  # 最初の5件まで表示
                print(f"  - {github_url}")
            total_github_urls += len(github_urls)
        else:
            print("📭 GitHubリンクが見つかりませんでした")

    await extractor.close()

    print("\n" + "=" * 80)
    print(f"✅ テスト完了 - 合計 {total_github_urls}件のGitHubリポジトリを検出")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_article_github_extractor())
