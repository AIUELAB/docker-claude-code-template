#!/usr/bin/env python3
"""
いいね数取得モジュール
Qiita、ZennのいいねLGTM数を取得
"""

import asyncio
import re
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from pathlib import Path
import json

import aiohttp
from bs4 import BeautifulSoup

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
CACHE_DIR = PROJECT_ROOT / ".tech_cache"
LIKES_CACHE = CACHE_DIR / "likes_cache.json"

# キャッシュ設定
CACHE_TTL = timedelta(days=1)  # 1日でキャッシュ更新
REQUEST_DELAY = 1.0  # リクエスト間隔（秒）


class LikesEnricher:
    """いいね数取得クラス"""

    def __init__(self):
        """初期化"""
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache: Dict[str, Any] = {}

        # キャッシュ読み込み
        self._load_cache()

    def _load_cache(self):
        """キャッシュファイルを読み込み"""
        if LIKES_CACHE.exists():
            try:
                with open(LIKES_CACHE, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
                print(f"✅ いいねキャッシュ読み込み: {len(self.cache)}件")
            except Exception as e:
                print(f"⚠️  キャッシュ読み込みエラー: {e}")
                self.cache = {}
        else:
            print("📝 新規いいねキャッシュを作成")
            self.cache = {}

    def _save_cache(self):
        """キャッシュファイルに保存"""
        try:
            LIKES_CACHE.parent.mkdir(exist_ok=True)
            with open(LIKES_CACHE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  キャッシュ保存エラー: {e}")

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

    def _is_cache_valid(self, url: str) -> bool:
        """キャッシュが有効かチェック"""
        if url not in self.cache:
            return False

        cached_at = datetime.fromisoformat(self.cache[url].get("cached_at", "2000-01-01"))
        return datetime.now() - cached_at < CACHE_TTL

    async def fetch_qiita_likes(self, url: str) -> Optional[int]:
        """
        Qiita記事のLGTM数を取得

        Args:
            url: Qiita記事URL

        Returns:
            LGTM数 or None
        """
        # キャッシュチェック
        if self._is_cache_valid(url):
            print(f"💾 キャッシュヒット: {url}")
            return self.cache[url].get("likes")

        # セッション初期化
        await self._init_session()

        # リクエスト間隔
        await asyncio.sleep(REQUEST_DELAY)

        # 記事IDを抽出
        # パターン: https://qiita.com/{username}/items/{article_id}
        match = re.search(r'qiita\.com/[^/]+/items/([^/?#]+)', url)
        if not match:
            print(f"❌ QiitaURL形式が不正: {url}")
            return None

        article_id = match.group(1)

        # Qiita API v2を使用
        api_url = f"https://qiita.com/api/v2/items/{article_id}"

        try:
            async with self.session.get(api_url) as response:
                if response.status == 200:
                    data = await response.json()
                    likes_count = data.get("likes_count", 0)

                    # キャッシュに保存
                    self.cache[url] = {
                        "likes": likes_count,
                        "source": "qiita",
                        "cached_at": datetime.now().isoformat()
                    }
                    self._save_cache()

                    print(f"✅ Qiita取得成功: {url} (👍 {likes_count})")
                    return likes_count

                elif response.status == 404:
                    print(f"❌ Qiita記事が見つかりません: {url}")
                    return None

                else:
                    print(f"⚠️  QiitaAPIエラー ({response.status}): {url}")
                    return None

        except Exception as e:
            print(f"❌ Qiita取得エラー: {url} - {e}")
            return None

    async def fetch_zenn_likes(self, url: str) -> Optional[int]:
        """
        Zenn記事のLike数を取得（スクレイピング）

        Args:
            url: Zenn記事URL

        Returns:
            Like数 or None
        """
        # キャッシュチェック
        if self._is_cache_valid(url):
            print(f"💾 キャッシュヒット: {url}")
            return self.cache[url].get("likes")

        # セッション初期化
        await self._init_session()

        # リクエスト間隔
        await asyncio.sleep(REQUEST_DELAY)

        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')

                    # Zennのいいね数を抽出
                    # パターン1: data-liked-count属性
                    like_button = soup.find('button', {'data-liked-count': True})
                    if like_button:
                        likes_count = int(like_button.get('data-liked-count', 0))
                    else:
                        # パターン2: class名で探す
                        like_elements = soup.find_all(class_=re.compile(r'like|good|count', re.I))
                        likes_count = 0
                        for elem in like_elements:
                            text = elem.get_text(strip=True)
                            # 数値を抽出
                            numbers = re.findall(r'\d+', text)
                            if numbers:
                                likes_count = max(likes_count, int(numbers[0]))

                    # キャッシュに保存
                    self.cache[url] = {
                        "likes": likes_count,
                        "source": "zenn",
                        "cached_at": datetime.now().isoformat()
                    }
                    self._save_cache()

                    print(f"✅ Zenn取得成功: {url} (👍 {likes_count})")
                    return likes_count

                elif response.status == 404:
                    print(f"❌ Zenn記事が見つかりません: {url}")
                    return None

                else:
                    print(f"⚠️  Zennエラー ({response.status}): {url}")
                    return None

        except Exception as e:
            print(f"❌ Zenn取得エラー: {url} - {e}")
            return None

    async def enrich_url(self, url: str) -> Optional[int]:
        """
        URLからいいね数を取得

        Args:
            url: 記事URL

        Returns:
            いいね数 or None
        """
        if "qiita.com" in url:
            return await self.fetch_qiita_likes(url)
        elif "zenn.dev" in url:
            return await self.fetch_zenn_likes(url)
        else:
            return None

    async def enrich_batch(self, urls: list[str]) -> Dict[str, Optional[int]]:
        """
        複数URLのいいね数を一括取得

        Args:
            urls: URLのリスト

        Returns:
            {url: likes_count} の辞書
        """
        results = {}

        for url in urls:
            likes_count = await self.enrich_url(url)
            results[url] = likes_count

        return results

    async def close(self):
        """リソースのクリーンアップ"""
        await self._close_session()
        self._save_cache()


async def test_likes_enricher():
    """テスト関数"""
    print("=" * 80)
    print("いいね数取得テスト")
    print("=" * 80)

    enricher = LikesEnricher()

    # テストURL
    test_urls = [
        "https://qiita.com/fumiya-kume/items/e2a6e5f5c9d8f7c3e8a4",  # Qiitaの人気記事
        "https://zenn.dev/tkdodo/articles/react-query-best-practices",  # Zennの人気記事
    ]

    print(f"\n📊 {len(test_urls)}件の記事をテスト中...\n")

    results = await enricher.enrich_batch(test_urls)

    # 結果表示
    for url, likes_count in results.items():
        print(f"\n{'='*80}")
        print(f"URL: {url}")
        if likes_count is not None:
            print(f"👍 Likes: {likes_count:,}")
        else:
            print("❌ いいね数取得失敗")

    await enricher.close()

    print("\n" + "=" * 80)
    print("✅ テスト完了")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_likes_enricher())
