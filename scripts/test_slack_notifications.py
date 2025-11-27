#!/usr/bin/env python3
"""
Slack通知機能のテストスクリプト

モックデータを使用してSlack通知をテスト
"""

import os
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.openai_cost_tracker import BudgetAlertLevel
from src.openai_slack_notifier import OpenAISlackNotifier


def test_budget_alert() -> bool:
    """予算アラート通知のテスト"""
    print("📤 予算アラート通知テスト...")

    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("⚠️ SLACK_WEBHOOK_URLが設定されていません")
        print("   環境変数を設定するか、テスト用のモックURLを使用してください")
        return False

    notifier = OpenAISlackNotifier(webhook_url=webhook_url)

    # WARNING レベルのテスト
    print("\n1. WARNING レベル (75%)")
    success = notifier.send_budget_alert(
        level=BudgetAlertLevel.WARNING,
        current_cost=75.0,
        budget_limit=100.0,
        percentage=75.0
    )
    print(f"   → {'✅ 成功' if success else '❌ 失敗'}")

    # DANGER レベルのテスト
    print("\n2. DANGER レベル (90%)")
    success = notifier.send_budget_alert(
        level=BudgetAlertLevel.DANGER,
        current_cost=90.0,
        budget_limit=100.0,
        percentage=90.0
    )
    print(f"   → {'✅ 成功' if success else '❌ 失敗'}")

    # CRITICAL レベルのテスト
    print("\n3. CRITICAL レベル (100%)")
    success = notifier.send_budget_alert(
        level=BudgetAlertLevel.CRITICAL,
        current_cost=100.0,
        budget_limit=100.0,
        percentage=100.0
    )
    print(f"   → {'✅ 成功' if success else '❌ 失敗'}")

    return True


def test_daily_summary():
    """日次サマリー通知のテスト"""
    print("\n📊 日次サマリー通知テスト...")

    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("⚠️ SLACK_WEBHOOK_URLが設定されていません")
        return False

    notifier = OpenAISlackNotifier(webhook_url=webhook_url)

    # 前日のサマリーを送信
    success = notifier.send_daily_summary()
    print(f"   → {'✅ 成功' if success else '❌ 失敗'}")

    return success


def test_weekly_summary():
    """週次サマリー通知のテスト"""
    print("\n📈 週次サマリー通知テスト...")

    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("⚠️ SLACK_WEBHOOK_URLが設定されていません")
        return False

    notifier = OpenAISlackNotifier(webhook_url=webhook_url)

    # 先週のサマリーを送信
    success = notifier.send_weekly_summary()
    print(f"   → {'✅ 成功' if success else '❌ 失敗'}")

    return success


def main() -> int | None:
    """メイン処理"""
    print("=" * 60)
    print("Slack通知機能テストスクリプト")
    print("=" * 60)

    # 環境変数チェック
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("\n⚠️ SLACK_WEBHOOK_URLが設定されていません\n")
        print("以下の手順でWebhook URLを取得して設定してください:")
        print("1. https://api.slack.com/apps にアクセス")
        print("2. アプリを作成または既存のアプリを選択")
        print("3. 'Incoming Webhooks' を有効化")
        print("4. 'Add New Webhook to Workspace' をクリック")
        print("5. 通知先チャンネルを選択")
        print("6. 取得したWebhook URLを環境変数に設定:")
        print("   export SLACK_WEBHOOK_URL='https://hooks.slack.com/services/YOUR/WEBHOOK/URL'")
        print("\nまたは .env ファイルに追加:")
        print("   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL")
        return 1

    print(f"\n✅ Webhook URL: {webhook_url[:50]}...")

    # テスト実行
    try:
        test_budget_alert()
        test_daily_summary()
        test_weekly_summary()

        print("\n" + "=" * 60)
        print("✅ すべてのテストが完了しました")
        print("   Slackで通知を確認してください")
        print("=" * 60)
        return 0

    except Exception as e:
        print(f"\n❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
