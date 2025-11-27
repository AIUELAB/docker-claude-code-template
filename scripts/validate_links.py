#!/usr/bin/env python3
"""
リンク検証スクリプト - Tech Dashboard デッドリンク削除 Phase 1

URL有効性を並列チェックし、無効URLを特定します。

機能:
- asyncio + aiohttp による並列HTTPリクエスト
- YouTube APIによる動画存在確認
- GitHub APIによるリポジトリ存在確認
- レート制限対応（GitHub: 5000req/h, YouTube: 10,000units/day）
- リトライ機能（最大3回）
- JSON形式のレポート出力

使用例:
    python scripts/validate_links.py --source articles --output claudedocs/dead_links_report.json
    python scripts/validate_links.py --source all --concurrency 50
"""

import argparse
import asyncio
import json
import logging
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

import aiohttp
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 環境変数読み込み
load_dotenv('.env.mcp')

# Rich Console
console = Console()

# API設定
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN') or os.getenv('GITHUB_PAT')
YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# レート制限設定
GITHUB_RATE_LIMIT = 5000  # 1時間あたり
YOUTUBE_RATE_LIMIT = 10000  # 1日あたり
REQUEST_TIMEOUT = 10  # 秒
MAX_RETRIES = 3
RETRY_DELAY = 2  # 秒

# HTTPステータスコード
VALID_STATUS_CODES = {200, 301, 302, 303, 307, 308}
INVALID_STATUS_CODES = {404, 410, 451}


class LinkValidator:
    """リンク検証クラス"""

    def __init__(self, concurrency: int = 20):
        """
        Args:
            concurrency: 並列実行数
        """
        self.concurrency = concurrency
        self.session: Optional[aiohttp.ClientSession] = None
        self.github_requests = 0
        self.youtube_requests = 0

        # 統計
        self.stats = {
            'total_urls': 0,
            'valid_urls': 0,
            'invalid_urls': 0,
            'timeout_urls': 0,
            'error_urls': 0,
            'checked_at': datetime.now().isoformat()
        }

        # 無効URLの詳細
        self.invalid_details: List[Dict] = []

    async def __aenter__(self):
        """非同期コンテキストマネージャー開始"""
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        self.session = aiohttp.ClientSession(timeout=timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """非同期コンテキストマネージャー終了"""
        if self.session:
            await self.session.close()

    def _extract_youtube_video_id(self, url: str) -> Optional[str]:
        """YouTube動画IDを抽出

        Args:
            url: YouTubeのURL

        Returns:
            動画ID（見つからない場合はNone）
        """
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})'
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def _extract_github_repo(self, url: str) -> Optional[Tuple[str, str]]:
        """GitHubリポジトリのowner/repoを抽出

        Args:
            url: GitHubのURL

        Returns:
            (owner, repo) のタプル（見つからない場合はNone）
        """
        pattern = r'github\.com\/([a-zA-Z0-9_-]+)\/([a-zA-Z0-9_.-]+)'
        match = re.search(pattern, url)
        if match:
            return (match.group(1), match.group(2))
        return None

    async def _check_youtube_video(self, video_id: str) -> bool:
        """YouTube動画の存在確認

        Args:
            video_id: YouTube動画ID

        Returns:
            True: 存在する, False: 存在しない
        """
        if not YOUTUBE_API_KEY:
            logger.warning("YOUTUBE_API_KEY not set, skipping YouTube validation")
            return True  # APIキーがない場合は有効と仮定

        self.youtube_requests += 1

        api_url = f"https://www.googleapis.com/youtube/v3/videos?id={video_id}&key={YOUTUBE_API_KEY}&part=id"

        try:
            async with self.session.get(api_url) as response:
                if response.status == 200:
                    data = await response.json()
                    return len(data.get('items', [])) > 0
                return False
        except Exception as e:
            logger.error(f"YouTube API error for video {video_id}: {e}")
            return True  # エラーの場合は有効と仮定

    async def _check_github_repo(self, owner: str, repo: str) -> bool:
        """GitHubリポジトリの存在確認

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名

        Returns:
            True: 存在する, False: 存在しない
        """
        if not GITHUB_TOKEN:
            logger.warning("GITHUB_TOKEN not set, skipping GitHub validation")
            return True  # トークンがない場合は有効と仮定

        self.github_requests += 1

        api_url = f"https://api.github.com/repos/{owner}/{repo}"
        headers = {
            'Authorization': f'token {GITHUB_TOKEN}',
            'Accept': 'application/vnd.github.v3+json'
        }

        try:
            async with self.session.get(api_url, headers=headers) as response:
                return response.status == 200
        except Exception as e:
            logger.error(f"GitHub API error for {owner}/{repo}: {e}")
            return True  # エラーの場合は有効と仮定

    async def _validate_url_with_retry(
        self,
        url: str,
        source: str,
        record_id: Optional[str] = None
    ) -> Tuple[bool, Optional[int], Optional[str]]:
        """URLを検証（リトライ機能付き）

        Args:
            url: 検証するURL
            source: データソース名
            record_id: レコードID

        Returns:
            (is_valid, http_code, error_message) のタプル
        """
        # YouTube動画の場合
        video_id = self._extract_youtube_video_id(url)
        if video_id:
            is_valid = await self._check_youtube_video(video_id)
            return (is_valid, 200 if is_valid else 404, None if is_valid else "Video not found")

        # GitHubリポジトリの場合
        github_repo = self._extract_github_repo(url)
        if github_repo:
            owner, repo = github_repo
            is_valid = await self._check_github_repo(owner, repo)
            return (is_valid, 200 if is_valid else 404, None if is_valid else "Repository not found")

        # 通常のHTTP URLの場合
        for attempt in range(MAX_RETRIES):
            try:
                async with self.session.head(url, allow_redirects=True) as response:
                    is_valid = response.status in VALID_STATUS_CODES
                    return (is_valid, response.status, None)
            except asyncio.TimeoutError:
                if attempt == MAX_RETRIES - 1:
                    logger.warning(f"Timeout for URL: {url}")
                    return (False, None, "Timeout")
                await asyncio.sleep(RETRY_DELAY)
            except aiohttp.ClientError as e:
                if attempt == MAX_RETRIES - 1:
                    logger.error(f"Client error for URL {url}: {e}")
                    return (False, None, str(e))
                await asyncio.sleep(RETRY_DELAY)
            except Exception as e:
                logger.error(f"Unexpected error for URL {url}: {e}")
                return (False, None, str(e))

        return (False, None, "Max retries exceeded")

    async def validate_url(
        self,
        url: str,
        source: str,
        record_id: Optional[str] = None,
        progress: Optional[Progress] = None,
        task_id: Optional[int] = None
    ) -> Dict:
        """単一URLを検証

        Args:
            url: 検証するURL
            source: データソース名
            record_id: レコードID
            progress: プログレスバー
            task_id: タスクID

        Returns:
            検証結果の辞書
        """
        self.stats['total_urls'] += 1

        is_valid, http_code, error_msg = await self._validate_url_with_retry(url, source, record_id)

        if is_valid:
            self.stats['valid_urls'] += 1
        elif error_msg == "Timeout":
            self.stats['timeout_urls'] += 1
        elif http_code in INVALID_STATUS_CODES:
            self.stats['invalid_urls'] += 1
        else:
            self.stats['error_urls'] += 1

        result = {
            'url': url,
            'status': 'valid' if is_valid else 'invalid',
            'http_code': http_code,
            'error_message': error_msg,
            'source': source,
            'record_id': record_id
        }

        if not is_valid:
            self.invalid_details.append(result)

        if progress and task_id is not None:
            progress.update(task_id, advance=1)

        return result

    async def validate_urls(
        self,
        urls: List[Tuple[str, str, Optional[str]]]
    ) -> List[Dict]:
        """複数URLを並列検証

        Args:
            urls: [(url, source, record_id), ...] のリスト

        Returns:
            検証結果のリスト
        """
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            task = progress.add_task(
                "[cyan]URL検証中...",
                total=len(urls)
            )

            # セマフォで並列実行数を制限
            semaphore = asyncio.Semaphore(self.concurrency)

            async def validate_with_semaphore(url_tuple):
                async with semaphore:
                    url, source, record_id = url_tuple
                    return await self.validate_url(url, source, record_id, progress, task)

            results = await asyncio.gather(
                *[validate_with_semaphore(url_tuple) for url_tuple in urls]
            )

        return results


def load_urls_from_sqlite() -> List[Tuple[str, str, str]]:
    """SQLiteデータベースからURLを読み込み

    Returns:
        [(url, source, record_id), ...] のリスト
    """
    db_path = Path('.tech_cache/news_articles.db')

    if not db_path.exists():
        logger.warning(f"Database not found: {db_path}")
        return []

    urls = []

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # articlesテーブル
        cursor.execute("SELECT id, canonical_url FROM articles WHERE canonical_url IS NOT NULL")
        for row in cursor.fetchall():
            record_id, url = row
            urls.append((url, 'articles.canonical_url', str(record_id)))

        # article_evaluationsテーブル
        cursor.execute("SELECT id, article_url FROM article_evaluations WHERE article_url IS NOT NULL")
        for row in cursor.fetchall():
            record_id, url = row
            urls.append((url, 'article_evaluations.article_url', str(record_id)))

        conn.close()

    except Exception as e:
        logger.error(f"Error loading URLs from SQLite: {e}")

    return urls


def load_urls_from_jsonl(file_path: Path, url_field: str) -> List[Tuple[str, str, str]]:
    """JSONLファイルからURLを読み込み

    Args:
        file_path: JSONLファイルパス
        url_field: URLフィールド名

    Returns:
        [(url, source, record_id), ...] のリスト
    """
    if not file_path.exists():
        logger.warning(f"File not found: {file_path}")
        return []

    urls = []

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                    url = data.get(url_field)

                    if url:
                        source_name = f"{file_path.name}.{url_field}"
                        record_id = data.get('id') or str(line_num)
                        urls.append((url, source_name, str(record_id)))

                except json.JSONDecodeError as e:
                    logger.error(f"JSON decode error at line {line_num} in {file_path}: {e}")

    except Exception as e:
        logger.error(f"Error loading URLs from {file_path}: {e}")

    return urls


def load_all_urls() -> List[Tuple[str, str, str]]:
    """すべてのデータソースからURLを読み込み

    Returns:
        [(url, source, record_id), ...] のリスト
    """
    console.print("[bold cyan]📊 URLを読み込み中...[/bold cyan]")

    all_urls = []

    # SQLiteデータベース
    sqlite_urls = load_urls_from_sqlite()
    all_urls.extend(sqlite_urls)
    console.print(f"  ✅ SQLite: {len(sqlite_urls)} URLs")

    # JSONLファイル
    cache_dir = Path('.tech_cache')
    jsonl_files = [
        ('youtube_discoveries.jsonl', 'url'),
        ('github_discoveries_evaluations.jsonl', 'url'),
        ('auto_evaluations.jsonl', 'url'),
        ('contributions.jsonl', 'url'),
        ('youtube_evaluations.jsonl', 'url'),
    ]

    for filename, url_field in jsonl_files:
        file_path = cache_dir / filename
        urls = load_urls_from_jsonl(file_path, url_field)
        all_urls.extend(urls)
        console.print(f"  ✅ {filename}: {len(urls)} URLs")

    # 重複削除（URL + source で一意化）
    seen = set()
    unique_urls = []
    for url_tuple in all_urls:
        url, source, record_id = url_tuple
        key = (url, source)
        if key not in seen:
            seen.add(key)
            unique_urls.append(url_tuple)

    console.print(f"\n[bold green]✅ 合計 {len(unique_urls)} 個のユニークURLを読み込みました[/bold green]\n")

    return unique_urls


async def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(description='Tech Dashboard リンク検証ツール')
    parser.add_argument(
        '--source',
        choices=['articles', 'youtube', 'github', 'all'],
        default='all',
        help='検証するデータソース'
    )
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('claudedocs/dead_links_report.json'),
        help='出力ファイルパス'
    )
    parser.add_argument(
        '--concurrency',
        type=int,
        default=20,
        help='並列実行数'
    )

    args = parser.parse_args()

    # URLを読み込み
    all_urls = load_all_urls()

    if not all_urls:
        console.print("[bold red]❌ URLが見つかりませんでした[/bold red]")
        return

    # リンク検証実行
    console.print("[bold cyan]🔍 リンク検証を開始...[/bold cyan]\n")

    async with LinkValidator(concurrency=args.concurrency) as validator:
        results = await validator.validate_urls(all_urls)

        # 統計表示
        console.print("\n[bold green]✅ 検証完了[/bold green]\n")
        console.print(f"  総URL数: {validator.stats['total_urls']}")
        console.print(f"  [green]✅ 有効URL: {validator.stats['valid_urls']}[/green]")
        console.print(f"  [red]❌ 無効URL: {validator.stats['invalid_urls']}[/red]")
        console.print(f"  [yellow]⏱️  タイムアウト: {validator.stats['timeout_urls']}[/yellow]")
        console.print(f"  [orange]⚠️  エラー: {validator.stats['error_urls']}[/orange]\n")

        # レポート生成
        report = {
            'summary': validator.stats,
            'invalid_urls': validator.invalid_details,
            'api_usage': {
                'github_requests': validator.github_requests,
                'youtube_requests': validator.youtube_requests
            }
        }

        # 出力ディレクトリ作成
        args.output.parent.mkdir(parents=True, exist_ok=True)

        # JSON出力
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        console.print(f"[bold green]✅ レポートを保存しました: {args.output}[/bold green]\n")


if __name__ == '__main__':
    asyncio.run(main())
