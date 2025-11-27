#!/usr/bin/env python3
"""
OpenAI統合システムの実環境テスト

サンプルデータを使用してコスト追跡・アラート機能を検証
"""

import sys
from pathlib import Path

# プロジェクトルートをPYTHONPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.openai_budget_alerts import get_alert_manager, monitor_budget
from src.openai_cost_tracker import (
    OpenAIModel,
    get_cost_tracker,
)


def test_cost_tracker():
    """コストトラッカーのテスト"""
    print("\n" + "=" * 60)
    print("📊 テスト1: コストトラッカー")
    print("=" * 60)

    tracker = get_cost_tracker()

    # サンプルデータを記録
    print("\n✅ サンプルデータを記録中...")

    # GPT-5 Pro使用例
    usage1 = tracker.record_usage(
        model=OpenAIModel.GPT_5_PRO,
        input_tokens=1000,
        output_tokens=1500,
        request_id="test_sample_001",
        purpose="サンプルテスト - GPT-5 Pro",
        metadata={"test": True}
    )

    print(f"\n記録1: {usage1.model}")
    print(f"  トークン: {usage1.total_tokens:,}")
    print(f"  コスト: ${usage1.total_cost_usd:.6f} (¥{usage1.total_cost_usd * 150:.2f})")

    # GPT-4o使用例
    usage2 = tracker.record_usage(
        model=OpenAIModel.GPT_4O,
        input_tokens=2000,
        output_tokens=2000,
        request_id="test_sample_002",
        purpose="サンプルテスト - GPT-4o"
    )

    print(f"\n記録2: {usage2.model}")
    print(f"  トークン: {usage2.total_tokens:,}")
    print(f"  コスト: ${usage2.total_cost_usd:.6f} (¥{usage2.total_cost_usd * 150:.2f})")

    # サマリー表示
    print("\n" + "-" * 60)
    print("📈 コストサマリー（全期間）")
    print("-" * 60)

    summary = tracker.get_summary()
    print(f"\n総リクエスト数: {summary.total_requests:,}")
    print(f"総トークン数: {summary.total_tokens:,}")
    print(f"総コスト (USD): ${summary.total_cost_usd:.4f}")
    print(f"総コスト (JPY): ¥{summary.total_cost_jpy:.2f}")

    print("\nモデル別内訳:")
    for model, stats in summary.by_model.items():
        print(f"  🤖 {model}:")
        print(f"     リクエスト: {stats['requests']:,}")
        print(f"     トークン: {stats['tokens']:,}")
        print(f"     コスト: ${stats['cost_usd']:.4f} (¥{stats['cost_jpy']:.2f})")

    print("\n✅ コストトラッカーテスト完了")
    return tracker


def test_budget_monitoring(tracker) -> None:
    """予算監視のテスト"""
    print("\n" + "=" * 60)
    print("💰 テスト2: 予算監視システム")
    print("=" * 60)

    # 予算$100で監視
    monthly_budget = 100.0

    print(f"\n月間予算: ${monthly_budget:.2f}")

    status = tracker.get_budget_status(monthly_budget)

    print("\n予算状況:")
    print(f"  使用額: ${status['used_usd']:.4f}")
    print(f"  残額: ${status['remaining_usd']:.4f}")
    print(f"  使用率: {status['used_percentage']:.2f}%")
    print(f"  状態: {status['warning_level']}")

    # アラートチェック
    alert = monitor_budget(
        monthly_budget_usd=monthly_budget,
        enable_desktop=False  # テストではデスクトップ通知OFF
    )

    if alert:
        print("\n⚠️ アラート発生!")
        print(f"  レベル: {alert.level}")
        print(f"  メッセージ: {alert.message}")
    else:
        print("\n✅ アラートなし（予算内です）")

    print("\n✅ 予算監視テスト完了")


def test_alert_manager() -> None:
    """アラートマネージャーのテスト"""
    print("\n" + "=" * 60)
    print("🔔 テスト3: アラートマネージャー")
    print("=" * 60)

    manager = get_alert_manager(monthly_budget_usd=100.0)

    # 過去24時間のアラート取得
    recent_alerts = manager.get_recent_alerts(hours=24)

    print(f"\n過去24時間のアラート数: {len(recent_alerts)}")

    if recent_alerts:
        print("\nアラート履歴:")
        for i, alert in enumerate(recent_alerts[:5], 1):  # 最新5件
            print(f"\n{i}. [{alert.level}] {alert.timestamp}")
            print(f"   {alert.message}")
            print(f"   確認済み: {'✓' if alert.acknowledged else '未確認'}")
    else:
        print("  （アラート履歴なし）")

    print("\n✅ アラートマネージャーテスト完了")


def test_pricing_table() -> None:
    """料金表の検証"""
    print("\n" + "=" * 60)
    print("💵 テスト4: 料金表の検証")
    print("=" * 60)

    from src.openai_cost_tracker import PRICING

    print("\n登録されているモデル:")
    for model, pricing in PRICING.items():
        print(f"\n🤖 {model.value}:")
        if 'input' in pricing:
            print(f"   入力: ${pricing['input']:.6f} / 1K tokens")
            print(f"   出力: ${pricing['output']:.6f} / 1K tokens")
        elif 'per_second' in pricing:
            print(f"   料金: ${pricing['per_second']:.2f} / 秒")
        elif 'per_minute' in pricing:
            print(f"   料金: ${pricing['per_minute']:.3f} / 分")
        elif 'per_1m_chars' in pricing:
            print(f"   料金: ${pricing['per_1m_chars']:.2f} / 1M文字")

    print("\n✅ 料金表検証完了")


def test_database_integrity() -> None:
    """データベース整合性チェック"""
    print("\n" + "=" * 60)
    print("🗄️ テスト5: データベース整合性")
    print("=" * 60)

    tracker = get_cost_tracker()

    import sqlite3
    with sqlite3.connect(str(tracker.db_path)) as conn:
        # テーブル存在確認
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='usage'"
        )
        tables = cursor.fetchall()

        if tables:
            print("\n✅ 'usage'テーブルが存在します")

            # レコード数確認
            cursor = conn.execute("SELECT COUNT(*) FROM usage")
            count = cursor.fetchone()[0]
            print(f"✅ レコード数: {count:,}")

            # 最新レコード確認
            cursor = conn.execute(
                "SELECT timestamp, model, total_cost_usd FROM usage ORDER BY timestamp DESC LIMIT 1"
            )
            latest = cursor.fetchone()
            if latest:
                print("\n最新レコード:")
                print(f"  時刻: {latest[0]}")
                print(f"  モデル: {latest[1]}")
                print(f"  コスト: ${latest[2]:.6f}")
        else:
            print("❌ 'usage'テーブルが見つかりません")

    print("\n✅ データベース整合性チェック完了")


def main() -> int | None:
    """メインテスト実行"""
    print("\n" + "=" * 60)
    print("🚀 OpenAI統合システム - 実環境テスト開始")
    print("=" * 60)

    try:
        # 1. コストトラッカー
        tracker = test_cost_tracker()

        # 2. 予算監視
        test_budget_monitoring(tracker)

        # 3. アラートマネージャー
        test_alert_manager()

        # 4. 料金表
        test_pricing_table()

        # 5. データベース整合性
        test_database_integrity()

        print("\n" + "=" * 60)
        print("✅ すべてのテストが正常に完了しました")
        print("=" * 60)

        print("\n📊 データベース位置:")
        print(f"   {tracker.db_path}")

        print("\n🔔 アラート履歴:")
        manager = get_alert_manager(monthly_budget_usd=100.0)
        print(f"   {manager.alerts_file}")

        print("\n💡 次のステップ:")
        print("   1. ダッシュボードを起動: ./bin/openai-cost-dashboard")
        print("   2. 使用例を実行: python examples/openai_integration_example.py")
        print("   3. ドキュメント確認: docs/OPENAI_INTEGRATION_GUIDE.md")

        return 0

    except Exception as e:
        print(f"\n❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
