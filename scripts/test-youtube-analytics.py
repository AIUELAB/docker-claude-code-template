#!/usr/bin/env python3
"""
YouTube API Quota Analytics Test Script

Phase 4分析システムの統合テスト
"""

import asyncio
import json
import logging
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.analytics.stats_analyzer import QuotaStatsAnalyzer
from src.tech_auto_adopter.analytics.predictor import QuotaPredictor
from src.tech_auto_adopter.analytics.performance_analyzer import ChannelPerformanceAnalyzer
from src.tech_auto_adopter.analytics.anomaly_detector import AnomalyDetector


def print_section(title: str) -> None:
    """セクションタイトルを表示"""
    print()
    print("=" * 70)
    print(f"📊 {title}")
    print("=" * 70)
    print()


def print_dict(data: dict, indent: int = 2) -> None:
    """辞書を整形して表示"""
    print(json.dumps(data, indent=indent, ensure_ascii=False, default=str))


async def test_stats_analyzer():
    """統計分析モジュールのテスト"""
    print_section("1. QuotaStatsAnalyzer - 統計分析テスト")

    cache_dir = PROJECT_ROOT / ".tech_cache"
    quota_file = cache_dir / "youtube_quota.json"

    if not quota_file.exists():
        print(f"❌ Quotaファイルが見つかりません: {quota_file}")
        print("   先に YouTube Monitor を実行してデータを生成してください")
        return

    analyzer = QuotaStatsAnalyzer(quota_file)

    # 現在の統計
    print("1️⃣ 現在の統計情報:")
    stats = analyzer.get_current_stats()
    print_dict(stats)

    # 操作別内訳
    print("\n2️⃣ 操作別使用内訳:")
    operation_breakdown = analyzer.get_operation_breakdown()
    for operation, data in operation_breakdown.items():
        print(f"   {operation}: {data['count']}回, {data['total_cost']} units")

    # チャンネル別内訳
    print("\n3️⃣ チャンネル別使用内訳:")
    channel_breakdown = analyzer.get_channel_breakdown()
    for channel, data in channel_breakdown.items():
        print(f"   {channel}:")
        print(f"      操作回数: {data['count']}, コスト: {data['total_cost']} units")
        print(f"      優先度: {data['priority']}, 平均maxResults: {data['avg_max_results']}")

    # 時間帯別使用量
    print("\n4️⃣ 時間帯別使用量（上位5時間帯）:")
    hourly_usage = analyzer.get_hourly_usage()
    sorted_hours = sorted(hourly_usage.items(), key=lambda x: x[1], reverse=True)[:5]
    for hour, usage in sorted_hours:
        print(f"   {hour:02d}:00 - {usage} units")

    # トレンド分析
    print("\n5️⃣ トレンド分析（過去24時間）:")
    trend = analyzer.get_trend_analysis(hours_back=24)
    print_dict(trend)

    print("\n✅ QuotaStatsAnalyzer テスト完了")


async def test_predictor():
    """予測システムのテスト"""
    print_section("2. QuotaPredictor - 予測システムテスト")

    cache_dir = PROJECT_ROOT / ".tech_cache"
    quota_file = cache_dir / "youtube_quota.json"

    if not quota_file.exists():
        print(f"❌ Quotaファイルが見つかりません: {quota_file}")
        return

    predictor = QuotaPredictor(quota_file)

    # 1日予測
    print("1️⃣ 1日使用量予測（6時間サンプル）:")
    daily_prediction = predictor.predict_daily_usage(hours_sample=6)
    print_dict(daily_prediction)

    # 上限到達時間予測
    print("\n2️⃣ Quota上限到達時間予測:")
    time_prediction = predictor.predict_time_to_limit()
    print_dict(time_prediction)

    # チャンネル別予測
    print("\n3️⃣ チャンネル別使用量予測:")
    channel_predictions = predictor.predict_by_channel()
    for channel, data in channel_predictions.items():
        print(f"   {channel}: 予測1日コスト {data['predicted_daily_cost']} units ({data['estimated_percentage']}%)")

    # 使用トレンド
    print("\n4️⃣ 使用トレンド（過去7日間）:")
    trend = predictor.get_usage_trend(days_back=7)
    print(f"   トレンド: {trend['trend']}")
    print(f"   平均使用量: {trend['avg_daily_usage']} units/日")
    print(f"   最大: {trend['max_daily_usage']} units, 最小: {trend['min_daily_usage']} units")

    # 推奨事項
    print("\n5️⃣ 推奨事項:")
    recommendations = predictor.get_recommendations()
    for rec in recommendations:
        level_emoji = {
            "critical": "🚨",
            "warning": "⚠️",
            "info": "📊",
            "success": "✅"
        }.get(rec["level"], "ℹ️")
        print(f"   {level_emoji} [{rec['level'].upper()}] {rec['message']}")
        print(f"      → {rec['action']}")

    print("\n✅ QuotaPredictor テスト完了")


async def test_performance_analyzer():
    """パフォーマンス分析のテスト"""
    print_section("3. ChannelPerformanceAnalyzer - パフォーマンス分析テスト")

    cache_dir = PROJECT_ROOT / ".tech_cache"
    quota_file = cache_dir / "youtube_quota.json"
    discovery_file = cache_dir / "youtube_discoveries.jsonl"

    if not quota_file.exists():
        print(f"❌ Quotaファイルが見つかりません: {quota_file}")
        return

    if not discovery_file.exists():
        print(f"⚠️ 発見データファイルが見つかりません: {discovery_file}")
        print("   発見データなしで分析を実行します")

    analyzer = ChannelPerformanceAnalyzer(quota_file, discovery_file)

    # チャンネルROI
    print("1️⃣ チャンネル別ROI:")
    roi_data = analyzer.calculate_channel_roi()
    for channel, data in roi_data.items():
        print(f"   {channel}:")
        print(f"      ROIスコア: {data['roi_score']}, 効率性: {data['efficiency_rating']}")
        print(f"      コスト: {data['total_cost']} units, 発見数: {data['discoveries_count']}")

    # 活動状況分析
    print("\n2️⃣ チャンネル活動状況（過去7日間）:")
    activity = analyzer.analyze_channel_activity(days_back=7)
    for channel, data in activity.items():
        print(f"   {channel}:")
        print(f"      動画数: {data['video_count']}, アップロード頻度: {data['upload_frequency']} 動画/日")
        print(f"      平均視聴数: {data['avg_views_per_video']}")

    # チャンネル比較
    print("\n3️⃣ チャンネル総合比較（上位5チャンネル）:")
    comparison = analyzer.compare_channels()
    for i, channel_data in enumerate(comparison[:5], 1):
        print(f"   {i}. {channel_data['channel_name']}:")
        print(f"      総合スコア: {channel_data['total_score']}, ROI: {channel_data['roi_score']}")
        print(f"      効率性: {channel_data['efficiency_rating']}")

    # 高価値チャンネル
    print("\n4️⃣ 高価値チャンネル（TOP 3）:")
    high_value = analyzer.identify_high_value_channels(top_n=3)
    for i, channel_data in enumerate(high_value, 1):
        print(f"   {i}. {channel_data['channel_name']} - スコア: {channel_data['total_score']}")

    # 低パフォーマンスチャンネル
    print("\n5️⃣ 低パフォーマンスチャンネル:")
    underperforming = analyzer.identify_underperforming_channels(threshold=1.0)
    if underperforming:
        for channel_data in underperforming:
            print(f"   {channel_data['channel_name']}:")
            print(f"      ROI: {channel_data['roi_score']}, 推奨: {channel_data['recommendation']}")
    else:
        print("   なし（すべてのチャンネルが良好）")

    # 最適化提案
    print("\n6️⃣ 最適化提案:")
    suggestions = analyzer.get_optimization_suggestions()
    for suggestion in suggestions:
        level_emoji = {
            "warning": "⚠️",
            "success": "✅",
            "info": "📊"
        }.get(suggestion["level"], "ℹ️")
        print(f"   {level_emoji} [{suggestion['category']}]")
        print(f"      {suggestion['message']}")
        print(f"      → {suggestion['action']}")
        if suggestion.get("affected_channels"):
            print(f"      対象: {', '.join(suggestion['affected_channels'])}")

    print("\n✅ ChannelPerformanceAnalyzer テスト完了")


async def test_anomaly_detector():
    """異常検出のテスト"""
    print_section("4. AnomalyDetector - 異常検出テスト")

    cache_dir = PROJECT_ROOT / ".tech_cache"
    quota_file = cache_dir / "youtube_quota.json"

    if not quota_file.exists():
        print(f"❌ Quotaファイルが見つかりません: {quota_file}")
        return

    detector = AnomalyDetector(quota_file)

    # 使用量急増
    print("1️⃣ 使用量急増検出:")
    spikes = detector.detect_usage_spikes(hours_window=1, spike_threshold=2.0)
    if spikes:
        for spike in spikes[:3]:  # 上位3件
            print(f"   時間帯 {spike['hour']:02d}:00 - {spike['severity'].upper()}")
            print(f"      使用量: {spike['usage']} units (平均の{spike['spike_ratio']}倍)")
    else:
        print("   検出なし（正常）")

    # 異常な操作パターン
    print("\n2️⃣ 異常な操作パターン:")
    unusual_ops = detector.detect_unusual_operations()
    if unusual_ops:
        for op in unusual_ops:
            print(f"   {op['operation']} - {op['anomaly_type']}")
            print(f"      平均コスト: {op['avg_cost']}, 範囲: {op['min_cost']}-{op['max_cost']} units")
    else:
        print("   検出なし（正常）")

    # 失敗した操作
    print("\n3️⃣ 失敗した操作（過去24時間）:")
    failed_ops = detector.detect_failed_operations(hours_back=24)
    if failed_ops:
        for failure in failed_ops[:3]:  # 最初の3件
            print(f"   {failure['timestamp']}: {failure['operation']}")
            print(f"      問題: {failure['issue']}")
    else:
        print("   検出なし（正常）")

    # Quotaの無駄遣い
    print("\n4️⃣ Quotaの無駄遣い:")
    waste = detector.detect_quota_waste()
    if waste:
        for item in waste[:3]:  # 上位3件
            print(f"   {item['channel']} - {item['waste_type']}")
            print(f"      コスト: {item['total_cost']} units, サーチ: {item['search_count']}回")
            print(f"      推奨: {item['recommendation']}")
    else:
        print("   検出なし（正常）")

    # レート制限リスク
    print("\n5️⃣ レート制限リスク:")
    risk = detector.detect_rate_limit_risks()
    print(f"   リスクレベル: {risk['risk_level'].upper()}")
    print(f"   {risk['message']}")
    print(f"   使用率: {risk['usage_percentage']}%")
    if risk['will_exceed_today']:
        print(f"   ⚠️ 本日中に上限到達の可能性あり（約{risk['hours_to_limit']:.1f}時間後）")

    # 異常サマリー
    print("\n6️⃣ 異常検出サマリー:")
    summary = detector.get_anomaly_summary()
    print_dict(summary)

    print("\n✅ AnomalyDetector テスト完了")


async def generate_comprehensive_report():
    """包括的なレポートを生成"""
    print_section("5. 包括的な分析レポート生成")

    cache_dir = PROJECT_ROOT / ".tech_cache"
    quota_file = cache_dir / "youtube_quota.json"
    discovery_file = cache_dir / "youtube_discoveries.jsonl"

    if not quota_file.exists():
        print(f"❌ Quotaファイルが見つかりません: {quota_file}")
        return

    # 各分析モジュールのレポート生成
    print("📊 包括的なレポートを生成中...")

    analyzer = QuotaStatsAnalyzer(quota_file)
    predictor = QuotaPredictor(quota_file)
    performance = ChannelPerformanceAnalyzer(quota_file, discovery_file)
    anomaly = AnomalyDetector(quota_file)

    comprehensive_report = {
        "timestamp": "2025-10-29T12:00:00+00:00",
        "statistics": analyzer.generate_report(),
        "predictions": predictor.generate_forecast_report(),
        "performance": performance.generate_performance_report(),
        "anomalies": anomaly.detect_all_anomalies(),
    }

    # レポートをファイルに保存
    report_file = cache_dir / "analytics_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(comprehensive_report, f, indent=2, ensure_ascii=False, default=str)

    print(f"\n✅ 包括的なレポートを保存しました: {report_file}")
    print(f"   ファイルサイズ: {report_file.stat().st_size / 1024:.2f} KB")


async def main():
    """メインテスト実行"""
    # ロギング設定
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    print()
    print("🚀 YouTube API Quota Analytics - Phase 4 統合テスト")
    print()

    # テスト1: 統計分析
    await test_stats_analyzer()

    # テスト2: 予測システム
    await test_predictor()

    # テスト3: パフォーマンス分析
    await test_performance_analyzer()

    # テスト4: 異常検出
    await test_anomaly_detector()

    # テスト5: 包括的レポート生成
    await generate_comprehensive_report()

    print()
    print("=" * 70)
    print("🎉 Phase 4 すべてのテストが完了しました！")
    print("=" * 70)
    print()
    print("📁 生成されたファイル:")
    print(f"   統合レポート: .tech_cache/analytics_report.json")
    print()


if __name__ == "__main__":
    asyncio.run(main())
