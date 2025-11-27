#!/usr/bin/env python3
"""
Notification History Integration Test

通知履歴システムの統合テスト
"""

import asyncio
import json
import sys
from pathlib import Path

import httpx

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.notifications import (
    Notification,
    NotificationLevel,
    NotificationManager,
    NotificationType,
)


async def create_sample_notifications():
    """サンプル通知を作成して履歴に保存"""
    print("=" * 60)
    print("📝 サンプル通知を作成中...")
    print("=" * 60)
    print()

    manager = NotificationManager(project_root=PROJECT_ROOT)

    # 1. 高スコア候補通知
    print("1️⃣ 高スコア候補通知を送信...")
    await manager.notify_high_score_candidate(
        title="Advanced Python Async Patterns",
        url="https://www.youtube.com/watch?v=test123",
        score=85.5,
        category="Programming",
        source="YouTube",
    )
    print("   ✅ 送信完了\n")

    # 2. 自動採用通知
    print("2️⃣ 自動採用通知を送信...")
    await manager.notify_auto_adopted(
        title="New AI Framework for Python",
        url="https://github.com/example/ai-framework",
        score=92.0,
        reason="高スコア（92.0点）、高い人気度、プロジェクトと高い適合性",
    )
    print("   ✅ 送信完了\n")

    # 3. 警告通知
    print("3️⃣ 警告通知を送信...")
    notification = Notification(
        title="⚠️ YouTube APIレート制限警告",
        message="YouTube APIの使用量が1日の上限の80%に達しました。",
        level=NotificationLevel.WARNING,
        notification_type=NotificationType.SYSTEM_STATUS,
        metadata={"usage_percent": 80.0, "limit": 10000, "used": 8000},
    )
    await manager.send_notification(notification)
    print("   ✅ 送信完了\n")

    # 4. エラー通知
    print("4️⃣ エラー通知を送信...")
    await manager.notify_error(
        title="API Connection Failed",
        error_message="Connection timeout after 30s",
        component="YouTube Monitor",
    )
    print("   ✅ 送信完了\n")

    # 5. INFO通知
    print("5️⃣ INFO通知を送信...")
    notification = Notification(
        title="📊 デイリースキャン完了",
        message="本日のYouTubeスキャンが完了しました。\n\n評価数: 25件\n高スコア: 8件",
        level=NotificationLevel.INFO,
        notification_type=NotificationType.SYSTEM_STATUS,
        metadata={"scan_count": 25, "high_score_count": 8},
    )
    await manager.send_notification(notification)
    print("   ✅ 送信完了\n")

    await manager.close()

    print("=" * 60)
    print("✅ サンプル通知の作成が完了しました")
    print("=" * 60)
    print()


async def test_api_endpoints():
    """APIエンドポイントをテスト"""
    print("=" * 60)
    print("🌐 APIエンドポイントをテスト中...")
    print("=" * 60)
    print()

    base_url = "http://localhost:8100"

    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. 通知履歴取得
        print("1️⃣ GET /api/notifications/history")
        try:
            response = await client.get(f"{base_url}/api/notifications/history?limit=5")
            response.raise_for_status()
            data = response.json()
            print(f"   ✅ 成功: {data['total']}件の通知履歴")
            print(f"   📄 最初の通知: {data['items'][0]['title'] if data['items'] else 'なし'}")
            print()
        except Exception as e:
            print(f"   ❌ エラー: {e}")
            print()

        # 2. 通知統計取得
        print("2️⃣ GET /api/notifications/stats")
        try:
            response = await client.get(f"{base_url}/api/notifications/stats")
            response.raise_for_status()
            stats = response.json()
            print(f"   ✅ 成功:")
            print(f"      総通知数: {stats['total_notifications']}")
            print(f"      レベル別: {stats['by_level']}")
            print(f"      タイプ別: {stats['by_type']}")
            print(f"      Slack成功率: {stats['slack_success_rate']:.1f}%")
            print(f"      Email成功率: {stats['email_success_rate']:.1f}%")
            print(f"      過去24時間: {stats['last_24h_count']}件")
            print()
        except Exception as e:
            print(f"   ❌ エラー: {e}")
            print()

        # 3. 最近の通知取得
        print("3️⃣ GET /api/notifications/recent")
        try:
            response = await client.get(f"{base_url}/api/notifications/recent?limit=3")
            response.raise_for_status()
            recent = response.json()
            print(f"   ✅ 成功: {len(recent)}件の最近の通知")
            for i, notif in enumerate(recent, 1):
                print(f"      {i}. {notif['title']} [{notif['level']}]")
            print()
        except Exception as e:
            print(f"   ❌ エラー: {e}")
            print()

        # 4. 通知総数取得
        print("4️⃣ GET /api/notifications/count")
        try:
            response = await client.get(f"{base_url}/api/notifications/count")
            response.raise_for_status()
            count_data = response.json()
            print(f"   ✅ 成功: {count_data['count']}件")
            print()
        except Exception as e:
            print(f"   ❌ エラー: {e}")
            print()

    print("=" * 60)
    print("✅ APIエンドポイントのテストが完了しました")
    print("=" * 60)
    print()


async def verify_history_file():
    """履歴ファイルの内容を確認"""
    print("=" * 60)
    print("📂 履歴ファイルの内容を確認中...")
    print("=" * 60)
    print()

    history_file = PROJECT_ROOT / ".tech_cache" / "notification_history.jsonl"

    if not history_file.exists():
        print("❌ 履歴ファイルが見つかりません")
        return

    print(f"📁 ファイルパス: {history_file}")
    print()

    with open(history_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    print(f"📊 総行数: {len(lines)}")
    print()

    if lines:
        print("📝 最後の5件の通知:")
        for i, line in enumerate(lines[-5:], 1):
            try:
                notif = json.loads(line)
                print(f"\n{i}. {notif['title']}")
                print(f"   レベル: {notif['level']}")
                print(f"   タイプ: {notif['type']}")
                print(f"   Slack送信: {'✅' if notif['sent_to_slack'] else '❌'}")
                print(f"   Email送信: {'✅' if notif['sent_to_email'] else '❌'}")
                print(f"   日時: {notif['timestamp']}")
            except json.JSONDecodeError:
                print(f"{i}. ❌ 解析エラー")

    print()
    print("=" * 60)
    print("✅ 履歴ファイルの確認が完了しました")
    print("=" * 60)
    print()


async def main():
    """メインテスト実行"""
    print()
    print("🚀 Tech Auto-Adopter - 通知履歴統合テスト")
    print()

    # Step 1: サンプル通知を作成
    await create_sample_notifications()

    # Step 2: 履歴ファイルを確認
    await verify_history_file()

    # Step 3: APIエンドポイントをテスト
    print("⚠️  注意: このステップはWebダッシュボードが起動している必要があります")
    print("   起動コマンド: python -m src.tech_auto_adopter.web.app")
    print()
    input("Webダッシュボードが起動したらEnterキーを押してください... ")
    print()

    await test_api_endpoints()

    print()
    print("=" * 60)
    print("🎉 すべてのテストが完了しました！")
    print("=" * 60)
    print()
    print("📊 次のステップ:")
    print("   1. ブラウザで http://localhost:8100 にアクセス")
    print("   2. 通知履歴エンドポイントを確認:")
    print("      - http://localhost:8100/api/notifications/history")
    print("      - http://localhost:8100/api/notifications/stats")
    print("      - http://localhost:8100/api/notifications/recent")
    print("   3. Swagger UI で詳細を確認:")
    print("      - http://localhost:8100/api/docs")
    print()


if __name__ == "__main__":
    asyncio.run(main())
