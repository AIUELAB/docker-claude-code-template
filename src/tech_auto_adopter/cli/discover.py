#!/usr/bin/env python3
"""
Tech Auto-Adopter CLI - 技術発見コマンド

Usage:
    python3 src/tech_auto_adopter/cli/discover.py --mode daily
    python3 src/tech_auto_adopter/cli/discover.py --mode realtime
"""

import argparse
import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.discovery.sources import DiscoveryEngine
from src.tech_auto_adopter.evaluation.scorer import TechScorer
from src.tech_auto_adopter.web.database import AsyncSessionLocal
from src.tech_auto_adopter.web.models_db import Discovery

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def discover_daily():
    """毎日の定期発見実行"""
    logger.info("Starting daily discovery run...")

    # 発見エンジン初期化
    engine = DiscoveryEngine()
    scorer = TechScorer()

    # ソースから技術を発見
    discoveries = await engine.discover_from_all_sources()
    logger.info(f"Found {len(discoveries)} potential technologies")

    # 評価とDB保存
    async with AsyncSessionLocal() as db:
        saved_count = 0
        for tech in discoveries:
            # スコアリング
            score = scorer.calculate_total_score(tech)

            if score >= 70.0:  # 閾値以上のみ保存
                # DB保存
                db_discovery = Discovery(
                    id=tech["id"],
                    title=tech["title"],
                    url=tech["url"],
                    source=tech["source"],
                    category=tech["category"],
                    package_name=tech.get("package_name"),
                    description=tech.get("description"),
                    total_score=score,
                    popularity_score=tech["scores"]["popularity"],
                    quality_score=tech["scores"]["quality"],
                    security_score=tech["scores"]["security"],
                    compatibility_score=tech["scores"]["compatibility"],
                    github_stars=tech.get("github_stars"),
                    github_url=tech.get("github_url"),
                    documentation_url=tech.get("documentation_url"),
                    status="discovered",
                    discovered_at=datetime.now(),
                )

                db.add(db_discovery)
                saved_count += 1

        await db.commit()
        logger.info(f"Saved {saved_count} discoveries to database")

    return saved_count


async def discover_realtime():
    """リアルタイム監視実行"""
    logger.info("Starting realtime monitoring...")
    # TODO: RSS/Webhook監視実装
    logger.warning("Realtime monitoring not yet implemented")


def main():
    parser = argparse.ArgumentParser(description="Tech Auto-Adopter Discovery CLI")
    parser.add_argument(
        "--mode",
        choices=["daily", "realtime"],
        required=True,
        help="Discovery mode: daily or realtime",
    )

    args = parser.parse_args()

    try:
        if args.mode == "daily":
            result = asyncio.run(discover_daily())
            logger.info(f"Daily discovery completed: {result} technologies saved")
            sys.exit(0)
        elif args.mode == "realtime":
            asyncio.run(discover_realtime())
        else:
            logger.error(f"Unknown mode: {args.mode}")
            sys.exit(1)
    except Exception as e:
        logger.error(f"Discovery failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
