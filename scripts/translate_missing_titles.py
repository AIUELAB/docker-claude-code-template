#!/usr/bin/env python3
"""
未翻訳タイトルの一括翻訳スクリプト

title_jaがNULLのレコードに対して、タイトルを日本語に翻訳します。
"""

import os
import sys
import argparse
from pathlib import Path

# プロジェクトルートをPYTHONPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from src.tech_auto_adopter.utils.summarizer import TextSummarizer
import logging
from datetime import datetime, timezone

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def translate_missing_titles(limit=None):
    """title_jaがNULLのレコードを翻訳"""

    # データベース接続
    db_path = project_root / "tech_auto_adopter.db"  # ✅ 正しいデータベースパス
    engine = create_engine(f"sqlite:///{db_path}")

    # Summarizerを初期化（Anthropic翻訳機能付き）
    summarizer = TextSummarizer()

    with Session(engine) as session:
        # title_jaがNULLのレコードを取得（最新順）
        if limit:
            query = text("""
                SELECT id, title FROM discoveries
                WHERE title_ja IS NULL
                ORDER BY discovered_at DESC
                LIMIT :limit
            """)
            result = session.execute(query, {"limit": limit})
        else:
            query = text("""
                SELECT id, title FROM discoveries
                WHERE title_ja IS NULL
                ORDER BY discovered_at DESC
            """)
            result = session.execute(query)

        discoveries = result.fetchall()

        logger.info(f"✅ 未翻訳タイトル数: {len(discoveries)}件" + (f"（最新{limit}件）" if limit else "（全件）"))

        if not discoveries:
            logger.info("すべてのタイトルは翻訳済みです")
            return

        # 翻訳処理
        translated_count = 0
        failed_count = 0

        for discovery in discoveries:
            record_id = discovery[0]
            title = discovery[1]

            try:
                # タイトルを翻訳
                logger.info(f"翻訳中: {title[:50]}...")

                # 既に日本語の場合はそのまま
                if summarizer._is_japanese(title):
                    title_ja = title
                else:
                    # 英語→日本語翻訳
                    title_ja = summarizer._translate_to_japanese(title)

                translated_at = datetime.now(timezone.utc).isoformat()

                # データベース更新
                update_query = text("""
                    UPDATE discoveries
                    SET title_ja = :title_ja, translated_at = :translated_at
                    WHERE id = :id
                """)
                session.execute(
                    update_query,
                    {"title_ja": title_ja, "translated_at": translated_at, "id": record_id}
                )

                logger.info(f"  -> {title_ja[:50]}...")
                translated_count += 1

            except Exception as e:
                logger.error(f"翻訳失敗: {record_id} - {e}")
                failed_count += 1

        # コミット
        session.commit()

        logger.info("=" * 60)
        logger.info(f"✅ 翻訳完了: {translated_count}件")
        if failed_count > 0:
            logger.warning(f"⚠️  失敗: {failed_count}件")
        logger.info("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="未翻訳タイトルを日本語に翻訳します"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="翻訳する件数（指定しない場合は全件）"
    )
    args = parser.parse_args()

    translate_missing_titles(limit=args.limit)
