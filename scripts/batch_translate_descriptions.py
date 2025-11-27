#!/usr/bin/env python3
"""
説明文翻訳バッチ処理スクリプト

description_ja が NULL のdiscoveriesを一括翻訳
OpenAI GPT-4o を使用（説明文用に最適化）
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from openai import AsyncOpenAI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.database import get_db
from src.tech_auto_adopter.web.models_db import Discovery

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/batch_translate_descriptions.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class DescriptionTranslationService:
    """説明文翻訳サービス"""

    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(api_key=api_key)
        self.cache = {}  # 簡易キャッシュ

    async def translate_description(self, description: str, max_length: int = 1000) -> str:
        """
        説明文を日本語に翻訳

        Args:
            description: 英語説明文
            max_length: 翻訳対象の最大文字数（長すぎる場合は切り詰め）

        Returns:
            日本語説明文
        """
        # 長すぎる場合は切り詰める（APIコスト削減）
        truncated = description[:max_length] if len(description) > max_length else description

        # キャッシュチェック（同じdescriptionの重複翻訳を避ける）
        cache_key = truncated[:100]  # 最初の100文字をキーに
        if cache_key in self.cache:
            logger.debug(f"Cache hit for description: {cache_key[:50]}...")
            return self.cache[cache_key]

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "あなたは技術記事の説明文翻訳の専門家です。\n"
                            "以下のルールに従ってください：\n"
                            "1. 専門用語（API、Claude、Cursor、GPT、MCP等）は英語のまま\n"
                            "2. 自然で読みやすい日本語表現\n"
                            "3. 説明文のみを返す（余計な説明不要）\n"
                            "4. 元の意味を正確に伝える\n"
                            "5. 箇条書きやリストは元の形式を保つ"
                        )
                    },
                    {
                        "role": "user",
                        "content": f"以下の技術記事の説明文を日本語に翻訳してください：\n\n{truncated}"
                    }
                ],
                temperature=0.3,
                max_tokens=800,  # 説明文は長めなのでmax_tokensを増やす
            )

            translated = response.choices[0].message.content.strip()

            # キャッシュに保存
            self.cache[cache_key] = translated

            return translated

        except Exception as e:
            logger.error(f"Translation API error for description: {e}")
            # フォールバック: 元のテキストに [要翻訳] マーク
            return f"[要翻訳] {truncated[:200]}..."


async def batch_translate_descriptions(
    db: AsyncSession,
    translator: DescriptionTranslationService,
    limit: int = None,
    source_filter: str = None,
    skip_null_descriptions: bool = True,
):
    """
    未翻訳説明文を一括翻訳

    Args:
        db: データベースセッション
        translator: 翻訳サービス
        limit: 処理件数上限（None=全件）
        source_filter: ソースフィルタ（例: 'anthropic,cursor'）
        skip_null_descriptions: description自体がNULLの場合スキップ（デフォルト: True）
    """
    # クエリ構築
    stmt = select(Discovery).where(Discovery.description_ja == None)

    # description自体がNULLのものをスキップ
    if skip_null_descriptions:
        stmt = stmt.where(Discovery.description != None)

    if source_filter:
        sources = [s.strip() for s in source_filter.split(',')]
        stmt = stmt.where(Discovery.source.in_(sources))

    if limit:
        stmt = stmt.limit(limit)

    result = await db.execute(stmt)
    discoveries = result.scalars().all()

    total = len(discoveries)
    logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    logger.info(f"🚀 説明文バッチ翻訳処理開始")
    logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    logger.info(f"対象件数: {total}件")
    if source_filter:
        logger.info(f"ソースフィルタ: {source_filter}")
    logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    success_count = 0
    error_count = 0
    skipped_count = 0

    start_time = datetime.now()

    for i, discovery in enumerate(discoveries, 1):
        try:
            # descriptionがNULLの場合はスキップ
            if not discovery.description or discovery.description.strip() == "":
                skipped_count += 1
                logger.debug(f"⏭️  スキップ [{discovery.id}]: description が空")
                continue

            # 説明文翻訳
            description_ja = await translator.translate_description(discovery.description)

            # データベース更新
            await db.execute(
                update(Discovery)
                .where(Discovery.id == discovery.id)
                .values(
                    description_ja=description_ja,
                    translated_at=datetime.now()
                )
            )
            await db.commit()

            success_count += 1

            # 進捗表示（10件ごと）
            if i % 10 == 0:
                elapsed = (datetime.now() - start_time).total_seconds()
                rate = i / elapsed if elapsed > 0 else 0
                eta = (total - i) / rate if rate > 0 else 0

                logger.info(
                    f"⏳ 進捗: {i}/{total} ({i/total*100:.1f}%) | "
                    f"成功: {success_count} | エラー: {error_count} | "
                    f"スキップ: {skipped_count} | "
                    f"速度: {rate:.2f}件/秒 | ETA: {eta:.0f}秒"
                )

            # レート制限対策（約3リクエスト/秒）
            # 説明文はmax_tokensが大きいのでやや控えめに
            await asyncio.sleep(0.4)

        except Exception as e:
            error_count += 1
            logger.error(f"❌ 翻訳失敗 [{discovery.id}]: {e}")
            continue

    # 最終結果
    elapsed_total = (datetime.now() - start_time).total_seconds()
    logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    logger.info(f"✅ 説明文バッチ翻訳完了")
    logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    logger.info(f"処理件数: {total}件")
    logger.info(f"成功: {success_count}件")
    logger.info(f"エラー: {error_count}件")
    logger.info(f"スキップ: {skipped_count}件")
    logger.info(f"所要時間: {elapsed_total:.1f}秒 ({elapsed_total/60:.1f}分)")
    logger.info(f"平均速度: {total/elapsed_total:.2f}件/秒")
    logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


async def main():
    """メイン処理"""
    import argparse

    parser = argparse.ArgumentParser(description="説明文一括翻訳")
    parser.add_argument(
        "--limit",
        type=int,
        help="処理件数上限（テスト用）",
    )
    parser.add_argument(
        "--source",
        type=str,
        help="ソースフィルタ（例: anthropic,cursor）",
    )
    parser.add_argument(
        "--include-null-descriptions",
        action="store_true",
        help="description自体がNULLのレコードも処理対象に含める",
    )
    args = parser.parse_args()

    # APIキー確認
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("❌ OPENAI_API_KEY が設定されていません")
        sys.exit(1)

    # 翻訳サービス初期化
    translator = DescriptionTranslationService(api_key=api_key)

    # データベース接続
    async for db in get_db():
        await batch_translate_descriptions(
            db=db,
            translator=translator,
            limit=args.limit,
            source_filter=args.source,
            skip_null_descriptions=not args.include_null_descriptions,
        )
        break  # 1回のセッションで完了


if __name__ == "__main__":
    asyncio.run(main())
