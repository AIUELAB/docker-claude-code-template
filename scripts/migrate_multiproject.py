#!/usr/bin/env python3
"""
マルチプロジェクト対応データベースマイグレーション

既存のusageテーブルにproject_id列を追加
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def migrate_database(db_path: Path, project_name: str = "default") -> bool | None:
    """
    データベースをマルチプロジェクト対応に移行

    Args:
        db_path: データベースファイルパス
        project_name: 既存データに割り当てるプロジェクト名
    """
    if not db_path.exists():
        print(f"❌ データベースが存在しません: {db_path}")
        return False

    # バックアップ作成
    backup_path = db_path.parent / f"usage_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    print(f"📦 バックアップ作成: {backup_path}")

    import shutil
    shutil.copy2(db_path, backup_path)

    try:
        with sqlite3.connect(str(db_path)) as conn:
            cursor = conn.cursor()

            # 1. project_id列の存在確認
            cursor.execute("PRAGMA table_info(usage)")
            columns = [col[1] for col in cursor.fetchall()]

            if "project_id" in columns:
                print("✅ すでにマルチプロジェクト対応済みです")
                return True

            print("🔄 マイグレーション開始...")

            # 2. project_id列を追加
            print("   1. project_id列を追加中...")
            cursor.execute(f"""
                ALTER TABLE usage
                ADD COLUMN project_id TEXT DEFAULT '{project_name}'
            """)

            # 3. インデックス作成
            print("   2. インデックス作成中...")
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_project_id
                ON usage(project_id)
            """)

            # 4. 複合インデックス作成
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_project_timestamp
                ON usage(project_id, timestamp)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_project_model
                ON usage(project_id, model)
            """)

            # 5. 既存データにproject_idを設定
            print(f"   3. 既存データにproject_id='{project_name}'を設定中...")
            cursor.execute(f"""
                UPDATE usage
                SET project_id = '{project_name}'
                WHERE project_id IS NULL OR project_id = ''
            """)

            affected_rows = cursor.rowcount
            print(f"      {affected_rows}件のレコードを更新しました")

            conn.commit()

            print("✅ マイグレーション完了!")
            print(f"   バックアップ: {backup_path}")
            return True

    except Exception as e:
        print(f"❌ マイグレーション失敗: {e}")
        print(f"   バックアップから復元してください: {backup_path}")
        import traceback
        traceback.print_exc()
        return False


def verify_migration(db_path: Path) -> None:
    """
    マイグレーション結果を検証

    Args:
        db_path: データベースファイルパス
    """
    print("\n📊 マイグレーション結果の検証...")

    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.cursor()

        # テーブル構造確認
        print("\n   テーブル構造:")
        cursor.execute("PRAGMA table_info(usage)")
        for col in cursor.fetchall():
            print(f"      - {col[1]} ({col[2]})")

        # インデックス確認
        print("\n   インデックス:")
        cursor.execute("PRAGMA index_list(usage)")
        for idx in cursor.fetchall():
            print(f"      - {idx[1]}")

        # データ確認
        cursor.execute("SELECT COUNT(*) FROM usage")
        total_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT project_id) FROM usage")
        project_count = cursor.fetchone()[0]

        cursor.execute("""
            SELECT project_id, COUNT(*) as count
            FROM usage
            GROUP BY project_id
        """)
        projects = cursor.fetchall()

        print("\n   データ統計:")
        print(f"      総レコード数: {total_count}")
        print(f"      プロジェクト数: {project_count}")
        print("\n   プロジェクト別内訳:")
        for project_id, count in projects:
            print(f"      - {project_id}: {count}件")


def main() -> int:
    """メイン処理"""
    print("=" * 60)
    print("マルチプロジェクト対応データベースマイグレーション")
    print("=" * 60)

    # デフォルトのデータベースパス
    db_path = project_root / ".openai_cost" / "usage.db"

    if len(sys.argv) > 1:
        db_path = Path(sys.argv[1])

    project_name = "default"
    if len(sys.argv) > 2:
        project_name = sys.argv[2]

    print(f"\nデータベース: {db_path}")
    print(f"デフォルトプロジェクト名: {project_name}")
    print()

    # 確認
    response = input("マイグレーションを実行しますか? (y/N): ")
    if response.lower() != 'y':
        print("❌ キャンセルしました")
        return 1

    # マイグレーション実行
    success = migrate_database(db_path, project_name)

    if success:
        verify_migration(db_path)
        print("\n" + "=" * 60)
        print("✅ マイグレーションが正常に完了しました!")
        print("=" * 60)
        return 0
    else:
        return 1


if __name__ == "__main__":
    sys.exit(main())
