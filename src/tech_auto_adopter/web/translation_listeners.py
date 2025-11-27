#!/usr/bin/env python3
"""
SQLAlchemy イベントリスナー

新規レコード追加・更新時に自動的に翻訳を実行
"""

import logging
from datetime import datetime

from sqlalchemy import event
from sqlalchemy.orm import Session

from .models_db import Discovery
from .translation_service import get_translator

logger = logging.getLogger(__name__)


def setup_translation_listeners():
    """
    翻訳イベントリスナーをセットアップ

    Discoveryモデルに対して以下のイベントリスナーを登録:
    - before_insert: 新規レコード挿入前に自動翻訳
    - before_update: レコード更新前に未翻訳フィールドを翻訳
    """
    # before_insertイベントリスナー
    event.listen(Discovery, "before_insert", auto_translate_on_insert)

    # before_updateイベントリスナー
    event.listen(Discovery, "before_update", auto_translate_on_update)

    logger.info("✅ 翻訳イベントリスナーをセットアップしました")


def auto_translate_on_insert(mapper, connection, target: Discovery):
    """
    新規レコード挿入時の自動翻訳

    Phase 5拡張: description_summary_jaも自動生成

    Args:
        mapper: SQLAlchemy mapper
        connection: データベース接続
        target: 挿入対象のDiscoveryインスタンス
    """
    translator = get_translator()

    try:
        # title_ja は必須（NOT NULL制約）
        if not target.title_ja and target.title:
            logger.info(f"🔄 新規レコードのタイトル翻訳: {target.title[:50]}...")
            target.title_ja = translator.translate_title_sync(target.title)
            logger.info(f"✅ タイトル翻訳完了: {target.title_ja[:50]}...")

        # description_ja も即座に翻訳を試みる（エラー時はスキップ）
        if not target.description_ja and target.description:
            try:
                logger.info(f"🔄 新規レコードの説明文翻訳: {target.description[:50]}...")
                target.description_ja = translator.translate_description_sync(
                    target.description
                )
                logger.info(f"✅ 説明文翻訳完了: {target.description_ja[:50]}...")
            except Exception as e:
                logger.warning(
                    f"⚠️ 説明文翻訳スキップ（後で再試行可能）: {e}"
                )

        # Phase 5: description_summary_ja を自動生成
        if not target.description_summary_ja and target.description_ja:
            try:
                logger.info(f"🔄 新規レコードの要約生成: {target.description_ja[:50]}...")
                target.description_summary_ja = translator.summarize_description_sync(
                    target.description_ja
                )
                logger.info(
                    f"✅ 要約生成完了: {target.description_summary_ja[:50]}..."
                )
            except Exception as e:
                logger.warning(f"⚠️ 要約生成スキップ（後で再試行可能）: {e}")

        # 翻訳タイムスタンプ
        target.translated_at = datetime.now()

    except Exception as e:
        logger.error(f"❌ 自動翻訳エラー（挿入時）: {e}")
        # title_jaが翻訳できない場合はフォールバック
        if not target.title_ja and target.title:
            target.title_ja = f"[要翻訳] {target.title}"


def auto_translate_on_update(mapper, connection, target: Discovery):
    """
    レコード更新時の自動翻訳

    Phase 5拡張: description_summary_jaも自動生成

    Args:
        mapper: SQLAlchemy mapper
        connection: データベース接続
        target: 更新対象のDiscoveryインスタンス
    """
    translator = get_translator()

    try:
        # title_ja が未翻訳、またはtitleが変更された場合
        if not target.title_ja or _is_field_changed(target, "title"):
            if target.title:
                logger.info(f"🔄 更新レコードのタイトル翻訳: {target.title[:50]}...")
                target.title_ja = translator.translate_title_sync(target.title)
                logger.info(f"✅ タイトル翻訳完了: {target.title_ja[:50]}...")

        # description_ja が未翻訳、またはdescriptionが変更された場合
        if (
            not target.description_ja or _is_field_changed(target, "description")
        ) and target.description:
            try:
                logger.info(f"🔄 更新レコードの説明文翻訳: {target.description[:50]}...")
                target.description_ja = translator.translate_description_sync(
                    target.description
                )
                logger.info(f"✅ 説明文翻訳完了: {target.description_ja[:50]}...")
            except Exception as e:
                logger.warning(f"⚠️ 説明文翻訳スキップ: {e}")

        # Phase 5: description_summary_ja が未翻訳、またはdescription_jaが変更された場合
        if (
            not target.description_summary_ja
            or _is_field_changed(target, "description_ja")
        ) and target.description_ja:
            try:
                logger.info(
                    f"🔄 更新レコードの要約生成: {target.description_ja[:50]}..."
                )
                target.description_summary_ja = translator.summarize_description_sync(
                    target.description_ja
                )
                logger.info(
                    f"✅ 要約生成完了: {target.description_summary_ja[:50]}..."
                )
            except Exception as e:
                logger.warning(f"⚠️ 要約生成スキップ: {e}")

        # 翻訳タイムスタンプ更新
        target.translated_at = datetime.now()

    except Exception as e:
        logger.error(f"❌ 自動翻訳エラー（更新時）: {e}")


def _is_field_changed(target: Discovery, field_name: str) -> bool:
    """
    フィールドが変更されたかチェック

    Args:
        target: Discoveryインスタンス
        field_name: フィールド名

    Returns:
        変更された場合True
    """
    if not hasattr(target, "_sa_instance_state"):
        return False

    # SQLAlchemyの変更履歴から判定
    history = target._sa_instance_state.attrs.get(field_name)
    if history is None:
        return False

    return history.history.has_changes()


# 自動セットアップ（モジュールインポート時に実行）
# アプリケーション起動時に一度だけ呼ばれる
setup_translation_listeners()
