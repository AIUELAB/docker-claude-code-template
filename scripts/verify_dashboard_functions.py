#!/usr/bin/env python3
"""
OpenAIダッシュボード機能検証スクリプト

ダッシュボードの各機能が正常に動作するかテスト
"""

import sys
from pathlib import Path

# プロジェクトルートをPYTHONPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.openai_cost_dashboard import (
    create_cost_trend_chart,
    create_hourly_cost_chart,
    create_model_breakdown_chart,
    create_request_count_chart,
)
from src.openai_cost_tracker import get_cost_tracker


def test_dashboard_functions() -> int:
    """ダッシュボード機能のテスト"""
    print("\n" + "=" * 60)
    print("🧪 ダッシュボード機能検証開始")
    print("=" * 60)

    tracker = get_cost_tracker()

    tests_passed = 0
    tests_total = 5

    # 1. コスト推移グラフ
    try:
        print("\n✅ テスト1: コスト推移グラフ作成")
        fig = create_cost_trend_chart(tracker, hours=24)
        assert fig is not None
        print(f"   グラフタイプ: {type(fig).__name__}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ エラー: {e}")

    # 2. モデル別内訳グラフ
    try:
        print("\n✅ テスト2: モデル別内訳グラフ作成")
        fig = create_model_breakdown_chart(tracker)
        assert fig is not None
        print(f"   グラフタイプ: {type(fig).__name__}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ エラー: {e}")

    # 3. 時間別コストグラフ
    try:
        print("\n✅ テスト3: 時間別コストグラフ作成")
        fig = create_hourly_cost_chart(tracker, hours=24)
        assert fig is not None
        print(f"   グラフタイプ: {type(fig).__name__}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ エラー: {e}")

    # 4. リクエスト数グラフ
    try:
        print("\n✅ テスト4: リクエスト数グラフ作成")
        fig = create_request_count_chart(tracker, hours=24)
        assert fig is not None
        print(f"   グラフタイプ: {type(fig).__name__}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ エラー: {e}")

    # 5. 予算状態チェック
    try:
        print("\n✅ テスト5: 予算状態取得")
        status = tracker.get_budget_status(monthly_budget_usd=100.0)
        assert status is not None
        assert 'budget_usd' in status
        assert 'used_usd' in status
        assert 'remaining_usd' in status
        assert 'used_percentage' in status
        print(f"   予算: ${status['budget_usd']:.2f}")
        print(f"   使用: ${status['used_usd']:.2f}")
        print(f"   残額: ${status['remaining_usd']:.2f}")
        print(f"   使用率: {status['used_percentage']:.1f}%")
        tests_passed += 1
    except Exception as e:
        print(f"❌ エラー: {e}")

    # 結果サマリー
    print("\n" + "=" * 60)
    print(f"📊 テスト結果: {tests_passed}/{tests_total} 成功")
    print("=" * 60)

    if tests_passed == tests_total:
        print("\n✅ すべてのダッシュボード機能が正常に動作しています")
        print("\n💡 次のステップ:")
        print("   1. ./bin/openai-cost-dashboard でダッシュボードを起動")
        print("   2. http://localhost:8501 をブラウザで開く")
        return 0
    else:
        print(f"\n❌ {tests_total - tests_passed} 個の機能でエラーが発生")
        return 1


if __name__ == "__main__":
    sys.exit(test_dashboard_functions())
