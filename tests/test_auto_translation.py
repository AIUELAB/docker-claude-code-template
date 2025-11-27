#!/usr/bin/env python3
"""
自動翻訳パイプライン統合テスト

Phase 4で実装した自動翻訳機能のテスト
"""

import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tech_auto_adopter.web.database import Base
from src.tech_auto_adopter.web.models_db import Discovery
from src.tech_auto_adopter.web.translation_service import TranslationService


@pytest.fixture
async def test_db_session():
    """
    テスト用データベースセッション

    SQLiteインメモリデータベースを使用
    """
    # テスト用インメモリデータベース
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # テーブル作成
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # セッションファクトリ
    async_session_maker = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    # セッションを返す
    async with async_session_maker() as session:
        yield session

    # クリーンアップ
    await engine.dispose()


@pytest.fixture
def mock_translator():
    """
    モック翻訳サービス

    実際のOpenAI APIを呼ばずにテストを実行
    """
    translator = MagicMock(spec=TranslationService)

    # translate_title_sync のモック
    translator.translate_title_sync = MagicMock(
        side_effect=lambda title: f"[日本語] {title}"
    )

    # translate_description_sync のモック
    translator.translate_description_sync = MagicMock(
        side_effect=lambda desc: f"[日本語] {desc}"
    )

    return translator


class TestAutoTranslation:
    """自動翻訳パイプラインのテスト"""

    @pytest.mark.asyncio
    async def test_insert_with_auto_translation(
        self, test_db_session: AsyncSession, mock_translator
    ):
        """
        新規レコード挿入時の自動翻訳テスト

        title_ja が自動的に翻訳されることを確認
        """
        # イベントリスナーを手動セットアップ（テスト環境のため）
        from src.tech_auto_adopter.web.translation_listeners import (
            auto_translate_on_insert,
        )

        # モック翻訳サービスを使用
        with patch(
            "src.tech_auto_adopter.web.translation_listeners.get_translator",
            return_value=mock_translator,
        ):
            # 新規Discovery作成
            discovery = Discovery(
                id="test-001",
                title="New AI Technology Breakthrough",
                description="Amazing new technology that changes everything",
                url="https://example.com/tech",
                source="test",
                category="ai",
                total_score=85.0,
                popularity_score=80.0,
                quality_score=90.0,
                security_score=85.0,
                compatibility_score=80.0,
                discovered_at=datetime.now(),
            )

            # イベントリスナーを手動で呼び出し
            auto_translate_on_insert(None, None, discovery)

            # title_ja が翻訳されているか確認
            assert discovery.title_ja is not None
            assert discovery.title_ja == "[日本語] New AI Technology Breakthrough"
            assert discovery.translated_at is not None

            # description_ja も翻訳されているか確認
            assert discovery.description_ja is not None
            assert (
                discovery.description_ja
                == "[日本語] Amazing new technology that changes everything"
            )

    @pytest.mark.asyncio
    async def test_update_with_auto_translation(
        self, test_db_session: AsyncSession, mock_translator
    ):
        """
        レコード更新時の自動翻訳テスト

        未翻訳フィールドが自動的に翻訳されることを確認
        """
        from src.tech_auto_adopter.web.translation_listeners import (
            auto_translate_on_update,
        )

        # モック翻訳サービスを使用
        with patch(
            "src.tech_auto_adopter.web.translation_listeners.get_translator",
            return_value=mock_translator,
        ):
            # 既存Discovery（未翻訳）
            discovery = Discovery(
                id="test-002",
                title="Updated Technology",
                description="Updated description",
                url="https://example.com/tech2",
                source="test",
                category="ai",
                total_score=85.0,
                popularity_score=80.0,
                quality_score=90.0,
                security_score=85.0,
                compatibility_score=80.0,
                discovered_at=datetime.now(),
                title_ja=None,  # 未翻訳
                description_ja=None,  # 未翻訳
            )

            # イベントリスナーを手動で呼び出し
            auto_translate_on_update(None, None, discovery)

            # 翻訳されているか確認
            assert discovery.title_ja is not None
            assert discovery.title_ja == "[日本語] Updated Technology"
            assert discovery.description_ja is not None
            assert discovery.description_ja == "[日本語] Updated description"


class TestTranslationService:
    """TranslationServiceのテスト"""

    @pytest.mark.asyncio
    async def test_translate_title_with_cache(self):
        """
        タイトル翻訳とキャッシュ機能のテスト
        """
        # 環境変数モック
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            translator = TranslationService()

            # OpenAI APIモック
            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[0].message.content = "Claude Codeの新機能"

            with patch.object(
                translator.client.chat.completions,
                "create",
                return_value=mock_response,
            ):
                # 1回目: API呼び出し
                result1 = await translator.translate_title("New Claude Code Feature")
                assert result1 == "Claude Codeの新機能"

                # 2回目: キャッシュヒット
                result2 = await translator.translate_title("New Claude Code Feature")
                assert result2 == "Claude Codeの新機能"

                # API呼び出しは1回のみ
                assert (
                    translator.client.chat.completions.create.call_count == 1
                ), "キャッシュが機能していません"

    @pytest.mark.asyncio
    async def test_translate_description(self):
        """
        説明文翻訳のテスト
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            translator = TranslationService()

            # OpenAI APIモック
            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[
                0
            ].message.content = "Claude Codeの新しい機能により、開発効率が向上します。"

            with patch.object(
                translator.client.chat.completions,
                "create",
                return_value=mock_response,
            ):
                result = await translator.translate_description(
                    "New Claude Code features improve development efficiency."
                )
                assert "Claude Code" in result
                assert "開発効率" in result

    @pytest.mark.asyncio
    async def test_error_fallback(self):
        """
        APIエラー時のフォールバック動作テスト
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            translator = TranslationService()

            # API呼び出しエラーをシミュレート
            with patch.object(
                translator.client.chat.completions,
                "create",
                side_effect=Exception("API Error"),
            ):
                # エラー時はフォールバック値を返す
                result = await translator.translate_title("Test Title")
                assert "[要翻訳]" in result
                assert "Test Title" in result


if __name__ == "__main__":
    # テスト実行
    pytest.main([__file__, "-v"])
