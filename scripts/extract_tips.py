#!/usr/bin/env python3
"""
Tips Extraction Script

既存のdiscoveriesからTipsを抽出してデータベースに保存
"""

import argparse
import asyncio
import hashlib
import logging
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.tips_extractor import TipsExtractor
from src.tech_auto_adopter.web.database import AsyncSessionLocal

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def extract_tips_from_discoveries(
    limit: int = 50, use_ai: bool = True, category_filter: str | None = None
) -> dict[str, int]:
    """
    Discoveriesから Tips を抽出

    Args:
        limit: 処理する discoveries の最大数
        use_ai: AI抽出を使用するか
        category_filter: カテゴリフィルタ（None=全て）

    Returns:
        抽出結果の統計
    """
    extractor = TipsExtractor()
    stats = {
        "processed": 0,
        "tips_extracted": 0,
        "tips_saved": 0,
        "errors": 0,
    }

    async with AsyncSessionLocal() as session:
        # Discoveriesを取得（description が存在するもののみ）
        from src.tech_auto_adopter.web.models_db import Discovery

        # 明示的にすべてのカラムを取得してlazy loadingを防ぐ
        query = (
            select(Discovery)
            .where(Discovery.description.isnot(None))
            .execution_options(populate_existing=True)
        )

        # カテゴリフィルタ
        if category_filter:
            query = query.where(Discovery.category == category_filter)

        # 評価スコアが高いものを優先
        query = query.order_by(Discovery.total_score.desc()).limit(limit)

        result = await session.execute(query)
        discoveries = result.scalars().all()

        logger.info(f"Processing {len(discoveries)} discoveries...")

        for discovery in discoveries:
            try:
                # セッションをリフレッシュして全カラムをロード
                await session.refresh(discovery)

                # コンテンツ準備（description_ja があれば使用、なければ英語）
                content = discovery.description_ja or discovery.description
                title = discovery.title_ja or discovery.title

                if not content or len(content) < 50:
                    logger.debug(f"Skipping {title}: content too short")
                    continue

                # Tips抽出
                tips = await extractor.extract_tips(
                    content=content,
                    title=title,
                    url=discovery.url,
                    category=discovery.category,
                    use_ai=use_ai,
                )

                stats["processed"] += 1
                stats["tips_extracted"] += len(tips)

                # データベースに保存
                from src.tech_auto_adopter.web.models_db import Tip, DiscoveryTip

                for tip in tips:
                    # Tip IDを生成（content のハッシュ）
                    tip_id = hashlib.sha256(tip.content.encode()).hexdigest()[:16]

                    # 既存チェック
                    check_query = select(Tip).where(Tip.id == tip_id)
                    existing = await session.execute(check_query)
                    if existing.scalar_one_or_none():
                        logger.debug(f"Tip already exists: {tip_id}")
                        continue

                    # Tipsモデルを作成
                    tip_model = Tip(
                        id=tip_id,
                        content=tip.content,
                        content_ja=None,  # 後で翻訳
                        category=tip.category,
                        tip_type=tip.tip_type,
                        practicality_score=tip.practicality_score,
                        reproducibility_score=tip.reproducibility_score,
                        extracted_by=tip.extracted_by,
                        source_url=tip.source_url,
                        source_title=tip.source_title,
                    )
                    session.add(tip_model)
                    # Tipを先にフラッシュ（外部キー制約のため）
                    await session.flush()

                    # Discovery-Tips リレーション
                    discovery_tip = DiscoveryTip(
                        discovery_id=discovery.id, tip_id=tip_id
                    )
                    session.add(discovery_tip)

                    stats["tips_saved"] += 1
                    logger.info(
                        f"Saved tip: {tip.category}/{tip.tip_type} "
                        f"(practicality: {tip.practicality_score:.1f})"
                    )

                # 各discoveryごとにコミット
                await session.commit()

            except Exception as e:
                logger.error(f"Failed to extract tips from {discovery.title}: {e}")
                stats["errors"] += 1
                await session.rollback()
                continue

    return stats


async def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="Extract practical tips from discoveries"
    )
    parser.add_argument(
        "--limit", type=int, default=50, help="Maximum discoveries to process"
    )
    parser.add_argument(
        "--no-ai", action="store_true", help="Disable AI extraction (pattern only)"
    )
    parser.add_argument(
        "--category",
        choices=["claude_ai", "swift", "python", "dev_tool", "cursor"],
        help="Filter by category",
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Enable verbose logging"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Tips抽出実行
    logger.info("Starting tips extraction...")
    logger.info(f"Limit: {args.limit}, AI: {not args.no_ai}, Category: {args.category}")

    stats = await extract_tips_from_discoveries(
        limit=args.limit, use_ai=not args.no_ai, category_filter=args.category
    )

    # サマリー表示
    print("\n" + "=" * 50)
    print("Tips Extraction Summary")
    print("=" * 50)
    print(f"  Discoveries processed: {stats['processed']}")
    print(f"  Tips extracted: {stats['tips_extracted']}")
    print(f"  Tips saved (new): {stats['tips_saved']}")
    print(f"  Errors: {stats['errors']}")
    print("=" * 50)

    if stats["tips_saved"] > 0:
        print(f"\n✅ Successfully extracted {stats['tips_saved']} new tips!")
    else:
        print("\n⚠️ No new tips were extracted.")


if __name__ == "__main__":
    asyncio.run(main())
