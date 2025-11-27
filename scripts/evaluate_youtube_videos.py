#!/usr/bin/env python3
"""
YouTube動画評価スクリプト

データベース内の未評価YouTube動画を評価して、スコアを更新します。
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select, update
from src.tech_auto_adopter.web.models_db import Discovery
from src.tech_auto_adopter.web.database import get_db, init_db
from src.tech_auto_adopter.models import TechArticle, TechSource, TechCategory
from src.tech_auto_adopter.evaluator import TechEvaluator
from src.tech_auto_adopter.discovery.youtube_stats import YouTubeStatsFetcher


async def evaluate_youtube_videos(
    limit: int = 0,
    force_reevaluate: bool = False,
    batch_size: int = 5
):
    """
    YouTube動画を評価してデータベースを更新

    Args:
        limit: 評価する動画数の上限（0=全件）
        force_reevaluate: 既に評価済みの動画も再評価する
        batch_size: バッチサイズ（一度に評価する数）
    """
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("🎬 YouTube Video Evaluation")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"Limit: {limit if limit > 0 else 'All'}")
    print(f"Force re-evaluate: {force_reevaluate}")
    print(f"Batch size: {batch_size}")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

    # データベース初期化
    await init_db()
    print("✅ Database initialized\n")

    # Evaluator初期化
    evaluator = TechEvaluator(project_root=project_root)
    print("✅ TechEvaluator initialized\n")

    # YouTube Stats Fetcher初期化
    try:
        stats_fetcher = YouTubeStatsFetcher()
        print("✅ YouTubeStatsFetcher initialized\n")
        youtube_api_available = True
    except ValueError as e:
        print(f"⚠️  YouTube API not configured: {e}")
        print("   Continuing without popularity scores\n")
        youtube_api_available = False

    # 統計情報
    stats = {
        "total_videos": 0,
        "evaluated": 0,
        "skipped": 0,
        "errors": 0,
        "high_score_count": 0,
        "youtube_stats_fetched": 0,
        "youtube_stats_errors": 0,
    }

    async for session in get_db():
        # YouTube動画を取得
        query = select(Discovery).where(Discovery.source == 'youtube')

        # 未評価のみ（force_reevaluate=Falseの場合）
        if not force_reevaluate:
            query = query.where(Discovery.evaluated_at.is_(None))

        # 発見日時順（新しい順）
        query = query.order_by(Discovery.discovered_at.desc())

        # 件数制限
        if limit > 0:
            query = query.limit(limit)

        result = await session.execute(query)
        videos = result.scalars().all()

        stats["total_videos"] = len(videos)
        print(f"📊 Found {len(videos)} YouTube videos to evaluate\n")

        if not videos:
            print("ℹ️  No videos to evaluate")
            break

        # バッチ処理
        for i, video in enumerate(videos, 1):
            print(f"[{i}/{len(videos)}] Evaluating: {video.title[:60]}...")
            print(f"   Channel: {video.package_name}")
            print(f"   URL: {video.url}")

            try:
                # YouTube統計情報取得（人気度スコア計算）
                popularity_score = 0.0
                if youtube_api_available:
                    try:
                        youtube_stats = await stats_fetcher.get_video_stats_from_url(video.url)
                        if youtube_stats:
                            # 公開日からの経過日数を計算
                            from datetime import datetime
                            days_since_published = 1
                            if youtube_stats.get("published_at"):
                                try:
                                    published_date = datetime.fromisoformat(
                                        youtube_stats["published_at"].replace("Z", "+00:00")
                                    )
                                    days_since_published = max(
                                        1,
                                        (datetime.now() - published_date.replace(tzinfo=None)).days
                                    )
                                except Exception:
                                    pass

                            # 人気度スコア計算
                            popularity_score = stats_fetcher.calculate_popularity_score(
                                view_count=youtube_stats["view_count"],
                                like_count=youtube_stats["like_count"],
                                comment_count=youtube_stats["comment_count"],
                                days_since_published=days_since_published,
                            )
                            stats["youtube_stats_fetched"] += 1
                            print(f"   📊 YouTube Stats: {youtube_stats['view_count']:,} views, "
                                  f"{youtube_stats['like_count']:,} likes, "
                                  f"{youtube_stats['comment_count']:,} comments")
                        else:
                            stats["youtube_stats_errors"] += 1
                    except Exception as e:
                        print(f"   ⚠️  YouTube stats error: {e}")
                        stats["youtube_stats_errors"] += 1

                # TechArticle に変換
                article = TechArticle(
                    title=video.title,
                    url=video.url,
                    source=TechSource.YOUTUBE,
                    category=TechCategory(video.category) if video.category else TechCategory.DEV_TOOL,
                    description=video.description or "",
                    author=video.package_name or "Unknown",
                    tags=[],
                    published_at=video.discovered_at,
                )

                # AI評価実行
                evaluation = await evaluator.evaluate(article)

                # 人気度スコアを上書き（YouTube API統計が取得できた場合）
                if popularity_score > 0:
                    evaluation.popularity_score = popularity_score

                # データベース更新
                await session.execute(
                    update(Discovery)
                    .where(Discovery.id == video.id)
                    .values(
                        popularity_score=evaluation.popularity_score,
                        quality_score=evaluation.quality_score,
                        security_score=evaluation.security_score,
                        compatibility_score=evaluation.compatibility_score,
                        total_score=evaluation.total_score,
                        evaluated_at=datetime.now(),
                        status='evaluated'
                    )
                )

                stats["evaluated"] += 1

                # スコア表示
                score = evaluation.total_score
                status_emoji = "🎯" if score >= 70 else "✅" if score >= 50 else "⚠️"
                print(f"   {status_emoji} Score: {score:.1f}/100")
                print(f"      Popularity: {evaluation.popularity_score:.1f}")
                print(f"      Quality: {evaluation.quality_score:.1f}")
                print(f"      Security: {evaluation.security_score:.1f}")
                print(f"      Compatibility: {evaluation.compatibility_score:.1f}")

                if score >= 70:
                    stats["high_score_count"] += 1
                    print(f"      🌟 High score candidate!")

                # バッチごとにコミット
                if i % batch_size == 0:
                    await session.commit()
                    print(f"\n💾 Batch committed ({i}/{len(videos)})\n")

            except Exception as e:
                stats["errors"] += 1
                print(f"   ❌ Error: {e}\n")
                continue

        # 最終コミット
        await session.commit()
        print("\n💾 Final commit completed")

        # サマリー表示
        print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("📊 Evaluation Summary")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"Total videos:      {stats['total_videos']}")
        print(f"Evaluated:         {stats['evaluated']}")
        print(f"Skipped:           {stats['skipped']}")
        print(f"Errors:            {stats['errors']}")
        print(f"High score (≥70):  {stats['high_score_count']}")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        if youtube_api_available:
            print(f"YouTube Stats:")
            print(f"  Fetched:         {stats['youtube_stats_fetched']}")
            print(f"  Errors:          {stats['youtube_stats_errors']}")
            success_rate = 0.0
            if stats['total_videos'] > 0:
                success_rate = (stats['youtube_stats_fetched'] / stats['total_videos']) * 100
            print(f"  Success Rate:    {success_rate:.1f}%")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        # Evaluator統計
        evaluator_stats = evaluator.get_stats()
        print("🤖 Evaluator Statistics:")
        for key, value in evaluator_stats.items():
            print(f"   {key}: {value}")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        break


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Evaluate YouTube videos in database')
    parser.add_argument(
        '--limit',
        type=int,
        default=0,
        help='Number of videos to evaluate (0=all)'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Force re-evaluate already evaluated videos'
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        default=5,
        help='Batch size for commits (default: 5)'
    )

    args = parser.parse_args()

    asyncio.run(evaluate_youtube_videos(
        limit=args.limit,
        force_reevaluate=args.force,
        batch_size=args.batch_size
    ))
