#!/usr/bin/env python3
"""
YouTube Statistics Fetcher

YouTube Data API v3を使用して動画の統計情報を取得
"""

import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class YouTubeStatsFetcher:
    """YouTube動画の統計情報取得クラス"""

    def __init__(self, api_key: str | None = None):
        """
        初期化

        Args:
            api_key: YouTube Data API Key
        """
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "YouTube API Key not found. Set YOUTUBE_API_KEY or GOOGLE_API_KEY environment variable."
            )

        self.base_url = "https://www.googleapis.com/youtube/v3"

    async def get_video_stats(self, video_id: str) -> dict[str, Any] | None:
        """
        動画の統計情報を取得

        Args:
            video_id: YouTube動画ID

        Returns:
            統計情報の辞書、エラー時はNone
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/videos",
                    params={
                        "part": "statistics,snippet",
                        "id": video_id,
                        "key": self.api_key,
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()

                if not data.get("items"):
                    logger.warning(f"No data found for video ID: {video_id}")
                    return None

                item = data["items"][0]
                stats = item.get("statistics", {})
                snippet = item.get("snippet", {})

                return {
                    "video_id": video_id,
                    "view_count": int(stats.get("viewCount", 0)),
                    "like_count": int(stats.get("likeCount", 0)),
                    "comment_count": int(stats.get("commentCount", 0)),
                    "favorite_count": int(stats.get("favoriteCount", 0)),
                    "published_at": snippet.get("publishedAt"),
                    "channel_title": snippet.get("channelTitle"),
                    "title": snippet.get("title"),
                }

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching stats for {video_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error fetching stats for {video_id}: {e}")
            return None

    def extract_video_id_from_url(self, url: str) -> str | None:
        """
        YouTube URLから動画IDを抽出

        Args:
            url: YouTube動画URL

        Returns:
            動画ID、抽出失敗時はNone
        """
        # パターン1: https://www.youtube.com/watch?v=VIDEO_ID
        if "youtube.com/watch?v=" in url:
            return url.split("v=")[1].split("&")[0]

        # パターン2: https://youtu.be/VIDEO_ID
        if "youtu.be/" in url:
            return url.split("youtu.be/")[1].split("?")[0]

        logger.warning(f"Could not extract video ID from URL: {url}")
        return None

    async def get_video_stats_from_url(self, url: str) -> dict[str, Any] | None:
        """
        YouTube URLから統計情報を取得

        Args:
            url: YouTube動画URL

        Returns:
            統計情報の辞書、エラー時はNone
        """
        video_id = self.extract_video_id_from_url(url)
        if not video_id:
            return None

        return await self.get_video_stats(video_id)

    def calculate_popularity_score(
        self,
        view_count: int,
        like_count: int,
        comment_count: int,
        days_since_published: int = 1,
    ) -> float:
        """
        人気度スコアを計算（0-100）

        Args:
            view_count: 再生回数
            like_count: いいね数
            comment_count: コメント数
            days_since_published: 公開からの日数

        Returns:
            人気度スコア（0-100）
        """
        # エンゲージメント率計算
        engagement_rate = 0.0
        if view_count > 0:
            engagement_rate = (like_count + comment_count) / view_count

        # 1日あたりの再生回数
        daily_views = view_count / max(days_since_published, 1)

        # スコア計算（対数スケールで正規化）
        # - 再生回数: 50% (100万再生で満点)
        # - エンゲージメント率: 30% (5%で満点)
        # - コメント数: 20% (1000コメントで満点)

        import math

        view_score = min(100, (math.log10(max(daily_views, 1)) / math.log10(1000000)) * 100)
        engagement_score = min(100, (engagement_rate / 0.05) * 100)
        comment_score = min(100, (math.log10(max(comment_count, 1)) / math.log10(1000)) * 100)

        # 加重平均
        total_score = (view_score * 0.5) + (engagement_score * 0.3) + (comment_score * 0.2)

        return round(total_score, 2)


async def fetch_stats_for_url(url: str) -> dict[str, Any] | None:
    """
    URLから統計情報を取得（便利関数）

    Args:
        url: YouTube動画URL

    Returns:
        統計情報の辞書
    """
    fetcher = YouTubeStatsFetcher()
    return await fetcher.get_video_stats_from_url(url)


async def calculate_popularity_for_url(url: str) -> float:
    """
    URLから人気度スコアを計算（便利関数）

    Args:
        url: YouTube動画URL

    Returns:
        人気度スコア（0-100）
    """
    fetcher = YouTubeStatsFetcher()
    stats = await fetcher.get_video_stats_from_url(url)

    if not stats:
        return 0.0

    from datetime import datetime

    # 公開からの日数計算
    published_at = stats.get("published_at")
    days_since_published = 1
    if published_at:
        try:
            published_date = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            days_since_published = max(1, (datetime.now() - published_date.replace(tzinfo=None)).days)
        except Exception:
            pass

    return fetcher.calculate_popularity_score(
        view_count=stats["view_count"],
        like_count=stats["like_count"],
        comment_count=stats["comment_count"],
        days_since_published=days_since_published,
    )
