#!/usr/bin/env python3
"""
YouTube Data API v3 Client

YouTube Data API v3との統合クライアント
チャンネル情報、動画統計、Quota使用量の追跡を提供
"""

import logging
import os
from datetime import datetime, timezone
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class YouTubeClient:
    """YouTube Data API v3クライアント"""

    # API エンドポイント
    API_BASE_URL = "https://www.googleapis.com/youtube/v3"

    # Quota コスト定義
    QUOTA_COSTS = {
        "search.list": 100,
        "videos.list": 1,
        "channels.list": 1,
        "playlistItems.list": 1,
        "commentThreads.list": 1,
    }

    def __init__(self, api_key: str | None = None):
        """
        初期化

        Args:
            api_key: YouTube Data API v3キー（Noneの場合は環境変数から取得）
        """
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "YouTube API Key not found. Set YOUTUBE_API_KEY environment variable."
            )

        self.client = httpx.Client(timeout=30.0)
        self._quota_used = 0

    def __del__(self):
        """クリーンアップ"""
        if hasattr(self, "client"):
            self.client.close()

    def _make_request(
        self, endpoint: str, params: dict[str, Any], quota_cost: int
    ) -> dict[str, Any]:
        """
        API リクエストを実行

        Args:
            endpoint: APIエンドポイント
            params: リクエストパラメータ
            quota_cost: Quotaコスト

        Returns:
            APIレスポンス

        Raises:
            httpx.HTTPError: API リクエストエラー
        """
        url = f"{self.API_BASE_URL}/{endpoint}"
        params["key"] = self.api_key

        try:
            response = self.client.get(url, params=params)
            response.raise_for_status()

            # Quota使用量を記録
            self._quota_used += quota_cost
            logger.debug(
                f"API request: {endpoint}, Quota cost: {quota_cost}, "
                f"Total used: {self._quota_used}"
            )

            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Request error: {e}")
            raise

    def get_channel_info(self, channel_id: str) -> dict[str, Any]:
        """
        チャンネル情報を取得

        Args:
            channel_id: チャンネルID

        Returns:
            チャンネル情報辞書
        """
        try:
            response = self._make_request(
                "channels",
                params={
                    "part": "snippet,statistics,contentDetails",
                    "id": channel_id,
                },
                quota_cost=self.QUOTA_COSTS["channels.list"],
            )

            items = response.get("items", [])
            if not items:
                logger.warning(f"Channel not found: {channel_id}")
                return {}

            channel = items[0]
            snippet = channel.get("snippet", {})
            statistics = channel.get("statistics", {})

            return {
                "channel_id": channel_id,
                "channel_name": snippet.get("title"),
                "description": snippet.get("description"),
                "published_at": snippet.get("publishedAt"),
                "country": snippet.get("country"),
                "custom_url": snippet.get("customUrl"),
                "subscriber_count": int(statistics.get("subscriberCount", 0)),
                "video_count": int(statistics.get("videoCount", 0)),
                "view_count": int(statistics.get("viewCount", 0)),
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.error(f"Failed to fetch channel info for {channel_id}: {e}")
            return {}

    def search_channels(
        self, query: str, max_results: int = 10
    ) -> list[dict[str, Any]]:
        """
        チャンネルを検索

        Args:
            query: 検索クエリ
            max_results: 最大結果数（デフォルト: 10）

        Returns:
            チャンネル情報のリスト
        """
        try:
            response = self._make_request(
                "search",
                params={
                    "part": "snippet",
                    "q": query,
                    "type": "channel",
                    "maxResults": max_results,
                },
                quota_cost=self.QUOTA_COSTS["search.list"],
            )

            channels = []
            for item in response.get("items", []):
                channel_id = item["id"]["channelId"]
                # 詳細情報を取得
                channel_info = self.get_channel_info(channel_id)
                if channel_info:
                    channels.append(channel_info)

            return channels
        except Exception as e:
            logger.error(f"Failed to search channels for '{query}': {e}")
            return []

    def get_channel_videos(
        self, channel_id: str, max_results: int = 50
    ) -> list[dict[str, Any]]:
        """
        チャンネルの動画リストを取得

        Args:
            channel_id: チャンネルID
            max_results: 最大結果数（デフォルト: 50）

        Returns:
            動画情報のリスト
        """
        try:
            # チャンネルの uploads プレイリストIDを取得
            response = self._make_request(
                "channels",
                params={
                    "part": "contentDetails",
                    "id": channel_id,
                },
                quota_cost=self.QUOTA_COSTS["channels.list"],
            )

            items = response.get("items", [])
            if not items:
                logger.warning(f"Channel not found: {channel_id}")
                return []

            uploads_playlist_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

            # プレイリストから動画IDを取得
            playlist_response = self._make_request(
                "playlistItems",
                params={
                    "part": "contentDetails",
                    "playlistId": uploads_playlist_id,
                    "maxResults": max_results,
                },
                quota_cost=self.QUOTA_COSTS["playlistItems.list"],
            )

            video_ids = [
                item["contentDetails"]["videoId"]
                for item in playlist_response.get("items", [])
            ]

            if not video_ids:
                return []

            # 動画の詳細情報を取得（最大50件ずつ）
            videos = []
            for i in range(0, len(video_ids), 50):
                batch_ids = video_ids[i : i + 50]
                video_response = self._make_request(
                    "videos",
                    params={
                        "part": "snippet,statistics",
                        "id": ",".join(batch_ids),
                    },
                    quota_cost=self.QUOTA_COSTS["videos.list"],
                )

                for video in video_response.get("items", []):
                    snippet = video.get("snippet", {})
                    statistics = video.get("statistics", {})

                    videos.append(
                        {
                            "video_id": video["id"],
                            "title": snippet.get("title"),
                            "published_at": snippet.get("publishedAt"),
                            "view_count": int(statistics.get("viewCount", 0)),
                            "like_count": int(statistics.get("likeCount", 0)),
                            "comment_count": int(statistics.get("commentCount", 0)),
                        }
                    )

            return videos
        except Exception as e:
            logger.error(f"Failed to fetch videos for channel {channel_id}: {e}")
            return []

    def get_quota_usage(self) -> int:
        """
        現在のQuota使用量を取得

        Returns:
            使用済みQuota量
        """
        return self._quota_used

    def reset_quota_usage(self) -> None:
        """Quota使用量をリセット"""
        self._quota_used = 0


class YouTubeDataCollector:
    """YouTube データ収集マネージャー"""

    def __init__(self, api_key: str | None = None, cache_dir: str = ".tech_cache"):
        """
        初期化

        Args:
            api_key: YouTube Data API v3キー
            cache_dir: キャッシュディレクトリ
        """
        self.client = YouTubeClient(api_key)
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def collect_channel_data(
        self, channel_ids: list[str] | None = None, search_queries: list[str] | None = None
    ) -> dict[str, dict[str, Any]]:
        """
        チャンネルデータを収集

        Args:
            channel_ids: 直接指定するチャンネルIDのリスト
            search_queries: 検索クエリのリスト

        Returns:
            チャンネルID → チャンネルデータの辞書
        """
        all_channels: dict[str, dict[str, Any]] = {}

        # 直接指定されたチャンネル
        if channel_ids:
            logger.info(f"Collecting data for {len(channel_ids)} specified channels...")
            for channel_id in channel_ids:
                channel_info = self.client.get_channel_info(channel_id)
                if channel_info:
                    all_channels[channel_id] = channel_info

        # 検索クエリからチャンネルを発見
        if search_queries:
            logger.info(f"Searching channels with {len(search_queries)} queries...")
            for query in search_queries:
                channels = self.client.search_channels(query, max_results=10)
                for channel in channels:
                    channel_id = channel["channel_id"]
                    if channel_id not in all_channels:
                        all_channels[channel_id] = channel

        logger.info(
            f"✅ Collected data for {len(all_channels)} channels, "
            f"Quota used: {self.client.get_quota_usage()}"
        )

        return all_channels

    def enrich_channel_data(
        self, channels: dict[str, dict[str, Any]], include_videos: bool = True
    ) -> dict[str, dict[str, Any]]:
        """
        チャンネルデータを充実化（動画情報を追加）

        Args:
            channels: チャンネルデータ辞書
            include_videos: 動画情報を含めるか

        Returns:
            充実化されたチャンネルデータ
        """
        enriched_channels = {}

        for channel_id, channel_data in channels.items():
            enriched_data = channel_data.copy()

            if include_videos:
                logger.info(f"Fetching videos for channel: {channel_data.get('channel_name')}")
                videos = self.client.get_channel_videos(channel_id, max_results=50)
                enriched_data["videos"] = videos
                enriched_data["video_count_fetched"] = len(videos)

                # 動画統計のサマリー
                if videos:
                    total_views = sum(v["view_count"] for v in videos)
                    total_likes = sum(v["like_count"] for v in videos)
                    avg_views = total_views // len(videos) if videos else 0

                    enriched_data["video_statistics"] = {
                        "total_views": total_views,
                        "total_likes": total_likes,
                        "average_views_per_video": avg_views,
                    }

            enriched_channels[channel_id] = enriched_data

        logger.info(
            f"✅ Enriched {len(enriched_channels)} channels, "
            f"Total quota used: {self.client.get_quota_usage()}"
        )

        return enriched_channels
