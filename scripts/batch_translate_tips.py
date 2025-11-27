#!/usr/bin/env python3
"""
Tips自動翻訳バッチスクリプト

未翻訳のTipsを検出し、Claude APIを使用して日本語翻訳を実行
"""
import asyncio
import logging
import os
import sys
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# プロジェクトルートをパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.tech_auto_adopter.web.models_db import Tip
from src.tech_auto_adopter.web.translation_service import TranslationService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def translate_tips(limit: int = 100):
    """未翻訳のTipsを翻訳"""
    
    # データベース接続
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL環境変数が設定されていません")
    
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    # 翻訳サービス初期化
    translation_service = TranslationService()
    
    try:
        async with async_session() as session:
            # 未翻訳のTipsを取得
            query = select(Tip).where(Tip.content_ja.is_(None)).limit(limit)
            result = await session.execute(query)
            tips = result.scalars().all()
            
            total = len(tips)
            logger.info(f"未翻訳Tips: {total}件")
            
            if total == 0:
                logger.info("翻訳が必要なTipsはありません")
                return
            
            # 翻訳実行
            success_count = 0
            error_count = 0
            
            for i, tip in enumerate(tips, 1):
                try:
                    logger.info(f"[{i}/{total}] Tip ID: {tip.id[:12]}... を翻訳中")
                    
                    # 翻訳実行
                    translated = await translation_service.translate_text(
                        text=tip.content,
                        target_lang="ja",
                        context=f"カテゴリ: {tip.category}, タイプ: {tip.tip_type}"
                    )
                    
                    # 更新
                    tip.content_ja = translated
                    tip.updated_at = datetime.utcnow()
                    
                    await session.commit()
                    success_count += 1
                    
                    logger.info(f"✅ 翻訳完了: {translated[:50]}...")
                    
                    # レート制限対策
                    if i % 10 == 0:
                        logger.info("10件処理完了、5秒待機...")
                        await asyncio.sleep(5)
                    else:
                        await asyncio.sleep(1)
                        
                except Exception as e:
                    logger.error(f"❌ Tip ID {tip.id[:12]} の翻訳エラー: {e}")
                    error_count += 1
                    await session.rollback()
                    continue
            
            # サマリー表示
            logger.info("\n" + "="*50)
            logger.info("Tips翻訳完了サマリー")
            logger.info("="*50)
            logger.info(f"  対象Tips: {total}件")
            logger.info(f"  成功: {success_count}件")
            logger.info(f"  失敗: {error_count}件")
            logger.info("="*50)
            
    finally:
        await engine.dispose()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Tips自動翻訳")
    parser.add_argument("--limit", type=int, default=100, help="処理するTips数の上限")
    args = parser.parse_args()
    
    asyncio.run(translate_tips(limit=args.limit))
