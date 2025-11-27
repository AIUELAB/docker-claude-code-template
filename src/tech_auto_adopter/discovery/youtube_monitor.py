"""
YouTube Monitor - Tech系YouTubeチャンネル監視システム

YouTube Data API v3を使用してテック系チャンネルの新着動画を監視し、
字幕/トランスクリプトを取得してAI評価システムに統合します。
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Callable, TypeVar
import json

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
import os

logger = logging.getLogger(__name__)

# Quota管理用の定数
YOUTUBE_API_QUOTA_DAILY_LIMIT = 10000  # YouTube Data API v3のデフォルト日次クォータ
QUOTA_COSTS = {
    "search": 100,
    "videos": 1,
    "channels": 1,
    "playlistItems": 1,
}

T = TypeVar('T')


class YouTubeMonitor:
    """YouTube新着動画監視システム"""

    def __init__(self, project_root: str | Path, api_key: str | None = None):
        """
        初期化

        Args:
            project_root: プロジェクトルートパス
            api_key: YouTube Data API Key（Noneの場合は環境変数から取得）
        """
        self.project_root = Path(project_root)
        self.cache_dir = self.project_root / ".tech_cache"
        self.cache_dir.mkdir(exist_ok=True)

        # YouTube Data API クライアント
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            logger.warning("YouTube API Key not found in environment variables")
            self.youtube = None
        else:
            try:
                self.youtube = build("youtube", "v3", developerKey=self.api_key)
                logger.info("✅ YouTube Data API initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize YouTube API: {e}")
                self.youtube = None

        # 監視対象チャンネル設定（handle/url対応を含む。実解決は実行時に行う）
        self.channels = self._load_channel_config()

        # 最後にチェックした動画ID（重複検出用）
        self.last_video_ids: dict[str, set[str]] = {}

        # Quota管理
        self.quota_used_today = 0
        self.quota_limit = YOUTUBE_API_QUOTA_DAILY_LIMIT
        self.quota_warning_threshold = 0.95  # 95%で警告
        self._load_quota_state()

    def _load_channel_config(self) -> list[dict[str, str]]:
        """
        チャンネル設定をロード

        Returns:
            チャンネル設定リスト [{"channel_id": "...", "name": "...", "category": "..."}]
        """
        config_file = self.project_root / "config" / "youtube_channels.json"

        # デフォルト設定
        default_channels = [
            {
                "channel_id": "UC-8StccU36_gzP5eqBzuqbg",  # Fireship
                "name": "Fireship",
                "category": "web_dev"
            },
            {
                "channel_id": "UCsBjURrPoezykLs9EqgamOA",  # Fireship
                "name": "Fireship (Main)",
                "category": "general_tech"
            },
            {
                "channel_id": "UC8butISFwT-Wl7EV0hUK0BQ",  # freeCodeCamp
                "name": "freeCodeCamp",
                "category": "tutorial"
            },
            {
                "channel_id": "UCJvzluIEwFdBCC5rLu1SFxQ",  # Theo - t3.gg
                "name": "Theo - t3.gg",
                "category": "web_dev"
            },
        ]

        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    channels = json.load(f)
                logger.info(f"✅ Loaded {len(channels)} YouTube channels from config")
                return channels
            except Exception as e:
                logger.warning(f"⚠️  Failed to load channel config: {e}, using defaults")
                return default_channels
        else:
            # デフォルト設定を保存
            config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(config_file, "w", encoding="utf-8") as f:
                json.dump(default_channels, f, indent=2, ensure_ascii=False)
            logger.info(f"✅ Created default channel config: {config_file}")
            return default_channels

    def _load_quota_state(self) -> None:
        """
        Quota使用状況をキャッシュからロード

        なぜ:
            日次クォータをセッション間で追跡し、上限超過を防ぐため。
            本日の日付と異なる場合はリセットする。
        """
        quota_file = self.cache_dir / "youtube_quota.json"
        try:
            if quota_file.exists():
                with open(quota_file, "r", encoding="utf-8") as f:
                    quota_data = json.load(f)
                    saved_date = quota_data.get("date")
                    today = datetime.now(timezone.utc).date().isoformat()

                    if saved_date == today:
                        self.quota_used_today = quota_data.get("used", 0)
                        logger.info(f"📊 Quota loaded: {self.quota_used_today}/{self.quota_limit} ({self.quota_used_today/self.quota_limit*100:.1f}%)")
                    else:
                        # 新しい日付なのでリセット
                        self.quota_used_today = 0
                        logger.info("🔄 New day detected, quota reset to 0")
        except Exception as e:
            logger.warning(f"⚠️  Failed to load quota state: {e}")
            self.quota_used_today = 0

    def _save_quota_state(self) -> None:
        """Quota使用状況を永続化"""
        quota_file = self.cache_dir / "youtube_quota.json"
        try:
            quota_data = {
                "date": datetime.now(timezone.utc).date().isoformat(),
                "used": self.quota_used_today,
                "limit": self.quota_limit,
            }
            with open(quota_file, "w", encoding="utf-8") as f:
                json.dump(quota_data, f, indent=2)
        except Exception as e:
            logger.warning(f"⚠️  Failed to save quota state: {e}")

    def _track_quota_usage(self, operation: str, count: int = 1) -> None:
        """
        API操作のQuota消費を記録

        Args:
            operation: 操作タイプ（'search', 'videos', 'channels', 'playlistItems'）
            count: 操作回数
        """
        cost_per_op = QUOTA_COSTS.get(operation, 1)
        total_cost = cost_per_op * count
        self.quota_used_today += total_cost

        usage_percent = (self.quota_used_today / self.quota_limit) * 100

        # 警告しきい値チェック
        if usage_percent >= self.quota_warning_threshold * 100:
            logger.warning(
                f"⚠️  YouTube API Quota警告: {self.quota_used_today}/{self.quota_limit} ({usage_percent:.1f}%) - 上限に近づいています"
            )

        # 状態を永続化
        self._save_quota_state()

    def _check_quota_available(self, operation: str, count: int = 1) -> bool:
        """
        指定された操作を実行するのに十分なQuotaがあるかチェック

        Args:
            operation: 操作タイプ
            count: 操作回数

        Returns:
            True if quota is available, False otherwise
        """
        cost_per_op = QUOTA_COSTS.get(operation, 1)
        total_cost = cost_per_op * count

        if self.quota_used_today + total_cost > self.quota_limit:
            logger.error(
                f"❌ Quota不足: 必要={total_cost}, 残り={self.quota_limit - self.quota_used_today}"
            )
            return False

        return True

    async def check_all_channels(self, hours_back: int = 24) -> list[dict[str, Any]]:
        """
        すべての監視対象チャンネルをチェック（増分取得）

        なぜ:
            日次や定期実行で「最近の動画」だけを取得することで、
            YouTube Data API のクォータ消費を抑えつつ新着動画を追跡するため。

        Args:
            hours_back: 何時間前までの動画を取得するか（デフォルト24時間）

        Returns:
            新着動画のリスト
        """
        if not self.youtube:
            logger.error("❌ YouTube API not initialized")
            return []

        all_discoveries: list[dict[str, Any]] = []
        # 実行時に channel_id 未解決のエントリがあれば解決試行
        await self._ensure_channel_ids()
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours_back)

        for channel in self.channels:
            try:
                discoveries = await self._check_channel(channel, cutoff_time)
                all_discoveries.extend(discoveries)
                logger.info(f"✅ {channel['name']}: {len(discoveries)} new videos")
            except Exception as e:
                logger.error(f"❌ Error checking {channel['name']}: {e}")

        # キャッシュに保存
        if all_discoveries:
            await self._save_discoveries(all_discoveries)

        return all_discoveries

    async def backfill_all_channels(
        self,
        max_videos_per_channel: int | None = None,
        cutoff_published_at: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """
        すべての監視対象チャンネルの履歴をバックフィル取得

        なぜ:
            「YouTubeチャンネル履歴の全件」を Tech Auto-Adopter Dashboard で
            扱えるようにするため。通常の増分取得とは別に、一度だけ全履歴を
            取り込む用途を想定している。

        Args:
            max_videos_per_channel: チャンネルごとの最大取得件数（None の場合は制限なし）
            cutoff_published_at: この日時より古い動画は取得しない（None の場合は制限なし）

        Returns:
            新規に発見された動画リスト
        """
        if not self.youtube:
            logger.error("❌ YouTube API not initialized")
            return []

        # チャンネルIDの解決（handle/url エントリの正規化）
        await self._ensure_channel_ids()

        all_discoveries: list[dict[str, Any]] = []

        for channel in self.channels:
            channel_id = channel.get("channel_id")
            if not channel_id:
                logger.warning(f"⚠️  Skip channel without ID: {channel}")
                continue

            channel_name = channel.get("name", channel_id)
            category = channel.get("category", "general_tech")

            try:
                discoveries = await self._fetch_channel_history(
                    channel_id=channel_id,
                    channel_name=channel_name,
                    category=category,
                    max_videos=max_videos_per_channel,
                    cutoff_published_at=cutoff_published_at,
                )
                all_discoveries.extend(discoveries)
                logger.info(
                    f"📚 Backfill completed for {channel_name}: {len(discoveries)} videos"
                )
            except Exception as e:
                # バックフィル中に 1 チャンネルだけ失敗しても他は続行する
                logger.error(f"❌ Error backfilling {channel_name}: {e}")

        if all_discoveries:
            await self._save_discoveries(all_discoveries)

        return all_discoveries

    async def _fetch_with_retry(
        self,
        api_call: Callable[[], T],
        operation: str,
        max_retries: int = 3,
        base_delay: float = 1.0,
    ) -> T | None:
        """
        API呼び出しをエクスポネンシャルバックオフ付きでリトライ

        なぜ:
            YouTube Data APIのレート制限やネットワークエラーに対して、
            適切な待機時間を設けながらリトライすることで、
            一時的な障害に対する耐性を向上させるため。

        Args:
            api_call: 実行するAPI呼び出し（同期関数）
            operation: 操作タイプ（Quota追跡用）
            max_retries: 最大リトライ回数（デフォルト3回）
            base_delay: 初回待機時間（秒、デフォルト1.0秒）

        Returns:
            APIレスポンス or None（すべてのリトライ失敗時）
        """
        for attempt in range(max_retries):
            try:
                # Quota事前チェック
                if not self._check_quota_available(operation):
                    logger.error(f"❌ Quota不足のため{operation}操作をスキップ")
                    return None

                # API呼び出し実行（asyncio.run_in_executorでブロッキングコールを非同期化）
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(None, api_call)

                # 成功時にQuota使用量を記録
                self._track_quota_usage(operation)

                return response

            except HttpError as e:
                status_code = e.resp.status

                # レート制限（429）の場合
                if status_code == 429:
                    wait_time = base_delay * (2 ** attempt)  # 1, 2, 4秒
                    logger.warning(
                        f"⚠️  YouTube API レート制限 (429): "
                        f"リトライ {attempt + 1}/{max_retries}, "
                        f"{wait_time:.1f}秒待機..."
                    )
                    await asyncio.sleep(wait_time)
                    continue

                # クォータ超過（403 quotaExceeded）の場合
                elif status_code == 403:
                    error_details = str(e)
                    if "quotaExceeded" in error_details:
                        logger.error(
                            f"❌ YouTube API Quota超過（403 quotaExceeded）: "
                            f"今日のクォータ上限に達しました"
                        )
                        # Quotaを強制的に上限に設定
                        self.quota_used_today = self.quota_limit
                        self._save_quota_state()
                        return None
                    else:
                        # その他の403エラー（権限不足など）
                        logger.error(f"❌ YouTube API権限エラー (403): {error_details}")
                        return None

                # その他のHTTPエラー（回復不可能）
                else:
                    logger.error(
                        f"❌ YouTube API エラー ({status_code}): {e}"
                    )
                    return None

            except Exception as e:
                # ネットワークエラーなどの一般的な例外
                if attempt < max_retries - 1:
                    wait_time = base_delay * (2 ** attempt)
                    logger.warning(
                        f"⚠️  API呼び出しエラー: {e}, "
                        f"リトライ {attempt + 1}/{max_retries}, "
                        f"{wait_time:.1f}秒待機..."
                    )
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    logger.error(f"❌ API呼び出し失敗（最大リトライ回数超過）: {e}")
                    return None

        logger.error(f"❌ {operation}操作: {max_retries}回のリトライ後も失敗")
        return None

    async def _ensure_channel_ids(self) -> None:
        """設定内の channel_id 欠落エントリを handle/url から解決して補完。

        なぜ: ユーザーがハンドルやURLで設定した場合でも運用できるようにするため。
        """
        if not self.youtube:
            return
        changed = False
        normalized: list[dict[str, str]] = []
        for ch in self.channels:
            if "channel_id" in ch and ch["channel_id"]:
                normalized.append(ch)
                continue
            handle = ch.get("handle")
            url = ch.get("channel_url")
            query = None
            if handle:
                query = handle.lstrip("@")
            elif url:
                # URLから @handle を抽出
                try:
                    part = url.split("/@", 1)[1]
                    query = part.split("/")[0]
                except Exception:
                    query = url
            if not query:
                logger.warning(f"⚠️  No resolvable handle/url for channel entry: {ch}")
                continue
            cid = await self._resolve_channel_id(query)
            if cid:
                new_entry = {
                    "channel_id": cid,
                    "name": ch.get("name") or ch.get("handle") or ch.get("channel_url") or query,
                    "category": ch.get("category", "general_tech"),
                }
                normalized.append(new_entry)
                changed = True
                logger.info(f"🔗 Resolved channel handle/url '{query}' -> {cid}")
            else:
                logger.warning(f"❌ Failed to resolve channel for '{query}'")
        if changed and normalized:
            self.channels = normalized
            # 永続化して以後の解決を省略
            try:
                config_file = self.project_root / "config" / "youtube_channels.json"
                config_file.parent.mkdir(parents=True, exist_ok=True)
                with open(config_file, "w", encoding="utf-8") as f:
                    json.dump(self.channels, f, indent=2, ensure_ascii=False)
                logger.info(f"💾 Updated channel config with resolved channel_ids: {config_file}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to persist resolved channels: {e}")

    async def _resolve_channel_id(self, query: str) -> str | None:
        """YouTube Data APIのsearchでチャンネルIDを解決。

        Args:
            query: ハンドル（先頭@なし）やチャンネル名に相当する短い文字列

        Returns:
            チャンネルID or None
        """
        def api_call():
            request = self.youtube.search().list(
                part="id,snippet",
                q=query,
                type="channel",
                maxResults=1,
            )
            return request.execute()

        response = await self._fetch_with_retry(api_call, "search")
        if response is None:
            logger.warning(f"⚠️  Channel resolve failed for '{query}'")
            return None

        items = response.get("items", [])
        if not items:
            return None
        return items[0]["id"].get("channelId")

    async def _check_channel(
        self, channel_config: dict[str, str], cutoff_time: datetime
    ) -> list[dict[str, Any]]:
        """
        特定のチャンネルをチェック

        Args:
            channel_config: チャンネル設定
            cutoff_time: この時刻以降の動画のみ取得

        Returns:
            新着動画のリスト
        """
        channel_id = channel_config["channel_id"]
        channel_name = channel_config["name"]
        category = channel_config["category"]

        # YouTube Data APIで最新動画を取得（増分用）
        def search_api_call():
            request = self.youtube.search().list(
                part="id",  # ✅ idのみ取得（snippet不要）
                channelId=channel_id,
                order="date",
                maxResults=10,
                publishedAfter=cutoff_time.isoformat(),
                type="video",
            )
            return request.execute()

        response = await self._fetch_with_retry(search_api_call, "search")
        if response is None:
            logger.error(f"❌ YouTube API search failed for {channel_name}")
            return []

        # 前回のチェックで見た動画ID
        previous_ids = self.last_video_ids.get(channel_id, set())
        current_ids: set[str] = set()
        new_video_ids: list[str] = []

        # 動画IDを収集
        for item in response.get("items", []):
            video_id = item["id"]["videoId"]
            current_ids.add(video_id)

            # 既に処理済みならスキップ
            if video_id not in previous_ids:
                new_video_ids.append(video_id)

        # ✅ 新しい動画がない場合は早期リターン
        if not new_video_ids:
            self.last_video_ids[channel_id] = current_ids
            return []

        # ✅ videos.list()で完全な詳細情報を一括取得
        def videos_api_call():
            request = self.youtube.videos().list(
                part="snippet",
                id=",".join(new_video_ids),
                maxResults=50,
            )
            return request.execute()

        videos_response = await self._fetch_with_retry(videos_api_call, "videos")
        if videos_response is None:
            logger.error(f"❌ YouTube API videos.list failed for {channel_name}")
            self.last_video_ids[channel_id] = current_ids
            return []

        # 動画情報を解析
        new_discoveries: list[dict[str, Any]] = []
        for item in videos_response.get("items", []):
            # ✅ itemは完全なsnippet情報を含む
            discovery = await self._parse_video(item, channel_name, category)
            if discovery:
                new_discoveries.append(discovery)

        # 最後にチェックした動画IDを更新
        self.last_video_ids[channel_id] = current_ids

        return new_discoveries

    async def _fetch_channel_history(
        self,
        channel_id: str,
        channel_name: str,
        category: str,
        max_videos: int | None = None,
        cutoff_published_at: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """
        チャンネルのアップロード動画履歴をすべて取得

        なぜ:
            「YouTubeチャンネル履歴の全件」をバックフィルするため。
            通常の_incrementalチェックとは別に、uploadsプレイリストを最後まで
            たどることで履歴を取得する。
        """
        # 1. チャンネルの uploads プレイリストID を取得
        def channels_api_call():
            channels_request = self.youtube.channels().list(
                part="contentDetails",
                id=channel_id,
                maxResults=1,
            )
            return channels_request.execute()

        channels_response = await self._fetch_with_retry(channels_api_call, "channels")
        if channels_response is None:
            logger.error(f"❌ Failed to fetch channel details for {channel_name} ({channel_id})")
            return []

        items = channels_response.get("items", [])
        if not items:
            logger.warning(f"⚠️  No channel details found for {channel_name}")
            return []

        uploads_playlist_id = (
            items[0]
            .get("contentDetails", {})
            .get("relatedPlaylists", {})
            .get("uploads")
        )
        if not uploads_playlist_id:
            logger.warning(
                f"⚠️  No uploads playlist found for {channel_name} ({channel_id})"
            )
            return []

        # 2. uploads プレイリストをページングしながら videoId を収集
        video_ids: list[str] = []
        next_page_token: str | None = None

        while True:
            def playlist_api_call():
                playlist_request = self.youtube.playlistItems().list(
                    part="contentDetails",
                    playlistId=uploads_playlist_id,
                    maxResults=50,
                    pageToken=next_page_token,
                )
                return playlist_request.execute()

            playlist_response = await self._fetch_with_retry(playlist_api_call, "playlistItems")
            if playlist_response is None:
                logger.error(f"❌ playlistItems.list failed for {channel_name}")
                break

            items = playlist_response.get("items", [])
            if not items:
                break

            for item in items:
                content_details = item.get("contentDetails", {})
                video_id = content_details.get("videoId")
                if not video_id:
                    continue

                # 公開日時でのカットオフ（古すぎる動画をスキップ）
                if cutoff_published_at:
                    published_at_str = content_details.get("videoPublishedAt")
                    if published_at_str:
                        try:
                            published_at = datetime.fromisoformat(
                                published_at_str.replace("Z", "+00:00")
                            )
                            if published_at < cutoff_published_at:
                                # これ以降のページも古い可能性が高いのでループ終了
                                next_page_token = None
                                break
                        except Exception:
                            # 日付パース失敗時はカットオフ判定をスキップ
                            pass

                video_ids.append(video_id)

                if max_videos is not None and len(video_ids) >= max_videos:
                    break

            if max_videos is not None and len(video_ids) >= max_videos:
                break

            next_page_token = playlist_response.get("nextPageToken")
            if not next_page_token:
                break

        if not video_ids:
            return []

        # 3. videos.list() で詳細情報をバッチ取得し、Discovery形式に変換
        discoveries: list[dict[str, Any]] = []
        # API の id パラメータ上限に合わせて 50 件ずつ処理
        batch_size = 50
        for i in range(0, len(video_ids), batch_size):
            batch_ids = video_ids[i : i + batch_size]

            def videos_batch_api_call():
                videos_request = self.youtube.videos().list(
                    part="snippet",
                    id=",".join(batch_ids),
                    maxResults=len(batch_ids),
                )
                return videos_request.execute()

            videos_response = await self._fetch_with_retry(videos_batch_api_call, "videos")
            if videos_response is None:
                logger.error(f"❌ videos.list (backfill) failed for {channel_name}")
                continue

            for item in videos_response.get("items", []):
                discovery = await self._parse_video(item, channel_name, category)
                if discovery:
                    discoveries.append(discovery)

        return discoveries

    async def _parse_video(
        self, item: dict[str, Any], channel_name: str, category: str
    ) -> dict[str, Any] | None:
        """
        動画情報を解析

        Args:
            item: YouTube API response item (videos.list()形式)
            channel_name: チャンネル名
            category: カテゴリ

        Returns:
            発見データ or None
        """
        # ✅ videos.list()のレスポンス形式に対応（idは文字列）
        video_id = item["id"]
        snippet = item["snippet"]

        title = snippet["title"]
        description = snippet["description"]  # ✅ 完全な説明文
        published_at = snippet["publishedAt"]
        thumbnail_url = snippet["thumbnails"]["high"]["url"]

        # 字幕/トランスクリプト取得（オプション）
        transcript_text = await self._get_transcript(video_id)

        # タグ抽出（タイトルとdescriptionから）
        tags = self._extract_tags(title, description)

        discovery = {
            "type": "youtube",
            "video_id": video_id,
            "title": title,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "description": description,  # ✅ 完全な説明文を保存
            "transcript": transcript_text,  # ✅ 完全なトランスクリプトを保存
            "channel": channel_name,
            "category": category,
            "tags": tags,
            "thumbnail": thumbnail_url,
            "published_at": published_at,
            "discovered_at": datetime.now(timezone.utc).isoformat(),
            "source": f"youtube:{channel_name}"
        }

        return discovery

    async def _get_transcript(self, video_id: str) -> str | None:
        """
        字幕/トランスクリプトを取得

        Args:
            video_id: YouTube Video ID

        Returns:
            トランスクリプトテキスト or None
        """
        try:
            loop = asyncio.get_event_loop()
            transcript_list = await loop.run_in_executor(
                None, YouTubeTranscriptApi.get_transcript, video_id, ["ja", "en"]
            )
            # テキストを結合
            transcript_text = " ".join([entry["text"] for entry in transcript_list])
            logger.debug(f"✅ Transcript retrieved for {video_id}: {len(transcript_text)} chars")
            return transcript_text
        except (TranscriptsDisabled, NoTranscriptFound):
            logger.debug(f"⚠️  No transcript available for {video_id}")
            return None
        except Exception as e:
            logger.warning(f"⚠️  Failed to get transcript for {video_id}: {e}")
            return None

    def _extract_tags(self, title: str, description: str) -> list[str]:
        """
        タイトルと説明からタグを抽出

        Args:
            title: タイトル
            description: 説明

        Returns:
            タグリスト
        """
        # 簡易的なキーワード抽出（後で改善可能）
        keywords = [
            "python", "javascript", "typescript", "react", "vue", "nextjs",
            "ai", "ml", "llm", "chatgpt", "claude", "mcp",
            "web", "frontend", "backend", "fullstack",
            "tutorial", "guide", "tips", "best practices"
        ]

        text = (title + " " + description).lower()
        found_tags = [kw for kw in keywords if kw in text]

        return found_tags[:10]  # 最大10個

    async def _save_discoveries(self, discoveries: list[dict[str, Any]]):
        """
        発見データをキャッシュに保存

        Args:
            discoveries: 発見データリスト
        """
        cache_file = self.cache_dir / "youtube_discoveries.jsonl"
        try:
            with open(cache_file, "a", encoding="utf-8") as f:
                for discovery in discoveries:
                    f.write(json.dumps(discovery, ensure_ascii=False) + "\n")
            logger.info(f"✅ Saved {len(discoveries)} YouTube discoveries to cache")
        except Exception as e:
            logger.error(f"❌ Failed to save discoveries: {e}")


async def main():
    """CLIエントリーポイント

    - デフォルト: 過去24時間の増分チェック（既存動作）
    - --full-history: 各チャンネルの履歴をバックフィル取得

    なぜ:
        手軽に「最近だけ」と「履歴フルバックフィル」を切り替えて実行できるようにするため。
    """
    import argparse
    import sys
    from pathlib import Path

    # プロジェクトルートに移動
    project_root = Path(__file__).parent.parent.parent.parent
    sys.path.insert(0, str(project_root))

    # ロギング設定
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    parser = argparse.ArgumentParser(description="YouTube Monitor CLI")
    parser.add_argument(
        "--hours-back",
        type=int,
        default=24,
        help="何時間前までの動画を取得するか（増分モード時のデフォルト: 24）",
    )
    parser.add_argument(
        "--full-history",
        action="store_true",
        help="各チャンネルのアップロード履歴をバックフィル（全件取得）",
    )
    parser.add_argument(
        "--max-per-channel",
        type=int,
        default=None,
        help="チャンネルごとの最大取得件数（省略時は制限なし）",
    )

    args = parser.parse_args()

    # .envからAPIキーをロード
    from dotenv import load_dotenv

    load_dotenv(project_root / ".env")

    # YouTubeMonitor初期化
    monitor = YouTubeMonitor(project_root)

    if args.full_history:
        # 履歴バックフィル
        print("\n🎬 YouTube Monitor - Full History Backfill")
        print("=" * 60)
        cutoff: datetime | None = None
        discoveries = await monitor.backfill_all_channels(
            max_videos_per_channel=args.max_per_channel,
            cutoff_published_at=cutoff,
        )

        print(f"\n✅ Backfill completed: {len(discoveries)} videos discovered")
        for disc in discoveries[:5]:  # 最初の5件を表示
            print(f"\n📺 {disc['title']}")
            print(f"   Channel: {disc['channel']}")
            print(f"   URL: {disc['url']}")
            print(f"   Tags: {', '.join(disc['tags'])}")
    else:
        # デフォルト: 過去 N 時間の増分チェック
        print("\n🎬 YouTube Monitor - Incremental Channel Check")
        print("=" * 60)
        discoveries = await monitor.check_all_channels(hours_back=args.hours_back)

        print(f"\n✅ Found {len(discoveries)} new videos")
        for disc in discoveries[:5]:  # 最初の5件を表示
            print(f"\n📺 {disc['title']}")
            print(f"   Channel: {disc['channel']}")
            print(f"   URL: {disc['url']}")
            print(f"   Tags: {', '.join(disc['tags'])}")
            if disc["transcript"]:
                print(f"   Transcript: {disc['transcript'][:100]}...")


if __name__ == "__main__":
    asyncio.run(main())
