#!/usr/bin/env python3
"""
Tips日本語同期スクリプト

contentが既に日本語の場合、content_jaにコピー
"""
import asyncio
import logging
import os
import sys
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.tech_auto_adopter.web.models_db import Tip

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def sync_japanese_tips():
    """日本語Tipsをcontent_jaにコピー"""
    
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL環境変数が設定されていません")
    
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    try:
        async with async_session() as session:
            # content_jaがNULLのTipsを取得
            query = select(Tip).where(Tip.content_ja.is_(None))
            result = await session.execute(query)
            tips = result.scalars().all()
            
            total = len(tips)
            logger.info(f"同期対象Tips: {total}件")
            
            if total == 0:
                logger.info("同期が必要なTipsはありません")
                return
            
            # 同期実行
            for i, tip in enumerate(tips, 1):
                logger.info(f"[{i}/{total}] Tip ID: {tip.id[:12]}... を同期中")
                
                # contentをcontent_jaにコピー
                tip.content_ja = tip.content
                tip.updated_at = datetime.utcnow()
            
            # 一括コミット
            await session.commit()
            
            logger.info("\n" + "="*50)
            logger.info("Tips日本語同期完了")
            logger.info("="*50)
            logger.info(f"  同期完了: {total}件")
            logger.info("="*50)
            
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(sync_japanese_tips())
