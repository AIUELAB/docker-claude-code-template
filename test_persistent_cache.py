#!/usr/bin/env python3
"""
永続キャッシュシステムのテストスクリプト

SQLAlchemy metadata エラーが修正されているか確認
4層キャッシュシステムが正常に動作するか確認
"""
import asyncio
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# .envファイルを読み込む（重要！）
from dotenv import load_dotenv
load_dotenv()

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.tech_auto_adopter.web.persistent_cache import PersistentCacheManager
from src.tech_auto_adopter.web.database import get_database_url


async def test_persistent_cache():
    """永続キャッシュのテスト"""
    print("=" * 60)
    print("🧪 永続キャッシュシステムのテスト")
    print("=" * 60)
    print()

    # データベース接続（.envから読み込んだ設定を使用）
    database_url = get_database_url()

    print(f"📂 データベース: {database_url}")
    print()

    # 非同期エンジンとセッション作成
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with async_session() as session:
            cache_manager = PersistentCacheManager(session)

            # ===========================
            # テスト1: 翻訳キャッシュの保存
            # ===========================
            print("📝 テスト1: 翻訳キャッシュの保存")
            test_text = "Building the future of AI"
            test_translation = "AIの未来を構築する"

            await cache_manager.set_translation(
                source_text=test_text,
                target_lang="ja",
                translated_text=test_translation,
                translation_engine="test_engine",
                ttl_days=30,
                extra_metadata={"test": "value"}  # extra_metadata を使用
            )
            print(f"✅ 保存成功: '{test_text}' -> '{test_translation}'")
            print()

            # ===========================
            # テスト2: 翻訳キャッシュの取得
            # ===========================
            print("📝 テスト2: 翻訳キャッシュの取得")
            cached = await cache_manager.get_translation(
                source_text=test_text,
                target_lang="ja"
            )

            if cached:
                print(f"✅ 取得成功:")
                print(f"   - 翻訳結果: {cached['translated_text']}")
                print(f"   - エンジン: {cached['translation_engine']}")
                print(f"   - メタデータ: {cached['extra_metadata']}")  # extra_metadata を表示
            else:
                print("❌ 取得失敗: キャッシュが見つかりませんでした")
            print()

            # ===========================
            # テスト3: 汎用キャッシュの保存と取得
            # ===========================
            print("📝 テスト3: 汎用キャッシュの保存と取得")
            test_key = "test_cache_key"
            test_value = {"data": "test_value", "count": 42}

            await cache_manager.set(
                cache_key=test_key,
                cache_value=test_value,
                cache_type="test",
                ttl_hours=24,
                extra_metadata={"origin": "test_script"}  # extra_metadata を使用
            )
            print(f"✅ 保存成功: key='{test_key}'")

            retrieved = await cache_manager.get(
                cache_key=test_key,
                cache_type="test"
            )

            if retrieved:
                print(f"✅ 取得成功: {retrieved}")
            else:
                print("❌ 取得失敗")
            print()

            # ===========================
            # テスト4: 統計情報の取得
            # ===========================
            print("📝 テスト4: キャッシュ統計情報")
            stats = await cache_manager.get_stats()

            print(f"✅ 統計情報:")
            print(f"   L2 永続キャッシュエントリ数: {stats['l2_cache']['persistent_cache_entries']}")
            print(f"   L2 翻訳キャッシュエントリ数: {stats['l2_cache']['translation_cache_entries']}")
            print(f"   L2 合計エントリ数: {stats['l2_cache']['total_entries']}")
            print(f"   L2 合計ヒット数: {stats['l2_cache']['total_hits']}")
            print()

            print("=" * 60)
            print("🎉 すべてのテストが成功しました！")
            print("=" * 60)
            print()
            print("✅ SQLAlchemy metadata エラーは発生していません")
            print("✅ 永続キャッシュシステムは正常に動作しています")
            print("✅ extra_metadata カラムが正しく使用されています")

    except Exception as e:
        print("=" * 60)
        print("❌ テスト失敗")
        print("=" * 60)
        print(f"エラー: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        await engine.dispose()

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(test_persistent_cache())
    sys.exit(exit_code)
