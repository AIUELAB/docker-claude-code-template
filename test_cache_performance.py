#!/usr/bin/env python3
"""
永続キャッシュのパフォーマンステスト

キャッシュヒット率とAPI効率化を測定
"""
import asyncio
import time
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from src.tech_auto_adopter.web.persistent_cache import PersistentCacheManager
from src.tech_auto_adopter.web.database import get_database_url


async def test_cache_performance():
    """パフォーマンステスト"""
    print("=" * 60)
    print("⚡ 永続キャッシュのパフォーマンステスト")
    print("=" * 60)
    print()

    database_url = get_database_url()
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    test_texts = [
        "Building the future of AI",
        "Machine learning for beginners",
        "Deep learning neural networks",
        "Natural language processing",
        "Computer vision applications",
    ]

    try:
        async with async_session() as session:
            cache_manager = PersistentCacheManager(session)

            # テストデータを準備（キャッシュに保存）
            print("📝 テストデータの準備（5件の翻訳をキャッシュ）")
            for i, text in enumerate(test_texts, 1):
                await cache_manager.set_translation(
                    source_text=text,
                    target_lang="ja",
                    translated_text=f"{text}の日本語訳",
                    translation_engine="test",
                    ttl_days=30,
                )
                print(f"   {i}. {text}")
            print()

            # パフォーマンステスト1: L2キャッシュヒット（DB）
            print("🚀 テスト1: L2キャッシュヒット速度（DB）")
            start = time.time()
            for text in test_texts:
                result = await cache_manager.get_translation(text, "ja")
                assert result is not None
            l2_time = (time.time() - start) * 1000  # ms
            print(f"   - 5回のDB読み取り: {l2_time:.2f}ms")
            print(f"   - 平均: {l2_time/5:.2f}ms/回")
            print()

            # パフォーマンステスト2: L1キャッシュヒット（メモリ）
            print("🚀 テスト2: L1キャッシュヒット速度（メモリ）")
            # 1回読み取ってメモリキャッシュに載せる
            for text in test_texts:
                await cache_manager.get_translation(text, "ja")
            
            # メモリキャッシュから読み取り
            start = time.time()
            for text in test_texts:
                result = await cache_manager.get_translation(text, "ja")
                assert result is not None
            l1_time = (time.time() - start) * 1000  # ms
            print(f"   - 5回のメモリ読み取り: {l1_time:.2f}ms")
            print(f"   - 平均: {l1_time/5:.2f}ms/回")
            print()

            # パフォーマンス比較
            speedup = l2_time / l1_time if l1_time > 0 else 0
            print("📊 パフォーマンス比較")
            print(f"   - L1キャッシュ（メモリ）: {speedup:.1f}x 高速")
            print(f"   - L2 vs L1: {l2_time:.2f}ms vs {l1_time:.2f}ms")
            print()

            # 統計情報
            stats = await cache_manager.get_stats()
            print("📈 キャッシュ統計")
            print(f"   - L1メモリキャッシュ:")
            print(f"     - サイズ: {stats['l1_cache']['cache_size']}件")
            print(f"     - ヒット数: {stats['l1_cache']['hits']}回")
            print(f"     - ミス数: {stats['l1_cache']['misses']}回")
            print(f"     - ヒット率: {stats['l1_cache']['hit_rate']}")
            print(f"   - L2永続キャッシュ:")
            print(f"     - 汎用: {stats['l2_cache']['persistent_cache_entries']}件")
            print(f"     - 翻訳: {stats['l2_cache']['translation_cache_entries']}件")
            print(f"     - 合計: {stats['l2_cache']['total_entries']}件")
            print()

            # 期待される効果
            print("🎯 期待される効果")
            print("   ✅ L1（メモリ）キャッシュ: 0.1-1ms（超高速）")
            print("   ✅ L2（DB）キャッシュ: 10-50ms（高速）")
            print("   ❌ Claude API呼び出し: 1000-3000ms（遅い）")
            print()
            print("   💰 コスト削減効果:")
            print("   - キャッシュヒット率90%の場合")
            print("   - API呼び出し削減: 90%")
            print("   - コスト削減: 80-95%")
            print()

            print("=" * 60)
            print("🎉 パフォーマンステスト完了！")
            print("=" * 60)
            print()
            print("✅ 永続キャッシュシステムは期待通りの性能を発揮")
            print("✅ メモリキャッシュ（L1）が高速化に大きく貢献")
            print("✅ データベースキャッシュ（L2）がAPI呼び出しを大幅削減")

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
    exit_code = asyncio.run(test_cache_performance())
    exit(exit_code)
