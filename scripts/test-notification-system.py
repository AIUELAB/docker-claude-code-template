#!/usr/bin/env python3
"""
Notification System Test Script

通知システムのテストスクリプト
"""

import asyncio
import os
import sys
from pathlib import Path

# プロジェクトルートをpathに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.notifications import NotificationManager


async def test_notifications():
    """通知システムのテスト"""
    print("=" * 60)
    print("通知システムテスト")
    print("=" * 60)
    print()

    # 通知マネージャーを初期化
    manager = NotificationManager()

    # 設定確認
    print("📋 設定確認:")
    print(f"  Slack有効: {manager.config.slack.enabled}")
    if manager.config.slack.enabled:
        print(f"  Slack Webhook: {manager.config.slack.webhook_url[:20]}...")
        print(f"  Slackチャンネル: {manager.config.slack.channel or 'デフォルト'}")

    print(f"  Email有効: {manager.config.email.enabled}")
    if manager.config.email.enabled:
        print(f"  SMTPホスト: {manager.config.email.smtp_host}")
        print(f"  送信先: {', '.join(manager.config.email.to_emails)}")

    print(f"  最小通知レベル: {manager.config.min_level}")
    print(f"  高スコア閾値: {manager.config.high_score_threshold}")
    print()

    if not manager.config.slack.enabled and not manager.config.email.enabled:
        print("⚠️  SlackもEmailも有効化されていません。")
        print("   環境変数を設定してください（.env参照）")
        print()
        return

    # テスト通知を送信
    print("=" * 60)
    print("テスト通知を送信...")
    print("=" * 60)
    print()

    # 1. 高スコア候補通知
    print("1️⃣  高スコア候補通知をテスト...")
    result1 = await manager.notify_high_score_candidate(
        title="Test YouTube Video - Advanced Python Techniques",
        url="https://www.youtube.com/watch?v=TEST123",
        score=85.5,
        category="Programming",
        source="YouTube",
    )
    print(f"   Slack: {'✅ 成功' if result1['slack'] else '❌ 失敗'}")
    print(f"   Email: {'✅ 成功' if result1['email'] else '❌ 失敗'}")
    print()

    # 2. 自動採用通知
    print("2️⃣  自動採用通知をテスト...")
    result2 = await manager.notify_auto_adopted(
        title="Test Technology Adoption",
        url="https://example.com/tech",
        score=92.0,
        reason="高スコア（自動採用基準を満たす）",
    )
    print(f"   Slack: {'✅ 成功' if result2['slack'] else '❌ 失敗'}")
    print(f"   Email: {'✅ 成功' if result2['email'] else '❌ 失敗'}")
    print()

    # 3. エラー通知
    print("3️⃣  エラー通知をテスト...")
    result3 = await manager.notify_error(
        title="Test Error Alert",
        error_message="これはテストエラーです（実際のエラーではありません）",
        component="Test Component",
    )
    print(f"   Slack: {'✅ 成功' if result3['slack'] else '❌ 失敗'}")
    print(f"   Email: {'✅ 成功' if result3['email'] else '❌ 失敗'}")
    print()

    # 4. デイリーサマリー
    print("4️⃣  デイリーサマリーをテスト...")
    result4 = await manager.notify_daily_summary(
        total_evaluations=15,
        high_score_count=5,
        auto_adopted_count=2,
        average_score=68.5,
    )
    print(f"   Slack: {'✅ 成功' if result4['slack'] else '❌ 失敗'}")
    print(f"   Email: {'✅ 成功' if result4['email'] else '❌ 失敗'}")
    print()

    # クリーンアップ
    await manager.close()

    print("=" * 60)
    print("✅ テスト完了")
    print("=" * 60)
    print()
    print("📬 SlackまたはEmailを確認してください")


if __name__ == "__main__":
    # .envファイルをロード
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        from dotenv import load_dotenv

        load_dotenv(env_file)
        print("✅ .envファイルを読み込みました")
    else:
        print("⚠️  .envファイルが見つかりません")
        print(f"   {env_file} を作成してください")

    print()

    # 非同期実行
    asyncio.run(test_notifications())
