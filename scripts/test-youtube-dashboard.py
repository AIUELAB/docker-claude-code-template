#!/usr/bin/env python3
"""
YouTube API Quota Dashboard 統合テスト

Phase 5 Webダッシュボードの包括的なテスト
"""

import asyncio
import sys
import time
from pathlib import Path

import httpx

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def print_section(title: str) -> None:
    """セクションタイトルを表示"""
    print()
    print("=" * 70)
    print(f"🧪 {title}")
    print("=" * 70)
    print()


async def test_health_endpoint():
    """ヘルスチェックエンドポイントのテスト"""
    print_section("1. ヘルスチェックエンドポイント")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8100/health", timeout=5.0)

            print(f"ステータスコード: {response.status_code}")
            print(f"レスポンス: {response.json()}")

            if response.status_code == 200:
                print("✅ ヘルスチェックテスト成功")
                return True
            else:
                print(f"❌ ヘルスチェック失敗: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ ヘルスチェックエラー: {e}")
        print("⚠️ ダッシュボードが起動していない可能性があります")
        print("   起動コマンド: python3 scripts/start-tech-dashboard.sh")
        return False


async def test_statistics_endpoint():
    """統計情報エンドポイントのテスト"""
    print_section("2. 統計情報エンドポイント (/api/statistics)")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8100/api/statistics", timeout=10.0)

            print(f"ステータスコード: {response.status_code}")

            if response.status_code == 200:
                data = response.json()

                # 現在の統計
                current_stats = data.get("current_stats", {})
                print(f"📊 現在のQuota使用率: {current_stats.get('usage_percentage', 0)}%")
                print(f"   使用量: {current_stats.get('quota_used', 0)} / {current_stats.get('quota_limit', 10000)} units")
                print(f"   操作回数: {current_stats.get('operations_today', 0)}回")

                # 操作別内訳
                operation_breakdown = data.get("operation_breakdown", {})
                print(f"\n📋 操作別内訳: {len(operation_breakdown)}種類")
                for operation, stats in list(operation_breakdown.items())[:3]:
                    print(f"   {operation}: {stats.get('count')}回, {stats.get('total_cost')} units")

                print("\n✅ 統計情報エンドポイントテスト成功")
                return True

            else:
                print(f"❌ 統計情報取得失敗: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ 統計情報取得エラー: {e}")
        return False


async def test_predictions_endpoint():
    """予測情報エンドポイントのテスト"""
    print_section("3. 予測情報エンドポイント (/api/predictions)")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8100/api/predictions", timeout=10.0)

            print(f"ステータスコード: {response.status_code}")

            if response.status_code == 200:
                data = response.json()

                # 1日予測
                daily_prediction = data.get("daily_prediction", {})
                print(f"📈 1日使用量予測: {daily_prediction.get('predicted_daily_usage', 0)} units")
                print(f"   使用率予測: {daily_prediction.get('predicted_usage_percentage', 0)}%")
                print(f"   信頼度: {daily_prediction.get('confidence_score', 0)}%")
                print(f"   上限超過予測: {'はい' if daily_prediction.get('will_exceed_limit', False) else 'いいえ'}")

                # 上限到達時間
                time_prediction = data.get("time_to_limit", {})
                hours_to_limit = time_prediction.get("time_to_limit_hours")
                if hours_to_limit:
                    print(f"\n⏱️ 上限到達予測時間: {hours_to_limit:.1f}時間後")
                else:
                    print(f"\n⏱️ 上限到達予測: 十分な余裕あり")

                # 推奨事項
                recommendations = data.get("recommendations", [])
                print(f"\n💡 推奨事項: {len(recommendations)}件")
                for rec in recommendations[:3]:
                    print(f"   [{rec.get('level').upper()}] {rec.get('message')}")

                print("\n✅ 予測情報エンドポイントテスト成功")
                return True

            else:
                print(f"❌ 予測情報取得失敗: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ 予測情報取得エラー: {e}")
        return False


async def test_performance_endpoint():
    """パフォーマンス分析エンドポイントのテスト"""
    print_section("4. パフォーマンス分析エンドポイント (/api/performance)")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8100/api/performance", timeout=10.0)

            print(f"ステータスコード: {response.status_code}")

            if response.status_code == 200:
                data = response.json()

                # チャンネル別ROI
                channel_roi = data.get("channel_roi", {})
                print(f"💰 チャンネル別ROI: {len(channel_roi)}チャンネル")
                for channel, stats in list(channel_roi.items())[:3]:
                    print(f"   {channel}: ROI {stats.get('roi_score')}, 効率性 {stats.get('efficiency_rating')}")

                # 高価値チャンネル
                high_value_channels = data.get("high_value_channels", [])
                print(f"\n⭐ 高価値チャンネル: {len(high_value_channels)}件")
                for channel_data in high_value_channels[:3]:
                    print(f"   {channel_data.get('channel_name')}: スコア {channel_data.get('total_score')}")

                # 最適化提案
                optimization_suggestions = data.get("optimization_suggestions", [])
                print(f"\n🔧 最適化提案: {len(optimization_suggestions)}件")
                for suggestion in optimization_suggestions[:2]:
                    print(f"   [{suggestion.get('category')}] {suggestion.get('message')}")

                print("\n✅ パフォーマンス分析エンドポイントテスト成功")
                return True

            else:
                print(f"❌ パフォーマンス分析取得失敗: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ パフォーマンス分析取得エラー: {e}")
        return False


async def test_anomalies_endpoint():
    """異常検出エンドポイントのテスト"""
    print_section("5. 異常検出エンドポイント (/api/anomalies)")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8100/api/anomalies", timeout=10.0)

            print(f"ステータスコード: {response.status_code}")

            if response.status_code == 200:
                data = response.json()

                # レート制限リスク
                rate_limit_risks = data.get("rate_limit_risks", {})
                print(f"⚠️ レート制限リスク: {rate_limit_risks.get('risk_level', 'unknown').upper()}")
                print(f"   メッセージ: {rate_limit_risks.get('message', 'データなし')}")
                print(f"   使用率: {rate_limit_risks.get('usage_percentage', 0)}%")

                # 使用量急増
                usage_spikes = data.get("usage_spikes", [])
                print(f"\n⚡ 使用量急増: {len(usage_spikes)}件")
                for spike in usage_spikes[:2]:
                    print(f"   {spike.get('hour')}:00 - {spike.get('usage')} units (平均の{spike.get('spike_ratio')}倍)")

                # Quota無駄遣い
                quota_waste = data.get("quota_waste", [])
                print(f"\n💸 Quota無駄遣い: {len(quota_waste)}件")
                for waste in quota_waste[:2]:
                    print(f"   {waste.get('channel')}: {waste.get('total_cost')} units")

                print("\n✅ 異常検出エンドポイントテスト成功")
                return True

            else:
                print(f"❌ 異常検出取得失敗: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ 異常検出取得エラー: {e}")
        return False


async def test_comprehensive_report_endpoint():
    """包括的レポートエンドポイントのテスト"""
    print_section("6. 包括的レポートエンドポイント (/api/report)")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8100/api/report", timeout=15.0)

            print(f"ステータスコード: {response.status_code}")

            if response.status_code == 200:
                data = response.json()

                print(f"📊 レポートタイムスタンプ: {data.get('timestamp')}")
                print(f"   統計情報: {'✅' if 'statistics' in data else '❌'}")
                print(f"   予測情報: {'✅' if 'predictions' in data else '❌'}")
                print(f"   パフォーマンス分析: {'✅' if 'performance' in data else '❌'}")
                print(f"   異常検出: {'✅' if 'anomalies' in data else '❌'}")

                # レスポンスサイズ
                response_size = len(response.content)
                print(f"\n📏 レスポンスサイズ: {response_size / 1024:.2f} KB")

                print("\n✅ 包括的レポートエンドポイントテスト成功")
                return True

            else:
                print(f"❌ 包括的レポート取得失敗: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ 包括的レポート取得エラー: {e}")
        return False


async def test_sse_stream():
    """SSEストリームのテスト"""
    print_section("7. SSEストリーム (/api/stream)")

    print("⏱️ SSEストリームを5秒間受信します...")

    try:
        async with httpx.AsyncClient() as client:
            async with client.stream("GET", "http://127.0.0.1:8100/api/stream", timeout=10.0) as response:
                print(f"ステータスコード: {response.status_code}")

                if response.status_code == 200:
                    print("📡 SSE接続確立")

                    # 5秒間データを受信
                    start_time = time.time()
                    event_count = 0

                    async for chunk in response.aiter_text():
                        if chunk.strip().startswith("data:"):
                            event_count += 1
                            print(f"   イベント受信 #{event_count}: {chunk[:100]}...")

                        # 5秒経過したら終了
                        if time.time() - start_time > 5:
                            break

                    print(f"\n📊 {event_count}個のSSEイベントを受信しました")
                    print("✅ SSEストリームテスト成功")
                    return True

                else:
                    print(f"❌ SSE接続失敗: {response.status_code}")
                    return False

    except Exception as e:
        print(f"❌ SSEストリームエラー: {e}")
        return False


async def main():
    """メインテスト実行"""
    print()
    print("🚀 YouTube API Quota Dashboard - Phase 5 統合テスト")
    print()

    # テスト結果
    results = {
        "health": False,
        "statistics": False,
        "predictions": False,
        "performance": False,
        "anomalies": False,
        "report": False,
        "sse": False,
    }

    # 各テスト実行
    results["health"] = await test_health_endpoint()

    if results["health"]:
        # ヘルスチェックが成功した場合のみ続行
        results["statistics"] = await test_statistics_endpoint()
        results["predictions"] = await test_predictions_endpoint()
        results["performance"] = await test_performance_endpoint()
        results["anomalies"] = await test_anomalies_endpoint()
        results["report"] = await test_comprehensive_report_endpoint()
        results["sse"] = await test_sse_stream()
    else:
        print()
        print("⚠️ ダッシュボードが起動していないため、残りのテストをスキップします")
        print()
        print("起動方法:")
        print("   python3 -m src.tech_auto_adopter.dashboard.app")
        print("または:")
        print("   python3 scripts/start-tech-dashboard.sh")

    # テスト結果サマリー
    print()
    print("=" * 70)
    print("📊 テスト結果サマリー")
    print("=" * 70)
    print()

    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)

    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name:15s}: {status}")

    print()
    print(f"合計: {passed_tests}/{total_tests} テスト成功 ({passed_tests/total_tests*100:.1f}%)")
    print()

    if passed_tests == total_tests:
        print("🎉 すべてのテストが成功しました！")
        return 0
    else:
        print("⚠️ 一部のテストが失敗しました")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
