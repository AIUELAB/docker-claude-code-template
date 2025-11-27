#!/usr/bin/env python3
"""
YouTube チャンネルデータ収集スクリプト

YouTube Data API v3を使用してチャンネル情報を収集し、
パフォーマンス分析用のデータを生成します。
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.youtube_client import YouTubeDataCollector

# ロギング設定
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def load_channel_config(config_path: Path) -> dict[str, Any]:
    """
    チャンネル設定ファイルを読み込み

    Args:
        config_path: 設定ファイルのパス

    Returns:
        設定ディクショナリ
    """
    if not config_path.exists():
        logger.error(f"設定ファイルが見つかりません: {config_path}")
        sys.exit(1)

    with open(config_path, encoding="utf-8") as f:
        config_data = json.load(f)

    # 既存の配列形式をサポート
    if isinstance(config_data, list):
        logger.info("既存の配列形式の設定ファイルを検出しました")
        # 配列形式を新しい辞書形式に変換
        channels_by_category: dict[str, list[dict[str, Any]]] = {}
        for channel in config_data:
            category = channel.get("category", "default")
            if category not in channels_by_category:
                channels_by_category[category] = []
            channels_by_category[category].append(channel)

        # 新しい形式に変換
        converted_config = {
            "version": "1.0",
            "channels": {},
            "collection_settings": {
                "max_videos_per_channel": 50,
                "include_video_statistics": True,
                "cache_directory": ".tech_cache",
                "output_file": "youtube_channel_data.json",
                "quota_limit_per_run": 1000,
                "enable_enrichment": True,
            },
        }

        for category, channels in channels_by_category.items():
            channel_ids = [ch.get("channel_id") for ch in channels if ch.get("channel_id")]
            avg_priority = sum(ch.get("priority", 3) for ch in channels) / len(channels)

            # 優先度を文字列に変換
            priority_str = "high" if avg_priority >= 4 else "medium" if avg_priority >= 3 else "low"

            converted_config["channels"][category] = {
                "description": f"{category}カテゴリのチャンネル",
                "channel_ids": channel_ids,
                "search_queries": [],
                "priority": priority_str,
                "collection_frequency": "daily" if avg_priority >= 4 else "weekly",
            }

        return converted_config

    return config_data


def save_channel_data(data: dict[str, Any], output_path: Path) -> None:
    """
    収集したチャンネルデータを保存

    Args:
        data: チャンネルデータ
        output_path: 出力ファイルパス
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    logger.info(f"✅ チャンネルデータを保存しました: {output_path}")


def update_quota_tracker(
    quota_file: Path, quota_used: int, channel_count: int, video_count: int
) -> None:
    """
    Quota使用量トラッカーを更新

    Args:
        quota_file: Quotaトラッカーファイルパス
        quota_used: 使用したQuota量
        channel_count: 収集したチャンネル数
        video_count: 収集した動画数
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
            "operation": "CHANNEL_COLLECTION",
            "cost": quota_used,
            "count": 1,
            "total_used": quota_data["quota_used"],
            "metadata": {
                "channel_count": channel_count,
                "video_count": video_count,
                "source": "collect-channel-data.py",
            },
        }
    )

    # 保存
    with open(quota_file, "w", encoding="utf-8") as f:
        json.dump(quota_data, f, ensure_ascii=False, indent=2)

    logger.info(
        f"✅ Quotaトラッカーを更新しました: 使用量 {quota_used}, 累計 {quota_data['quota_used']}"
    )


def collect_channels(
    config: dict[str, Any],
    category: str | None = None,
    priority: str | None = None,
    enable_enrichment: bool = True,
) -> dict[str, dict[str, Any]]:
    """
    設定に基づいてチャンネルデータを収集

    Args:
        config: チャンネル設定
        category: 特定のカテゴリのみ収集（Noneの場合は全て）
        priority: 特定の優先度のみ収集（Noneの場合は全て）
        enable_enrichment: 動画情報を含めるか

    Returns:
        収集したチャンネルデータ
    """
    collector = YouTubeDataCollector()
    channels_config = config["channels"]
    collection_settings = config.get("collection_settings", {})

    # 収集対象のカテゴリをフィルタリング
    target_categories = {}
    for cat_name, cat_config in channels_config.items():
        # カテゴリフィルタ
        if category and cat_name != category:
            continue

        # 優先度フィルタ
        if priority and cat_config.get("priority") != priority:
            continue

        target_categories[cat_name] = cat_config

    if not target_categories:
        logger.warning("収集対象のカテゴリがありません")
        return {}

    logger.info(f"📊 {len(target_categories)} カテゴリのチャンネルデータを収集します")

    # チャンネルデータ収集
    all_channels: dict[str, dict[str, Any]] = {}

    for cat_name, cat_config in target_categories.items():
        logger.info(f"\n🔍 カテゴリ '{cat_name}' を処理中...")

        channel_ids = cat_config.get("channel_ids", [])
        search_queries = cat_config.get("search_queries", [])

        # データ収集
        category_channels = collector.collect_channel_data(
            channel_ids=channel_ids, search_queries=search_queries
        )

        # カテゴリ情報を追加
        for channel_id, channel_data in category_channels.items():
            channel_data["category"] = cat_name
            channel_data["priority"] = cat_config.get("priority", "medium")
            all_channels[channel_id] = channel_data

        logger.info(
            f"✅ カテゴリ '{cat_name}': {len(category_channels)} チャンネル収集完了"
        )

    # 動画情報の充実化
    if enable_enrichment and collection_settings.get("include_video_statistics", True):
        logger.info("\n📹 動画統計情報を取得中...")
        max_videos = collection_settings.get("max_videos_per_channel", 50)

        # 動画情報を含めるかどうかをカスタマイズ
        for channel_id in all_channels.keys():
            all_channels[channel_id]["max_videos"] = max_videos

        all_channels = collector.enrich_channel_data(
            all_channels, include_videos=True
        )

    return all_channels


def main() -> None:
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="YouTube チャンネルデータ収集スクリプト"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/youtube_channels.json"),
        help="チャンネル設定ファイルのパス（デフォルト: config/youtube_channels.json）",
    )
    parser.add_argument(
        "--category", type=str, help="特定のカテゴリのみ収集（例: programming_education）"
    )
    parser.add_argument(
        "--priority", type=str, choices=["high", "medium", "low"], help="優先度でフィルタ"
    )
    parser.add_argument(
        "--no-enrichment", action="store_true", help="動画情報の充実化をスキップ"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="出力ファイルパス（デフォルト: .tech_cache/youtube_channel_data.json）",
    )
    parser.add_argument("--dry-run", action="store_true", help="実行せずに確認のみ")

    args = parser.parse_args()

    # 設定ファイル読み込み
    logger.info(f"📋 設定ファイルを読み込み中: {args.config}")
    config = load_channel_config(args.config)

    # Dry-runモード
    if args.dry_run:
        logger.info("\n🔍 DRY-RUN モード: 実際には実行しません")
        logger.info(f"\n設定ファイル: {args.config}")
        logger.info(f"カテゴリ数: {len(config['channels'])}")

        for cat_name, cat_config in config["channels"].items():
            if args.category and cat_name != args.category:
                continue
            if args.priority and cat_config.get("priority") != args.priority:
                continue

            logger.info(f"\nカテゴリ: {cat_name}")
            logger.info(f"  優先度: {cat_config.get('priority', 'medium')}")
            logger.info(
                f"  チャンネルID数: {len(cat_config.get('channel_ids', []))}"
            )
            logger.info(
                f"  検索クエリ数: {len(cat_config.get('search_queries', []))}"
            )

        logger.info("\n✅ Dry-run完了")
        return

    # チャンネルデータ収集
    logger.info("\n🚀 チャンネルデータ収集を開始します...")

    channels_data = collect_channels(
        config=config,
        category=args.category,
        priority=args.priority,
        enable_enrichment=not args.no_enrichment,
    )

    if not channels_data:
        logger.warning("⚠️  収集されたデータがありません")
        return

    # 統計情報
    total_videos = sum(
        len(ch.get("videos", [])) for ch in channels_data.values()
    )
    logger.info(f"\n📊 収集結果:")
    logger.info(f"  チャンネル数: {len(channels_data)}")
    logger.info(f"  動画数: {total_videos}")

    # 出力ファイルパス
    output_path = (
        args.output
        if args.output
        else Path(config["collection_settings"]["cache_directory"])
        / config["collection_settings"]["output_file"]
    )

    # 収集データの構造化
    output_data = {
        "version": config.get("version", "1.0"),
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "total_channels": len(channels_data),
        "total_videos": total_videos,
        "channels": channels_data,
        "collection_metadata": {
            "category_filter": args.category,
            "priority_filter": args.priority,
            "enrichment_enabled": not args.no_enrichment,
        },
    }

    # データ保存
    save_channel_data(output_data, output_path)

    # Quotaトラッカー更新
    quota_file = (
        Path(config["collection_settings"]["cache_directory"]) / "youtube_quota.json"
    )

    # Quotaの取得（YouTubeDataCollectorのclientから）
    from src.tech_auto_adopter.youtube_client import YouTubeClient

    # 新しいclientインスタンスを作成してQuota使用量を取得
    # （実際のcollector内のclientにアクセスできないため推定値を使用）
    estimated_quota = (
        len(channels_data) * 1 + total_videos * 1
    )  # channels.list + videos.list
    update_quota_tracker(quota_file, estimated_quota, len(channels_data), total_videos)

    logger.info(f"\n✅ チャンネルデータ収集が完了しました！")
    logger.info(f"📁 出力ファイル: {output_path}")
    logger.info(f"💰 使用Quota: 約{estimated_quota}ユニット")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\n\n⚠️  ユーザーによって中断されました")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"❌ エラーが発生しました: {e}")
        sys.exit(1)
