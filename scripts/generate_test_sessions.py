#!/usr/bin/env python3
"""
テストセッションデータ生成スクリプト

ダッシュボードのテスト用にサンプルセッションを生成
"""

from src.kairos import KairosEngine


def main() -> None:
    print("🔧 Generating test sessions...")

    # エンジン初期化（統合無効）
    engine = KairosEngine(
        ".", enable_phase3=True, enable_phase4=True, enable_integrations=False
    )

    # シナリオ1: 通常のタスク
    print("\n📝 Scenario 1: Normal tasks")
    engine.analyze_task("Fix bug in authentication", {"file_count": 3})
    engine.record_success("Fix bug in authentication", "Completed successfully")

    engine.analyze_task("Add logging feature", {"file_count": 5})
    engine.record_success("Add logging feature", "Completed successfully")

    # シナリオ2: 重複タスク
    print("\n📝 Scenario 2: Duplicate tasks")
    engine.analyze_task("Deploy to production", {"file_count": 10})
    engine.record_failure(
        "Deploy to production",
        "deployment_error",
        "Connection timeout",
        {"file_count": 10},
    )

    # 重複タスク
    engine.analyze_task("Deploy to production", {"file_count": 10})

    # シナリオ3: リスクの高いタスク
    print("\n📝 Scenario 3: High-risk tasks")
    task = "Critical database migration"
    for i in range(3):
        engine.record_failure(
            task, "migration_error", f"Migration failed (attempt {i+1})", {"file_count": 20}
        )

    # リスク評価
    engine.analyze_task(task, {"file_count": 20})

    # クリーンアップとセッション保存
    session_id = engine.session_id
    engine.cleanup()

    print(f"\n✅ Test session created: {session_id}")
    print(f"📂 Session file: .kairos/session_{session_id}.json")
    print()
    print("Now you can test the dashboard:")
    print("  ./bin/kairos-dashboard")
    print("  ./bin/kairos-report --list")


if __name__ == "__main__":
    main()
