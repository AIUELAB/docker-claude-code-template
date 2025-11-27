#!/usr/bin/env python3
"""
YouTube API Quota Manager Test Script

QuotaManagerの動作確認とYouTubeMonitor統合テスト（通知システム統合版）
"""

import asyncio
import logging
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.discovery.youtube_monitor import YouTubeMonitor
from src.tech_auto_adopter.quota_manager import QuotaManager, QuotaOperation, QuotaLevel
from src.tech_auto_adopter.notifications.manager import NotificationManager


async def test_quota_manager():
    """QuotaManagerの基本機能テスト"""
    print("=" * 60)
    print("📊 QuotaManager基本機能テスト")
    print("=" * 60)
    print()

    cache_dir = PROJECT_ROOT / ".tech_cache"
    manager = QuotaManager(cache_dir)

    # 初期状態
    print("1️⃣ 初期状態:")
    print(f"   残りQuota: {manager.get_remaining_quota()} units")
    print(f"   使用率: {manager.get_usage_percentage():.1f}%")
    print(f"   レベル: {manager.get_quota_level().value}")
    print()

    # 操作記録テスト
    print("2️⃣ 操作記録テスト:")
    print("   - SEARCH操作 (100 units) を記録...")
    manager.record_operation(QuotaOperation.SEARCH, count=1, metadata={"test": "search"})
    print(f"   残りQuota: {manager.get_remaining_quota()} units")
    print()

    print("   - CHANNEL_DETAILS操作 (1 unit) を5回記録...")
    manager.record_operation(QuotaOperation.CHANNEL_DETAILS, count=5, metadata={"test": "details"})
    print(f"   残りQuota: {manager.get_remaining_quota()} units")
    print()

    # 統計情報
    print("3️⃣ 統計情報:")
    stats = manager.get_statistics()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    print()

    # 操作別サマリー
    print("4️⃣ 操作別サマリー:")
    summary = manager.get_operation_summary()
    for operation, data in summary.items():
        print(f"   {operation}: {data['count']}回, 合計{data['total_cost']} units")
    print()

    # 実行可能チェック
    print("5️⃣ 実行可能チェック:")
    for operation in QuotaOperation:
        can_perform = manager.can_perform_operation(operation)
        print(f"   {operation.name} ({operation.value} units): {'✅ 可能' if can_perform else '❌ 不可'}")
    print()

    print("=" * 60)
    print("✅ QuotaManagerテスト完了")
    print("=" * 60)
    print()


async def test_youtube_monitor_integration():
    """YouTubeMonitor統合テスト"""
    print("=" * 60)
    print("🎬 YouTubeMonitor統合テスト")
    print("=" * 60)
    print()

    # .envからAPIキーをロード
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")

    monitor = YouTubeMonitor(PROJECT_ROOT)

    if not monitor.youtube:
        print("❌ YouTube API未初期化（APIキーを.envに設定してください）")
        return

    print("✅ YouTubeMonitor初期化成功")
    print()

    # Quota初期状態
    print("📊 Quota初期状態:")
    stats = monitor.quota_manager.get_statistics()
    print(f"   使用量: {stats['quota_used']}/{stats['quota_limit']} units ({stats['usage_percentage']}%)")
    print(f"   レベル: {stats['quota_level'].upper()}")
    print()

    # チャンネルチェック（過去24時間）
    print("🔍 チャンネルチェック実行中...")
    discoveries = await monitor.check_all_channels(hours_back=24)
    print(f"✅ 発見: {len(discoveries)}件の新着動画")
    print()

    # Quota最終状態
    print("📊 Quota最終状態:")
    stats = monitor.quota_manager.get_statistics()
    print(f"   使用量: {stats['quota_used']}/{stats['quota_limit']} units ({stats['usage_percentage']}%)")
    print(f"   レベル: {stats['quota_level'].upper()}")
    print(f"   今日の操作: {stats['operations_today']}回")
    print()

    # 操作サマリー
    print("📈 操作サマリー:")
    summary = monitor.quota_manager.get_operation_summary()
    for operation, data in summary.items():
        print(f"   {operation}: {data['count']}回, {data['total_cost']} units")
    print()

    print("=" * 60)
    print("✅ YouTubeMonitor統合テスト完了")
    print("=" * 60)


async def test_notification_system():
    """通知システムテスト（Phase 2）"""
    print("=" * 60)
    print("📧 通知システム統合テスト（Phase 2）")
    print("=" * 60)
    print()

    cache_dir = PROJECT_ROOT / ".tech_cache"
    notification_manager = NotificationManager(project_root=PROJECT_ROOT)
    manager = QuotaManager(cache_dir, notification_manager=notification_manager)

    # 初期状態
    print("1️⃣ 初期状態:")
    print(f"   レベル: {manager.get_quota_level().value}")
    print(f"   通知マネージャー: {'有効' if manager.notification_manager else '無効'}")
    print()

    # CAUTION レベルまで記録（70%）
    print("2️⃣ CAUTION レベル（70%）への遷移テスト:")
    caution_quota = int(QuotaManager.DAILY_QUOTA_LIMIT * 0.71)  # 71%
    searches_needed = (caution_quota - manager.quota_used) // 100
    print(f"   SEARCH操作を{searches_needed}回記録...")
    for _ in range(searches_needed):
        manager.record_operation(QuotaOperation.SEARCH)
    print(f"   現在のレベル: {manager.get_quota_level().value} ({manager.get_usage_percentage():.1f}%)")
    print()

    # WARNING レベルまで記録（85%）
    print("3️⃣ WARNING レベル（85%）への遷移テスト:")
    warning_quota = int(QuotaManager.DAILY_QUOTA_LIMIT * 0.86)  # 86%
    searches_needed = (warning_quota - manager.quota_used) // 100
    print(f"   SEARCH操作を{searches_needed}回記録...")
    for _ in range(searches_needed):
        manager.record_operation(QuotaOperation.SEARCH)
    print(f"   現在のレベル: {manager.get_quota_level().value} ({manager.get_usage_percentage():.1f}%)")
    print()

    # CRITICAL レベルまで記録（95%）
    print("4️⃣ CRITICAL レベル（95%）への遷移テスト:")
    critical_quota = int(QuotaManager.DAILY_QUOTA_LIMIT * 0.96)  # 96%
    searches_needed = (critical_quota - manager.quota_used) // 100
    print(f"   SEARCH操作を{searches_needed}回記録...")
    for _ in range(searches_needed):
        manager.record_operation(QuotaOperation.SEARCH)
    print(f"   現在のレベル: {manager.get_quota_level().value} ({manager.get_usage_percentage():.1f}%)")
    print()

    # 通知履歴を確認
    print("5️⃣ 通知履歴:")
    history_file = cache_dir / "notification_history.jsonl"
    if history_file.exists():
        with open(history_file, "r", encoding="utf-8") as f:
            notifications = [line.strip() for line in f if line.strip()]
        print(f"   送信された通知数: {len(notifications)}件")
        # 最新5件を表示
        import json
        for line in notifications[-5:]:
            notif = json.loads(line)
            print(f"   - {notif['timestamp']}: {notif['title']} (レベル: {notif['level']})")
    else:
        print("   通知履歴ファイルが見つかりません")
    print()

    print("=" * 60)
    print("✅ 通知システムテスト完了")
    print("=" * 60)


async def test_priority_control():
    """優先度制御テスト（Phase 3）"""
    print("=" * 60)
    print("🎯 優先度制御システムテスト（Phase 3）")
    print("=" * 60)
    print()

    cache_dir = PROJECT_ROOT / ".tech_cache"
    notification_manager = NotificationManager(project_root=PROJECT_ROOT)
    manager = QuotaManager(cache_dir, notification_manager=notification_manager)

    # YouTubeMonitor初期化
    monitor = YouTubeMonitor(PROJECT_ROOT)

    print("1️⃣ チャンネル優先度設定:")
    for channel in monitor.channels:
        priority = channel.get("priority", 3)
        print(f"   {channel['name']}: 優先度 {priority}")
    print()

    # 各Quotaレベルでのスキップ判定テスト
    print("2️⃣ スキップ判定テスト:")
    test_channels = [
        {"name": "Priority 5", "priority": 5},
        {"name": "Priority 4", "priority": 4},
        {"name": "Priority 3", "priority": 3},
        {"name": "Priority 2", "priority": 2},
    ]

    for quota_level in [QuotaLevel.SAFE, QuotaLevel.CAUTION, QuotaLevel.WARNING, QuotaLevel.CRITICAL]:
        # Quotaレベルを強制的に設定
        manager.quota_used = {
            QuotaLevel.SAFE: 0,
            QuotaLevel.CAUTION: 7100,
            QuotaLevel.WARNING: 8600,
            QuotaLevel.CRITICAL: 9600,
        }[quota_level]
        manager._save_quota_data()

        print(f"\n   {quota_level.value.upper()} レベル ({manager.get_usage_percentage():.1f}%):")
        for ch in test_channels:
            skip = monitor._should_skip_channel(ch)
            status = "⏭️  SKIP" if skip else "✅ RUN"
            print(f"      {ch['name']}: {status}")

    print()

    # アダプティブmaxResultsテスト
    print("3️⃣ アダプティブmaxResults決定テスト:")
    for quota_level in [QuotaLevel.SAFE, QuotaLevel.CAUTION, QuotaLevel.WARNING, QuotaLevel.CRITICAL]:
        manager.quota_used = {
            QuotaLevel.SAFE: 0,
            QuotaLevel.CAUTION: 7100,
            QuotaLevel.WARNING: 8600,
            QuotaLevel.CRITICAL: 9600,
        }[quota_level]
        manager._save_quota_data()

        print(f"\n   {quota_level.value.upper()} レベル ({manager.get_usage_percentage():.1f}%):")
        for ch in test_channels:
            max_results = monitor._get_adaptive_max_results(ch)
            print(f"      {ch['name']}: maxResults={max_results}")

    print()
    print("=" * 60)
    print("✅ 優先度制御テスト完了")
    print("=" * 60)


async def main():
    """メインテスト実行"""
    # ロギング設定
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    print()
    print("🚀 YouTube API Quota Manager - 統合テスト（Phase 3対応）")
    print()

    # テスト1: QuotaManager基本機能
    await test_quota_manager()

    # テスト2: YouTubeMonitor統合
    await test_youtube_monitor_integration()

    # テスト3: 通知システム統合（Phase 2）
    await test_notification_system()

    # テスト4: 優先度制御システム（Phase 3）
    await test_priority_control()

    print()
    print("🎉 すべてのテストが完了しました！")
    print()
    print("📁 データ保存先:")
    print(f"   Quotaデータ: {PROJECT_ROOT / '.tech_cache' / 'youtube_quota.json'}")
    print(f"   通知履歴: {PROJECT_ROOT / '.tech_cache' / 'notification_history.jsonl'}")
    print()


if __name__ == "__main__":
    asyncio.run(main())
