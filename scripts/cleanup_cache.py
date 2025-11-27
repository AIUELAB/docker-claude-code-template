#!/usr/bin/env python3
"""
永続キャッシュクリーンアップスクリプト

期限切れキャッシュエントリを自動削除
定期実行推奨: cron or systemd timer
"""

import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.tech_auto_adopter.web.persistent_cache import PersistentCacheManager

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def cleanup_expired_cache(database_url: str = None) -> int:
    """
    期限切れキャッシュをクリーンアップ

    Args:
        database_url: データベースURL（デフォルト: .tech_cache/news_articles.db）

    Returns:
        削除されたエントリ数
    """
    if database_url is None:
        db_path = project_root / ".tech_cache" / "news_articles.db"
        database_url = f"sqlite+aiosqlite:///{db_path}"

    logger.info("🧹 キャッシュクリーンアップを開始...")
    logger.info(f"📂 データベース: {database_url}")

    # 非同期エンジンとセッション作成
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    deleted_count = 0
    try:
        async with async_session() as session:
            cache_manager = PersistentCacheManager(session)
            deleted_count = await cache_manager.cleanup_expired()

            # 統計情報取得
            stats = await cache_manager.get_stats()
            logger.info("📊 クリーンアップ後の統計:")
            logger.info(f"   L2 永続キャッシュエントリ数: {stats['l2_cache']['persistent_cache_entries']}")
            logger.info(
                f"   L2 翻訳キャッシュエントリ数: {stats['l2_cache']['translation_cache_entries']}"
            )
            logger.info(f"   L2 合計ヒット数: {stats['l2_cache']['total_hits']}")

    except Exception as e:
        logger.error(f"❌ クリーンアップ中にエラーが発生: {e}", exc_info=True)
        raise
    finally:
        await engine.dispose()

    return deleted_count


async def main():
    """メイン処理"""
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info("🚀 永続キャッシュクリーンアップスクリプト")
    logger.info(f"⏰ 開始時刻: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    try:
        deleted_count = await cleanup_expired_cache()

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        logger.info("=" * 60)
        logger.info("✅ クリーンアップ完了")
        logger.info(f"🗑️  削除エントリ数: {deleted_count}件")
        logger.info(f"⏱️  処理時間: {duration:.2f}秒")
        logger.info(f"⏰ 終了時刻: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        return 0 if deleted_count >= 0 else 1

    except Exception as e:
        logger.error(f"❌ クリーンアップ失敗: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
