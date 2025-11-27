#!/usr/bin/env python3
"""
ニュース記事をdiscoveriesテーブルにマイグレーションするスクリプト

news_articles.db の articles テーブルから discoveries テーブルへETL処理を実行

使用方法:
    # ドライラン（書き込まない）
    python3 scripts/migrate_news_to_discoveries.py --dry-run

    # Anthropicのみマイグレーション
    python3 scripts/migrate_news_to_discoveries.py --site anthropic

    # Cursor + Anthropicをマイグレーション
    python3 scripts/migrate_news_to_discoveries.py --site cursor,anthropic

    # 全サイトをマイグレーション（最大100件）
    python3 scripts/migrate_news_to_discoveries.py --limit 100

    # 本番実行（全件）
    python3 scripts/migrate_news_to_discoveries.py
"""

import argparse
import asyncio
import json
import logging
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.database import get_db
from src.tech_auto_adopter.web.models_db import Discovery

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/news_migration.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# データベースパス
NEWS_DB_PATH = Path(".tech_cache/news_articles.db")


def infer_category(article: dict[str, Any]) -> str:
    """
    記事のタグとタイトルからカテゴリを推論

    優先順位:
    1. タグに明示的なキーワードがある
    2. タイトルからキーワード検出
    3. デフォルト: dev_article
    """
    tags = article.get("tags", "").lower()
    title = article.get("title", "").lower()

    # MCPサーバー・MCP関連
    if "mcp" in tags or "mcp server" in title or "model context protocol" in title:
        return "mcp_server" if "server" in title else "mcp"

    # エージェント関連
    if "agent" in tags or "agent" in title:
        return "dev_tool"

    # フレームワーク・ライブラリ
    if "sdk" in tags or "framework" in tags or "library" in tags:
        return "framework"

    # ツール・CLI
    if "tool" in tags or "cli" in tags:
        return "dev_tool"

    # チュートリアル
    if "tutorial" in tags or "guide" in tags or "how to" in title:
        return "tutorial"

    # ベストプラクティス
    if "best practice" in tags or "claude" in title:
        return "best_practice"

    # デフォルト
    return "dev_article"


def calculate_scores(article: dict[str, Any]) -> dict[str, float]:
    """
    記事のスコアを計算

    公式ニュースは基本高評価だが、新しさに応じて調整
    """
    base_score = 75.0

    # 公開日からの経過時間でボーナス計算
    recency_bonus = 0.0
    published_at_str = article.get("published_at")
    if published_at_str:
        try:
            published_at = datetime.fromisoformat(published_at_str.replace("Z", "+00:00"))
            days_old = (datetime.now() - published_at.replace(tzinfo=None)).days
            # 新しいほど高スコア（最大+10点）
            recency_bonus = max(0, min(10, 10 - (days_old / 30)))
        except Exception:
            pass

    # サイト別の信頼度
    site_bonus = 0.0
    site = article.get("site", "").lower()
    if site == "anthropic":
        site_bonus = 5.0  # Anthropic公式は最高評価
    elif site == "cursor":
        site_bonus = 3.0  # Cursor公式も高評価
    elif site == "openai":
        site_bonus = 4.0  # OpenAI公式も高評価

    total_score = base_score + recency_bonus + site_bonus

    return {
        "total_score": round(total_score, 1),
        "popularity_score": round(base_score * 0.9, 1),  # 公式なので高い
        "quality_score": round(base_score * 1.0, 1),  # 公式なので最高品質
        "security_score": round(base_score * 1.0, 1),  # 公式なので安全
        "compatibility_score": round(base_score * 0.8, 1),  # 汎用性はやや低め
    }


async def migrate_article_to_discovery(
    article: dict[str, Any],
    db: AsyncSession,
    dry_run: bool = False,
) -> tuple[bool, str]:
    """
    1件の記事をdiscoveriesテーブルに挿入

    Returns:
        (success: bool, message: str)
    """
    try:
        # ID生成（既存のdiscoveriesと衝突しないようにプレフィックス追加）
        discovery_id = f"news_{article['id']}"

        # 既存チェック
        stmt = select(Discovery).where(Discovery.id == discovery_id)
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            return False, f"既存: {discovery_id}"

        # スコア計算
        scores = calculate_scores(article)

        # カテゴリ推論
        category = infer_category(article)

        # 公開日時パース
        discovered_at = datetime.now()
        published_at_str = article.get("published_at")
        if published_at_str:
            try:
                discovered_at = datetime.fromisoformat(
                    published_at_str.replace("Z", "+00:00")
                ).replace(tzinfo=None)
            except Exception:
                pass

        # description作成（summaryを優先、なければcontent_textの先頭500文字）
        description = article.get("summary") or ""
        if not description:
            content_text = article.get("content_text") or ""
            description = content_text[:500] if content_text else ""

        # Discovery作成
        discovery = Discovery(
            id=discovery_id,
            title=article["title"],
            url=article["canonical_url"],
            source=article["site"],  # "openai", "anthropic", "cursor"
            category=category,
            description=description,
            total_score=scores["total_score"],
            popularity_score=scores["popularity_score"],
            quality_score=scores["quality_score"],
            security_score=scores["security_score"],
            compatibility_score=scores["compatibility_score"],
            status="discovered",
            discovered_at=discovered_at,
            # 翻訳はまだなし（後でバッチ処理）
            title_ja=None,
            description_ja=None,
            description_summary_ja=None,
            translated_at=None,
        )

        if not dry_run:
            db.add(discovery)
            await db.commit()

        return True, f"成功: {discovery_id} (score: {scores['total_score']})"

    except Exception as e:
        logger.error(f"マイグレーション失敗: {article.get('id')} - {e}")
        return False, f"エラー: {e}"


async def main(args: argparse.Namespace) -> None:
    """メイン処理"""

    # ニュースDBが存在するか確認
    if not NEWS_DB_PATH.exists():
        logger.error(f"ニュースデータベースが見つかりません: {NEWS_DB_PATH}")
        sys.exit(1)

    logger.info("=" * 80)
    logger.info("ニュース記事マイグレーション開始")
    logger.info(f"ソース: {NEWS_DB_PATH}")
    logger.info(f"ターゲット: discoveries テーブル")
    logger.info(f"モード: {'ドライラン' if args.dry_run else '本番実行'}")
    if args.site:
        logger.info(f"フィルタ: {args.site}")
    if args.limit:
        logger.info(f"件数制限: {args.limit}件")
    logger.info("=" * 80)

    # news_articles.dbから記事を取得
    conn = sqlite3.connect(NEWS_DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # クエリ構築
    query = "SELECT * FROM articles"
    conditions = []
    params = []

    if args.site:
        sites = [s.strip() for s in args.site.split(",")]
        placeholders = ",".join(["?" for _ in sites])
        conditions.append(f"site IN ({placeholders})")
        params.extend(sites)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY published_at DESC"

    if args.limit:
        query += f" LIMIT {args.limit}"

    logger.info(f"クエリ: {query}")
    logger.info(f"パラメータ: {params}")

    cursor.execute(query, params)
    articles = [dict(row) for row in cursor.fetchall()]
    conn.close()

    logger.info(f"取得した記事数: {len(articles)}件")

    # 統計
    stats = {
        "total": len(articles),
        "success": 0,
        "skipped": 0,
        "error": 0,
        "by_site": {},
    }

    # マイグレーション実行
    async for db in get_db():
        for i, article in enumerate(articles, 1):
            site = article["site"]
            if site not in stats["by_site"]:
                stats["by_site"][site] = {"success": 0, "skipped": 0, "error": 0}

            success, message = await migrate_article_to_discovery(article, db, args.dry_run)

            if success:
                stats["success"] += 1
                stats["by_site"][site]["success"] += 1
                if i % 10 == 0:
                    logger.info(f"[{i}/{len(articles)}] {message}")
            elif "既存" in message:
                stats["skipped"] += 1
                stats["by_site"][site]["skipped"] += 1
            else:
                stats["error"] += 1
                stats["by_site"][site]["error"] += 1
                logger.warning(f"[{i}/{len(articles)}] {message}")

        break  # 1回のセッションで全て処理

    # 結果表示
    logger.info("=" * 80)
    logger.info("マイグレーション完了")
    logger.info(f"総件数: {stats['total']}件")
    logger.info(f"成功: {stats['success']}件")
    logger.info(f"スキップ（既存）: {stats['skipped']}件")
    logger.info(f"エラー: {stats['error']}件")
    logger.info("")
    logger.info("サイト別統計:")
    for site, site_stats in stats["by_site"].items():
        logger.info(
            f"  {site}: 成功={site_stats['success']}, "
            f"スキップ={site_stats['skipped']}, エラー={site_stats['error']}"
        )
    logger.info("=" * 80)

    if args.dry_run:
        logger.warning("⚠️ ドライランモードのため、データベースには書き込まれていません")
        logger.info("本番実行する場合は --dry-run オプションを外してください")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="ニュース記事をdiscoveriesテーブルにマイグレーション"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="ドライランモード（データベースに書き込まない）",
    )
    parser.add_argument(
        "--site",
        type=str,
        help="マイグレーション対象のサイト（カンマ区切り: anthropic,cursor,openai）",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="マイグレーション件数の上限",
    )

    args = parser.parse_args()

    # 非同期実行
    asyncio.run(main(args))
