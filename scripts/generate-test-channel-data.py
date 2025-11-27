#!/usr/bin/env python3
"""
テストチャンネルデータ生成スクリプト

YouTube Data API v3を使わずにリアルなチャンネルデータを生成し、
ROI計算ロジックのテストを可能にします。
"""

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# ロギング設定
import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# リアルなチャンネルデータのテンプレート
CHANNEL_TEMPLATES = {
    "web_dev": {
        "channels": [
            {
                "channel_id": "UC-8StccU36_gzP5eqBzuqbg",
                "channel_name": "Fireship",
                "description": "High-intensity ⚡ code tutorials and tech news to help you ship your app faster.",
                "subscriber_range": (2_000_000, 3_000_000),
                "video_range": (300, 500),
                "view_range": (200_000_000, 300_000_000),
            },
            {
                "channel_id": "UCsBjURrPoezykLs9EqgamOA",
                "channel_name": "Fireship (Main)",
                "description": "Practical developer tutorials",
                "subscriber_range": (500_000, 1_000_000),
                "video_range": (100, 200),
                "view_range": (50_000_000, 100_000_000),
            },
        ]
    },
    "tutorial": {
        "channels": [
            {
                "channel_id": "UC8butISFwT-Wl7EV0hUK0BQ",
                "channel_name": "freeCodeCamp.org",
                "description": "Learn to code for free.",
                "subscriber_range": (9_000_000, 10_000_000),
                "video_range": (1_400, 1_600),
                "view_range": (500_000_000, 700_000_000),
            }
        ]
    },
    "general_tech": {
        "channels": [
            {
                "channel_id": "UCXuqSBlHAE6Xw-yeJA0Tunw",
                "channel_name": "Linus Tech Tips",
                "description": "Technology reviews and commentary",
                "subscriber_range": (15_000_000, 16_000_000),
                "video_range": (6_000, 7_000),
                "view_range": (7_000_000_000, 8_000_000_000),
            }
        ]
    },
}

# 動画タイトルのテンプレート
VIDEO_TITLE_TEMPLATES = [
    "Getting Started with {topic}",
    "{topic} Tutorial for Beginners",
    "Advanced {topic} Techniques",
    "10 {topic} Tips You Need to Know",
    "Building a {topic} Project from Scratch",
    "Common {topic} Mistakes and How to Fix Them",
    "{topic} Best Practices in 2025",
    "Complete {topic} Course",
    "{topic} in 100 Seconds",
    "Why {topic} is Important",
]

TECH_TOPICS = [
    "React",
    "Python",
    "TypeScript",
    "Docker",
    "Kubernetes",
    "AWS",
    "Web Development",
    "Machine Learning",
    "API Design",
    "Database Design",
    "Git",
    "DevOps",
    "Cybersecurity",
    "Cloud Computing",
    "Microservices",
]


def generate_video(
    channel_name: str, channel_category: str, days_ago: int
) -> dict[str, Any]:
    """
    1つの動画データを生成

    Args:
        channel_name: チャンネル名
        channel_category: カテゴリ
        days_ago: 何日前に公開されたか

    Returns:
        動画データ辞書
    """
    topic = random.choice(TECH_TOPICS)
    title_template = random.choice(VIDEO_TITLE_TEMPLATES)
    title = title_template.format(topic=topic)

    video_id = f"test_{random.randint(1000, 9999)}_{days_ago}"

    published_at = datetime.now(timezone.utc) - timedelta(days=days_ago)
    discovered_at = published_at + timedelta(hours=random.randint(1, 48))

    # 視聴回数は公開日からの経過日数で変動
    age_factor = max(1, 30 - days_ago)  # 新しい動画ほど視聴回数が少ない
    base_views = random.randint(10_000, 100_000)
    view_count = base_views * age_factor

    return {
        "video_id": video_id,
        "title": title,
        "published_at": published_at.isoformat(),
        "view_count": view_count,
        "like_count": int(view_count * random.uniform(0.02, 0.05)),
        "comment_count": int(view_count * random.uniform(0.001, 0.01)),
    }


def generate_channel_data(
    config_path: Path, num_videos_per_channel: int = 50
) -> dict[str, Any]:
    """
    チャンネルデータを生成

    Args:
        config_path: youtube_channels.json のパス
        num_videos_per_channel: チャンネルあたりの動画数

    Returns:
        生成されたチャンネルデータ
    """
    # 設定ファイルを読み込み
    if not config_path.exists():
        logger.error(f"設定ファイルが見つかりません: {config_path}")
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, encoding="utf-8") as f:
        config_data = json.load(f)

    # 既存の配列形式をサポート
    channels_to_generate = []
    if isinstance(config_data, list):
        for channel in config_data:
            category = channel.get("category", "general_tech")
            if category in CHANNEL_TEMPLATES:
                # テンプレートからチャンネルを探す
                for template in CHANNEL_TEMPLATES[category]["channels"]:
                    if template["channel_id"] == channel.get("channel_id"):
                        channels_to_generate.append(
                            {**template, "priority": channel.get("priority", 3)}
                        )
                        break

    logger.info(f"📊 {len(channels_to_generate)}チャンネルのテストデータを生成します")

    # チャンネルデータ生成
    all_channels: dict[str, dict[str, Any]] = {}

    for channel_template in channels_to_generate:
        channel_id = channel_template["channel_id"]
        channel_name = channel_template["channel_name"]

        # ランダムな統計情報を生成
        subscriber_count = random.randint(*channel_template["subscriber_range"])
        video_count = random.randint(*channel_template["video_range"])
        view_count = random.randint(*channel_template["view_range"])

        # 過去30日間の動画を生成
        videos = []
        for days_ago in range(30):
            if random.random() < 0.3:  # 30%の確率で動画を生成
                video = generate_video(
                    channel_name=channel_name,
                    channel_category="tutorial",
                    days_ago=days_ago,
                )
                videos.append(video)

        # 動画数を調整
        if len(videos) > num_videos_per_channel:
            videos = videos[:num_videos_per_channel]

        # 動画統計のサマリー
        total_views = sum(v["view_count"] for v in videos)
        total_likes = sum(v["like_count"] for v in videos)
        avg_views = total_views // len(videos) if videos else 0

        # チャンネルデータを構築
        channel_data = {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "description": channel_template["description"],
            "subscriber_count": subscriber_count,
            "video_count": video_count,
            "view_count": view_count,
            "published_at": "2014-12-18T18:46:58Z",  # 固定値
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "category": "tutorial",  # デフォルト
            "priority": channel_template.get("priority", 3),
            "videos": videos,
            "video_count_fetched": len(videos),
            "video_statistics": {
                "total_views": total_views,
                "total_likes": total_likes,
                "average_views_per_video": avg_views,
            },
        }

        all_channels[channel_id] = channel_data

        logger.info(
            f"✅ チャンネル '{channel_name}': {len(videos)}動画, "
            f"{subscriber_count:,}登録者"
        )

    # 出力データの構造化
    output_data = {
        "version": "1.0",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "total_channels": len(all_channels),
        "total_videos": sum(len(ch["videos"]) for ch in all_channels.values()),
        "channels": all_channels,
        "collection_metadata": {
            "category_filter": None,
            "priority_filter": None,
            "enrichment_enabled": True,
            "test_data": True,  # テストデータであることを明示
        },
    }

    return output_data


def generate_discovery_data(channel_data: dict[str, Any]) -> list[str]:
    """
    youtube_discoveries.jsonl 形式のデータを生成

    Args:
        channel_data: チャンネルデータ

    Returns:
        JSONL形式の文字列リスト
    """
    discoveries = []

    for channel_id, channel in channel_data["channels"].items():
        channel_name = channel["channel_name"]
        category = channel.get("category", "tutorial")

        for video in channel.get("videos", []):
            discovery = {
                "type": "youtube",
                "video_id": video["video_id"],
                "title": video["title"],
                "url": f"https://www.youtube.com/watch?v={video['video_id']}",
                "description": f"Test video about {video['title']}",
                "channel": channel_name,
                "category": category,
                "tags": [],
                "thumbnail": f"https://i.ytimg.com/vi/{video['video_id']}/hqdefault.jpg",
                "published_at": video["published_at"],
                "discovered_at": datetime.now(timezone.utc).isoformat(),
                "source": f"youtube:{channel_name}",
                "test_data": True,  # テストデータであることを明示
            }
            discoveries.append(json.dumps(discovery, ensure_ascii=False))

    return discoveries


def update_quota_tracker(quota_file: Path, quota_used: int, operation_count: int) -> None:
    """
    Quotaトラッカーを更新

    Args:
        quota_file: youtube_quota.json のパス
        quota_used: 使用したQuota量
        operation_count: 操作回数
    """
    # 既存のQuotaデータを読み込み
    if quota_file.exists():
        with open(quota_file, encoding="utf-8") as f:
            quota_data = json.load(f)
    else:
        quota_data = {
            "quota_used": 0,
            "last_reset": datetime.now(timezone.utc).isoformat(),
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "operation_history": [],
        }

    # Quota使用量を更新
    quota_data["quota_used"] += quota_used
    quota_data["last_updated"] = datetime.now(timezone.utc).isoformat()

    # 操作履歴に追加
    quota_data["operation_history"].append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "operation": "TEST_DATA_GENERATION",
            "cost": quota_used,
            "count": operation_count,
            "total_used": quota_data["quota_used"],
            "metadata": {
                "test_data": True,
                "source": "generate-test-channel-data.py",
            },
        }
    )

    # 保存
    with open(quota_file, "w", encoding="utf-8") as f:
        json.dump(quota_data, f, ensure_ascii=False, indent=2)

    logger.info(f"✅ Quotaトラッカーを更新しました（テストデータとして記録）")


def main() -> None:
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="YouTubeチャンネルテストデータ生成スクリプト"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/youtube_channels.json"),
        help="チャンネル設定ファイルのパス",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(".tech_cache/youtube_channel_data.json"),
        help="出力ファイルパス",
    )
    parser.add_argument(
        "--append-discoveries",
        action="store_true",
        help="既存のyoutube_discoveries.jsonlに追記",
    )
    parser.add_argument(
        "--videos-per-channel",
        type=int,
        default=50,
        help="チャンネルあたりの動画数（デフォルト: 50）",
    )

    args = parser.parse_args()

    # チャンネルデータ生成
    logger.info("🚀 テストチャンネルデータ生成を開始します...")

    try:
        channel_data = generate_channel_data(
            config_path=args.config,
            num_videos_per_channel=args.videos_per_channel,
        )

        # チャンネルデータを保存
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(channel_data, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ チャンネルデータを保存しました: {args.output}")

        # 発見データを生成
        if args.append_discoveries:
            discoveries = generate_discovery_data(channel_data)
            discovery_file = args.output.parent / "youtube_discoveries.jsonl"

            mode = "a" if discovery_file.exists() else "w"
            with open(discovery_file, mode, encoding="utf-8") as f:
                for discovery in discoveries:
                    f.write(discovery + "\n")

            logger.info(
                f"✅ {len(discoveries)}件の発見データを追記しました: {discovery_file}"
            )

        # Quotaトラッカー更新（テストデータとして記録）
        quota_file = args.output.parent / "youtube_quota.json"
        estimated_quota = 0  # テストデータなので実際のQuotaは使用していない
        update_quota_tracker(quota_file, estimated_quota, len(channel_data["channels"]))

        # サマリー表示
        logger.info("\n" + "=" * 60)
        logger.info("📊 テストデータ生成完了サマリー")
        logger.info("=" * 60)
        logger.info(f"  チャンネル数: {channel_data['total_channels']}")
        logger.info(f"  動画数: {channel_data['total_videos']}")
        logger.info(f"  出力ファイル: {args.output}")
        if args.append_discoveries:
            logger.info(
                f"  発見データ: {args.output.parent / 'youtube_discoveries.jsonl'}"
            )
        logger.info("=" * 60)

        logger.info(
            "\n💡 次のステップ: パフォーマンス分析を実行してROI計算をテスト"
        )
        logger.info("   python3 src/tech_auto_adopter/analytics/performance_analyzer.py")

    except Exception as e:
        logger.exception(f"❌ エラーが発生しました: {e}")
        raise


if __name__ == "__main__":
    main()
