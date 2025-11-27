#!/usr/bin/env python3
"""
Daily Summary Notification Script

Tech Auto-Adopterの1日の活動サマリーを通知します。
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# プロジェクトルートをpathに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.notifications import NotificationManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def send_daily_summary():
    """デイリーサマリーを送信"""
    print("=" * 60)
    print("Tech Auto-Adopter - Daily Summary")
    print("=" * 60)
    print()

    # 通知マネージャー初期化
    manager = NotificationManager()

    # 統計情報を収集
    stats = await collect_daily_stats()

    # サマリー通知送信
    if stats["total_evaluations"] > 0 or stats["high_score_count"] > 0:
        result = await manager.notify_daily_summary(
            total_evaluations=stats["total_evaluations"],
            high_score_count=stats["high_score_count"],
            auto_adopted_count=stats["auto_adopted_count"],
            average_score=stats["average_score"]
        )

        print(f"\n📊 Daily Summary Sent:")
        print(f"   Total Evaluations: {stats['total_evaluations']}")
        print(f"   High Score Count: {stats['high_score_count']}")
        print(f"   Auto Adopted: {stats['auto_adopted_count']}")
        print(f"   Average Score: {stats['average_score']:.1f}")
        print()
        print(f"   Slack: {'✅ Sent' if result['slack'] else '❌ Not sent'}")
        print(f"   Email: {'✅ Sent' if result['email'] else '❌ Not sent'}")
    else:
        print("⚠️  No evaluations performed today, skipping summary")

    # クリーンアップ
    await manager.close()

    print()
    print("=" * 60)
    print("✅ Daily Summary Complete")
    print("=" * 60)


async def collect_daily_stats() -> dict:
    """
    今日の統計情報を収集

    Returns:
        統計情報辞書
    """
    stats = {
        "total_evaluations": 0,
        "high_score_count": 0,
        "auto_adopted_count": 0,
        "average_score": 0.0,
    }

    # YouTubeキャッシュから今日の評価を収集
    cache_dir = PROJECT_ROOT / ".tech_cache"
    youtube_eval_file = cache_dir / "youtube_evaluations.jsonl"

    if youtube_eval_file.exists():
        today = datetime.now(timezone.utc).date()

        total_score_sum = 0.0
        evaluations_today = []

        try:
            with open(youtube_eval_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue

                    try:
                        evaluation = json.loads(line)

                        # 日付チェック
                        eval_date_str = evaluation.get("evaluated_at", "")
                        if eval_date_str:
                            eval_date = datetime.fromisoformat(
                                eval_date_str.replace("Z", "+00:00")
                            ).date()

                            if eval_date == today:
                                evaluations_today.append(evaluation)

                                # スコアを集計
                                total_score = evaluation.get("total_score", 0.0)
                                total_score_sum += total_score

                                if total_score >= 70:
                                    stats["high_score_count"] += 1

                                if evaluation.get("should_adopt", False):
                                    stats["auto_adopted_count"] += 1

                    except json.JSONDecodeError:
                        continue

            stats["total_evaluations"] = len(evaluations_today)

            if evaluations_today:
                stats["average_score"] = total_score_sum / len(evaluations_today)

            logger.info(f"📊 Collected stats from {len(evaluations_today)} evaluations today")

        except Exception as e:
            logger.error(f"❌ Failed to collect stats: {e}")

    else:
        logger.info("⚠️  No YouTube evaluation cache found")

    # 自動採用履歴からも収集
    adopted_urls_file = cache_dir / "auto_adopted_urls.json"
    if adopted_urls_file.exists():
        try:
            with open(adopted_urls_file, "r", encoding="utf-8") as f:
                adopted_urls = json.load(f)
                today = datetime.now(timezone.utc).date()

                # 今日の採用数をカウント（URLに日付情報がない場合は全体数を使用）
                # より正確にはevaluations.jsonlから取得すべき
                logger.info(f"📊 Total auto-adopted URLs: {len(adopted_urls)}")

        except Exception as e:
            logger.warning(f"⚠️  Failed to read adopted URLs: {e}")

    return stats


if __name__ == "__main__":
    # .envファイルをロード
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        from dotenv import load_dotenv
        load_dotenv(env_file)
        logger.info("✅ .env file loaded")
    else:
        logger.warning("⚠️  .env file not found")

    # 非同期実行
    asyncio.run(send_daily_summary())
