#!/usr/bin/env python3
"""
Phase 4 自動翻訳機能の動作確認テスト

新規レコード挿入時に自動翻訳が動作するかテスト
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tech_auto_adopter.web.database import AsyncSessionLocal
from src.tech_auto_adopter.web.models_db import Discovery

# Phase 4: 自動翻訳イベントリスナーをインポート（セットアップを実行）
from src.tech_auto_adopter.web import translation_listeners  # noqa: F401


async def test_auto_translation():
    """自動翻訳機能のテスト"""
    print("=" * 70)
    print("Phase 4 自動翻訳機能 - 動作確認テスト")
    print("=" * 70)
    print()

    # テストデータ作成
    test_discovery = Discovery(
        id="phase4_test_001",
        title="New Claude Code MCP Server for Advanced Development",
        description="This is a revolutionary new MCP server that integrates Claude Code with advanced development tools, enabling seamless AI-assisted coding workflows.",
        url="https://example.com/test-mcp",
        source="test",
        category="ai",
        total_score=92.5,
        popularity_score=90.0,
        quality_score=95.0,
        security_score=93.0,
        compatibility_score=92.0,
        discovered_at=datetime.now(),
    )

    print("✅ テストデータ作成完了")
    print(f"   タイトル: {test_discovery.title}")
    print(f"   説明文: {test_discovery.description[:100]}...")
    print()

    # データベースに挿入（自動翻訳がトリガーされる）
    async with AsyncSessionLocal() as session:
        try:
            # 既存レコードを削除（再実行可能にする）
            existing = await session.get(Discovery, "phase4_test_001")
            if existing:
                await session.delete(existing)
                await session.commit()
                print("⚠️  既存のテストレコードを削除しました")
                print()

            session.add(test_discovery)
            await session.commit()
            await session.refresh(test_discovery)

            print("=" * 70)
            print("自動翻訳結果")
            print("=" * 70)
            print()
            print(f"✅ title_ja: {test_discovery.title_ja}")
            print()
            if test_discovery.description_ja:
                print(
                    f"✅ description_ja: {test_discovery.description_ja[:150]}..."
                )
            else:
                print("⚠️  description_ja: 未翻訳")
            print()
            print(f"✅ translated_at: {test_discovery.translated_at}")
            print()

            # 結果判定
            print("=" * 70)
            print("テスト結果")
            print("=" * 70)
            print()

            if test_discovery.title_ja and "[要翻訳]" not in test_discovery.title_ja:
                print("🎉 Phase 4自動翻訳機能: 正常動作確認！")
                print()
                print("📊 翻訳品質チェック:")
                print(f"   - title_ja長さ: {len(test_discovery.title_ja)}文字")
                if test_discovery.description_ja:
                    print(
                        f"   - description_ja長さ: {len(test_discovery.description_ja)}文字"
                    )
                print(f"   - 翻訳時刻: {test_discovery.translated_at}")
                print()
                return True

            elif test_discovery.title_ja and "[要翻訳]" in test_discovery.title_ja:
                print("⚠️  フォールバック動作確認（OpenAI APIエラー？）")
                print()
                print("詳細:")
                print("   - イベントリスナーは正常に動作")
                print("   - OpenAI API呼び出しに失敗")
                print("   - フォールバック値が正しく設定されている")
                print()
                print("推奨対応:")
                print("   - OPENAI_API_KEY環境変数を確認")
                print("   - .env.mcpファイルにAPIキーが設定されているか確認")
                print()
                return False

            else:
                print("❌ 自動翻訳が動作していません")
                print()
                print("考えられる原因:")
                print("   - translation_listenersがインポートされていない")
                print("   - イベントリスナーが登録されていない")
                print("   - app.pyのstartup_eventが実行されていない")
                print()
                return False

        except Exception as e:
            print("=" * 70)
            print("❌ エラー発生")
            print("=" * 70)
            print()
            print(f"エラー詳細: {e}")
            print()
            import traceback

            traceback.print_exc()
            return False


async def main():
    """メイン処理"""
    result = await test_auto_translation()
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    asyncio.run(main())
