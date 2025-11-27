#!/usr/bin/env python3
"""
既存のDiscoveryレコードの説明文を一括で要約するバッチスクリプト

Phase 3: 説明文の日本語翻訳・要約
全てのdescriptionを日本語に翻訳して約200文字に要約し、description_summary_jaに保存
"""
import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from src.tech_auto_adopter.web.database import get_database_url
from src.tech_auto_adopter.web.models_db import Discovery
from src.tech_auto_adopter.web.routes.translate import SummarizeRequest, summarize_text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def batch_summarize_descriptions():
    """
    既存のDiscoveryレコードの説明文を一括要約
    """
    logger.info("🚀 バッチ要約処理を開始します")

    # データベース接続
    database_url = get_database_url()
    engine = create_async_engine(database_url, echo=False)
    async_session_maker = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session_maker() as session:
        # description_summary_jaがNullで、descriptionが存在するレコードを取得
        result = await session.execute(
            select(Discovery)
            .where(Discovery.description.isnot(None))
            .where(Discovery.description_summary_ja.is_(None))
        )
        discoveries = result.scalars().all()

        total = len(discoveries)
        logger.info(f"📊 対象レコード数: {total}件")

        if total == 0:
            logger.info("✅ 全てのレコードは既に要約済みです")
            return

        # プログレス表示用
        processed = 0
        cached = 0
        api_calls = 0
        errors = 0
        start_time = datetime.now()

        for i, discovery in enumerate(discoveries, 1):
            try:
                # プログレス表示（10件ごと、または最後）
                if i % 10 == 0 or i == total:
                    elapsed = (datetime.now() - start_time).total_seconds()
                    rate = i / elapsed if elapsed > 0 else 0
                    eta = (total - i) / rate if rate > 0 else 0
                    logger.info(
                        f"⏳ 進捗: {i}/{total} ({i/total*100:.1f}%) | "
                        f"処理速度: {rate:.1f}件/秒 | ETA: {eta:.0f}秒"
                    )

                # 要約リクエスト作成
                request = SummarizeRequest(
                    text=discovery.description,
                    max_length=200,
                )

                # 要約API呼び出し
                response = await summarize_text(request, session)

                # 結果を保存（APIが既に保存しているが、念のため確認）
                if not response.cached:
                    api_calls += 1
                else:
                    cached += 1

                processed += 1

                # 5件ごとにコミット（パフォーマンス向上）
                if i % 5 == 0:
                    await session.commit()

            except Exception as e:
                errors += 1
                logger.error(f"❌ エラー (ID: {discovery.id}): {str(e)[:100]}")
                # エラーが発生しても継続
                continue

        # 最終コミット
        await session.commit()

        # 統計情報
        elapsed_total = (datetime.now() - start_time).total_seconds()
        logger.info("=" * 70)
        logger.info("✅ バッチ要約処理が完了しました")
        logger.info("=" * 70)
        logger.info(f"📊 統計情報:")
        logger.info(f"  - 対象レコード数: {total}件")
        logger.info(f"  - 処理成功: {processed}件")
        logger.info(f"  - エラー: {errors}件")
        logger.info(f"  - キャッシュヒット: {cached}件 ({cached/total*100:.1f}%)")
        logger.info(f"  - API呼び出し: {api_calls}件 ({api_calls/total*100:.1f}%)")
        logger.info(f"  - 処理時間: {elapsed_total:.1f}秒")
        logger.info(f"  - 平均速度: {total/elapsed_total:.1f}件/秒")
        logger.info("=" * 70)


if __name__ == "__main__":
    try:
        asyncio.run(batch_summarize_descriptions())
    except KeyboardInterrupt:
        logger.info("\n⚠️ 処理が中断されました")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ 予期しないエラー: {e}", exc_info=True)
        sys.exit(1)
