#!/usr/bin/env python3
"""
データベースインデックス最適化スクリプト

このスクリプトは以下のインデックスを作成します：
1. articles テーブル: canonical_url, site, published_at
2. article_evaluations テーブル: article_url, total_score
3. article_prs テーブル: pr_number, status, created_at
4. 複合インデックス: よく使われるフィルタ条件の組み合わせ
"""

import asyncio
import logging
import sys
from pathlib import Path

import aiosqlite

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# データベースパス
DB_PATH = Path(".tech_cache/news_articles.db")


async def analyze_query_plan(db: aiosqlite.Connection, query: str, description: str):
    """クエリの実行計画を分析"""
    logger.info(f"\n📊 {description}")
    logger.info(f"Query: {query}")

    async with db.execute(f"EXPLAIN QUERY PLAN {query}") as cursor:
        rows = await cursor.fetchall()
        for row in rows:
            logger.info(f"  {row}")


async def create_indexes(db: aiosqlite.Connection):
    """インデックスを作成"""

    indexes = [
        # articles テーブル - 基本インデックス
        (
            "idx_articles_url",
            "CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(canonical_url)"
        ),
        (
            "idx_articles_site",
            "CREATE INDEX IF NOT EXISTS idx_articles_site ON articles(site)"
        ),
        (
            "idx_articles_published",
            "CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at DESC)"
        ),

        # articles テーブル - 複合インデックス
        (
            "idx_articles_site_published",
            "CREATE INDEX IF NOT EXISTS idx_articles_site_published ON articles(site, published_at DESC)"
        ),

        # article_evaluations テーブル
        (
            "idx_evaluations_url",
            "CREATE INDEX IF NOT EXISTS idx_evaluations_url ON article_evaluations(article_url)"
        ),
        (
            "idx_evaluations_score",
            "CREATE INDEX IF NOT EXISTS idx_evaluations_score ON article_evaluations(total_score DESC)"
        ),
        (
            "idx_evaluations_url_score",
            "CREATE INDEX IF NOT EXISTS idx_evaluations_url_score ON article_evaluations(article_url, total_score DESC)"
        ),

        # article_prs テーブル
        (
            "idx_prs_number",
            "CREATE INDEX IF NOT EXISTS idx_prs_number ON article_prs(pr_number)"
        ),
        (
            "idx_prs_status",
            "CREATE INDEX IF NOT EXISTS idx_prs_status ON article_prs(status)"
        ),
        (
            "idx_prs_created",
            "CREATE INDEX IF NOT EXISTS idx_prs_created ON article_prs(created_at DESC)"
        ),
        (
            "idx_prs_status_created",
            "CREATE INDEX IF NOT EXISTS idx_prs_status_created ON article_prs(status, created_at DESC)"
        ),
    ]

    logger.info("=" * 60)
    logger.info("🔧 データベースインデックスの作成を開始します")
    logger.info("=" * 60)

    created_count = 0
    for name, sql in indexes:
        try:
            await db.execute(sql)
            logger.info(f"✅ インデックス作成成功: {name}")
            created_count += 1
        except Exception as e:
            logger.error(f"❌ インデックス作成失敗: {name} - {e}")

    await db.commit()

    logger.info("=" * 60)
    logger.info(f"✅ インデックス作成完了: {created_count}/{len(indexes)}件")
    logger.info("=" * 60)


async def verify_indexes(db: aiosqlite.Connection):
    """インデックスの存在確認"""
    logger.info("\n📋 作成されたインデックスの確認:")

    async with db.execute(
        "SELECT name, tbl_name, sql FROM sqlite_master WHERE type = 'index' AND name LIKE 'idx_%' ORDER BY tbl_name, name"
    ) as cursor:
        rows = await cursor.fetchall()

        current_table = None
        for name, tbl_name, sql in rows:
            if tbl_name != current_table:
                logger.info(f"\n📊 {tbl_name} テーブル:")
                current_table = tbl_name
            logger.info(f"  ✓ {name}")


async def benchmark_queries(db: aiosqlite.Connection):
    """クエリのベンチマーク"""
    import time

    logger.info("\n" + "=" * 60)
    logger.info("⏱️  クエリパフォーマンステスト")
    logger.info("=" * 60)

    test_queries = [
        (
            "記事一覧取得（サイト別・公開日降順）",
            "SELECT * FROM articles WHERE site = 'openai' ORDER BY published_at DESC LIMIT 20"
        ),
        (
            "評価付き記事取得（JOIN）",
            """
            SELECT a.*, COALESCE(e.total_score, 0.0) as score
            FROM articles a
            LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
            WHERE a.site = 'openai'
            ORDER BY a.published_at DESC
            LIMIT 20
            """
        ),
        (
            "PR一覧取得（ステータス別・作成日降順）",
            "SELECT * FROM article_prs WHERE status = 'open' ORDER BY created_at DESC LIMIT 20"
        ),
        (
            "高評価記事の検索",
            """
            SELECT a.*, e.total_score
            FROM articles a
            INNER JOIN article_evaluations e ON a.canonical_url = e.article_url
            WHERE e.total_score >= 70.0
            ORDER BY e.total_score DESC
            LIMIT 20
            """
        ),
    ]

    for description, query in test_queries:
        # 実行計画の確認
        await analyze_query_plan(db, query, description)

        # 実行時間の計測（10回平均）
        times = []
        for _ in range(10):
            start = time.time()
            async with db.execute(query) as cursor:
                await cursor.fetchall()
            end = time.time()
            times.append((end - start) * 1000)  # ミリ秒

        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)

        logger.info(f"⏱️  実行時間: 平均 {avg_time:.2f}ms (最小 {min_time:.2f}ms, 最大 {max_time:.2f}ms)")


async def get_database_stats(db: aiosqlite.Connection):
    """データベース統計情報を取得"""
    logger.info("\n" + "=" * 60)
    logger.info("📊 データベース統計情報")
    logger.info("=" * 60)

    # 各テーブルの行数
    tables = ["articles", "article_evaluations", "article_prs"]

    for table in tables:
        try:
            async with db.execute(f"SELECT COUNT(*) FROM {table}") as cursor:
                row = await cursor.fetchone()
                count = row[0] if row else 0
                logger.info(f"  {table}: {count:,}行")
        except Exception as e:
            logger.warning(f"  {table}: カウント取得失敗 - {e}")


async def main():
    """メイン処理"""

    # データベースの存在確認
    if not DB_PATH.exists():
        logger.error(f"❌ データベースが見つかりません: {DB_PATH}")
        logger.error("先に記事クローラーを実行してデータベースを作成してください。")
        sys.exit(1)

    logger.info(f"📂 データベースパス: {DB_PATH}")

    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            # データベース統計情報
            await get_database_stats(db)

            # インデックス作成前のベンチマーク
            logger.info("\n" + "=" * 60)
            logger.info("📊 インデックス作成前のパフォーマンス")
            logger.info("=" * 60)
            await benchmark_queries(db)

            # インデックス作成
            await create_indexes(db)

            # インデックスの確認
            await verify_indexes(db)

            # インデックス作成後のベンチマーク
            logger.info("\n" + "=" * 60)
            logger.info("📊 インデックス作成後のパフォーマンス")
            logger.info("=" * 60)
            await benchmark_queries(db)

        logger.info("\n" + "=" * 60)
        logger.info("✅ データベース最適化が完了しました！")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
