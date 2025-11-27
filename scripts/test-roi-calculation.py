#!/usr/bin/env python3
"""
ROI計算テストスクリプト

生成されたテストデータを使用して、performance_analyzer.pyの
ROI計算ロジックをテストします。
"""

import argparse
import json
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.analytics.performance_analyzer import (
    ChannelPerformanceAnalyzer,
)

# ロギング設定
import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def print_section_header(title: str) -> None:
    """セクションヘッダーを表示"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_channel_roi(roi_data: dict) -> None:
    """チャンネル別ROIデータを表示"""
    print_section_header("📊 チャンネル別ROI分析結果")

    for channel_name, data in sorted(
        roi_data.items(), key=lambda x: x[1].get("roi_score", 0), reverse=True
    ):
        print(f"\n🎯 チャンネル: {channel_name}")
        print(f"   ROIスコア: {data.get('roi_score', 0):.2f}")
        print(f"   発見数: {data.get('discoveries_count', 0)}")
        print(f"   総コスト: {data.get('total_cost', 0)}")
        print(
            f"   発見あたりコスト: {data.get('cost_per_discovery', 0):.2f} Quota/発見"
        )
        print(f"   平均視聴回数: {data.get('avg_views', 0):,}")

        # 推奨事項
        if data.get("recommendation"):
            print(f"   💡 推奨: {data['recommendation']}")


def print_activity_analysis(activity_data: dict, days: int) -> None:
    """アクティビティ分析結果を表示"""
    print_section_header(f"📈 チャンネル活動分析（過去{days}日間）")

    for channel_name, data in sorted(
        activity_data.items(), key=lambda x: x[1].get("video_count", 0), reverse=True
    ):
        print(f"\n📺 チャンネル: {channel_name}")
        print(f"   新規動画数: {data.get('video_count', 0)}")
        print(f"   総視聴回数: {data.get('total_views', 0):,}")
        print(f"   総いいね数: {data.get('total_likes', 0):,}")
        print(f"   平均視聴回数/動画: {data.get('avg_views_per_video', 0):,}")
        print(f"   投稿頻度: {data.get('posting_frequency', 'N/A')} 動画/日")


def print_channel_comparison(comparison: list) -> None:
    """チャンネル比較結果を表示"""
    print_section_header("🔍 チャンネル総合比較")

    print(f"\n{'順位':<5} {'チャンネル':<30} {'ROI':<10} {'発見':<8} {'コスト':<10}")
    print("-" * 70)

    for rank, channel in enumerate(comparison, 1):
        channel_name = channel.get("channel_name", "Unknown")[:28]
        roi_score = channel.get("roi_score", 0)
        discoveries = channel.get("discoveries_count", 0)
        total_cost = channel.get("total_cost", 0)

        print(f"{rank:<5} {channel_name:<30} {roi_score:<10.2f} {discoveries:<8} {total_cost:<10}")


def print_underperforming_channels(underperforming: list, threshold: float) -> None:
    """低パフォーマンスチャンネルを表示"""
    if not underperforming:
        print(f"\n✅ 低パフォーマンスチャンネルはありません（閾値: {threshold}）")
        return

    print_section_header(f"⚠️ 低パフォーマンスチャンネル（ROI < {threshold}）")

    for channel in underperforming:
        channel_name = channel.get("channel_name", "Unknown")
        roi_score = channel.get("roi_score", 0)
        reason = channel.get("reason", "Unknown")

        print(f"\n📉 チャンネル: {channel_name}")
        print(f"   ROIスコア: {roi_score:.2f}")
        print(f"   理由: {reason}")


def load_channel_data(channel_data_file: Path) -> dict:
    """チャンネルデータを読み込み"""
    if not channel_data_file.exists():
        logger.error(f"チャンネルデータファイルが見つかりません: {channel_data_file}")
        return {}

    with open(channel_data_file, encoding="utf-8") as f:
        return json.load(f)


def print_data_summary(
    channel_data: dict, discovery_file: Path, quota_file: Path
) -> None:
    """データサマリーを表示"""
    print_section_header("📋 データサマリー")

    # チャンネルデータ
    print(f"\n📊 チャンネルデータ:")
    print(f"   チャンネル数: {channel_data.get('total_channels', 0)}")
    print(f"   動画数: {channel_data.get('total_videos', 0)}")
    print(f"   収集日時: {channel_data.get('collected_at', 'N/A')}")

    # テストデータかどうか
    if channel_data.get("collection_metadata", {}).get("test_data"):
        print("   ⚠️ テストデータ")

    # 発見データ
    if discovery_file.exists():
        with open(discovery_file, encoding="utf-8") as f:
            discovery_count = sum(1 for _ in f)
        print(f"\n📺 発見データ:")
        print(f"   発見数: {discovery_count}")

    # Quotaデータ
    if quota_file.exists():
        with open(quota_file, encoding="utf-8") as f:
            quota_data = json.load(f)
        print(f"\n💰 Quota使用量:")
        print(f"   使用量: {quota_data.get('quota_used', 0)}")
        print(
            f"   残り: {10000 - quota_data.get('quota_used', 0)} (デフォルト10,000)"
        )


def main() -> None:
    """メイン処理"""
    parser = argparse.ArgumentParser(description="ROI計算テストスクリプト")
    parser.add_argument(
        "--quota-file",
        type=Path,
        default=Path(".tech_cache/youtube_quota.json"),
        help="Quotaトラッカーファイルのパス",
    )
    parser.add_argument(
        "--discovery-file",
        type=Path,
        default=Path(".tech_cache/youtube_discoveries.jsonl"),
        help="発見データファイルのパス",
    )
    parser.add_argument(
        "--channel-data",
        type=Path,
        default=Path(".tech_cache/youtube_channel_data.json"),
        help="チャンネルデータファイルのパス",
    )
    parser.add_argument(
        "--days-back",
        type=int,
        default=7,
        help="アクティビティ分析の対象日数（デフォルト: 7）",
    )
    parser.add_argument(
        "--roi-threshold",
        type=float,
        default=1.0,
        help="低パフォーマンスチャンネルの閾値（デフォルト: 1.0）",
    )

    args = parser.parse_args()

    try:
        logger.info("🚀 ROI計算テストを開始します...")

        # チャンネルデータを読み込み
        channel_data = load_channel_data(args.channel_data)

        # データサマリー表示
        print_data_summary(channel_data, args.discovery_file, args.quota_file)

        # パフォーマンス分析器の初期化
        analyzer = ChannelPerformanceAnalyzer(
            quota_file=args.quota_file, discovery_file=args.discovery_file
        )

        # 1. チャンネル別ROI計算
        logger.info("📊 チャンネル別ROI計算中...")
        roi_data = analyzer.calculate_channel_roi()
        print_channel_roi(roi_data)

        # 2. チャンネル活動分析
        logger.info(f"📈 チャンネル活動分析中（過去{args.days_back}日間）...")
        activity_data = analyzer.analyze_channel_activity(days_back=args.days_back)
        print_activity_analysis(activity_data, args.days_back)

        # 3. チャンネル比較
        logger.info("🔍 チャンネル総合比較中...")
        comparison = analyzer.compare_channels()
        print_channel_comparison(comparison)

        # 4. 低パフォーマンスチャンネルの特定
        logger.info(f"⚠️ 低パフォーマンスチャンネル特定中（閾値: {args.roi_threshold}）...")
        underperforming = analyzer.identify_underperforming_channels(
            threshold=args.roi_threshold
        )
        print_underperforming_channels(underperforming, args.roi_threshold)

        # 成功サマリー
        print_section_header("✅ ROI計算テスト完了")
        print(f"\n📊 分析結果:")
        print(f"   チャンネル数: {len(roi_data)}")
        print(f"   総発見数: {sum(d.get('discoveries_count', 0) for d in roi_data.values())}")
        print(
            f"   平均ROIスコア: {sum(d.get('roi_score', 0) for d in roi_data.values()) / len(roi_data) if roi_data else 0:.2f}"
        )
        print(f"   低パフォーマンスチャンネル: {len(underperforming)}")

    except FileNotFoundError as e:
        logger.error(f"❌ ファイルが見つかりません: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"❌ エラーが発生しました: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
