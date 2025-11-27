#!/usr/bin/env python3
"""
Phase 5 自動要約機能の動作確認テスト

新規レコード挿入時・更新時に自動要約が動作するかテスト
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tech_auto_adopter.web.database import AsyncSessionLocal
from src.tech_auto_adopter.web.models_db import Discovery

# Phase 4-5: 自動翻訳・要約イベントリスナーをインポート（セットアップを実行）
from src.tech_auto_adopter.web import translation_listeners  # noqa: F401


async def test_auto_summarization_on_insert():
    """新規レコード挿入時の自動要約テスト"""
    print("=" * 70)
    print("Phase 5 自動要約機能（挿入時） - 動作確認テスト")
    print("=" * 70)
    print()

    # テストデータ作成
    test_discovery = Discovery(
        id="phase5_test_insert_001",
        title="Advanced AI-Powered Code Review System with Multi-Model Analysis",
        description="This revolutionary system integrates multiple AI models (GPT-4, Claude, Gemini) to provide comprehensive code review feedback. It analyzes code quality, security vulnerabilities, performance bottlenecks, and architectural patterns. The system uses parallel processing to achieve high throughput and provides actionable recommendations with detailed explanations.",
        url="https://example.com/test-ai-review",
        source="test",
        category="ai",
        total_score=95.0,
        popularity_score=92.0,
        quality_score=98.0,
        security_score=96.0,
        compatibility_score=94.0,
        discovered_at=datetime.now(),
    )

    print("✅ テストデータ作成完了")
    print(f"   タイトル: {test_discovery.title}")
    print(f"   説明文: {test_discovery.description[:100]}...")
    print()

    async with AsyncSessionLocal() as session:
        try:
            # 既存レコードを削除（再実行可能にする）
            existing = await session.get(Discovery, "phase5_test_insert_001")
            if existing:
                await session.delete(existing)
                await session.commit()
                print("⚠️  既存のテストレコードを削除しました")
                print()

            session.add(test_discovery)
            await session.commit()
            await session.refresh(test_discovery)

            print("=" * 70)
            print("Phase 5 自動翻訳＋要約結果（挿入時）")
            print("=" * 70)
            print()

            # 翻訳結果確認
            print(f"✅ title_ja: {test_discovery.title_ja}")
            print()

            if test_discovery.description_ja:
                print(f"✅ description_ja: {test_discovery.description_ja[:150]}...")
                print()
            else:
                print("⚠️  description_ja: 未翻訳")
                print()

            # Phase 5: 要約結果確認
            if test_discovery.description_summary_ja:
                print(f"🎉 description_summary_ja: {test_discovery.description_summary_ja}")
                print(f"   要約長: {len(test_discovery.description_summary_ja)}文字")
                print()
            else:
                print("❌ description_summary_ja: 未生成")
                print()

            print(f"✅ translated_at: {test_discovery.translated_at}")
            print()

            # 結果判定
            print("=" * 70)
            print("テスト結果（挿入時）")
            print("=" * 70)
            print()

            if (
                test_discovery.title_ja
                and test_discovery.description_ja
                and test_discovery.description_summary_ja
            ):
                print("🎉 Phase 5自動要約機能（挿入時）: 正常動作確認！")
                print()
                print("📊 生成品質チェック:")
                print(f"   - title_ja長さ: {len(test_discovery.title_ja)}文字")
                print(f"   - description_ja長さ: {len(test_discovery.description_ja)}文字")
                print(
                    f"   - description_summary_ja長さ: {len(test_discovery.description_summary_ja)}文字"
                )
                print(f"   - 翻訳時刻: {test_discovery.translated_at}")
                print()
                return True
            else:
                print("❌ Phase 5機能が完全に動作していません")
                print()
                print("詳細:")
                print(f"   - title_ja: {'✅' if test_discovery.title_ja else '❌'}")
                print(
                    f"   - description_ja: {'✅' if test_discovery.description_ja else '❌'}"
                )
                print(
                    f"   - description_summary_ja: {'✅' if test_discovery.description_summary_ja else '❌'}"
                )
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


async def test_auto_summarization_on_update():
    """レコード更新時の自動要約テスト"""
    print("\n")
    print("=" * 70)
    print("Phase 5 自動要約機能（更新時） - 動作確認テスト")
    print("=" * 70)
    print()

    async with AsyncSessionLocal() as session:
        try:
            # 既存レコードを取得
            existing = await session.get(Discovery, "phase5_test_insert_001")
            if not existing:
                print("⚠️  テストレコードが存在しません")
                return False

            # description_summary_jaをクリアして更新
            print("🔄 要約をクリアして再生成をトリガー...")
            existing.description_summary_ja = None
            await session.commit()
            await session.refresh(existing)

            print("=" * 70)
            print("Phase 5 自動要約結果（更新時）")
            print("=" * 70)
            print()

            if existing.description_summary_ja:
                print(f"🎉 description_summary_ja: {existing.description_summary_ja}")
                print(f"   要約長: {len(existing.description_summary_ja)}文字")
                print()
                print("✅ Phase 5自動要約機能（更新時）: 正常動作確認！")
                return True
            else:
                print("❌ description_summary_ja: 未生成")
                print()
                print("⚠️  更新時の自動要約が動作していません")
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
    print("\n")
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "Phase 5 自動要約機能テスト" + " " * 25 + "║")
    print("╚" + "═" * 68 + "╝")
    print()

    # テスト1: 新規挿入時の自動要約
    result1 = await test_auto_summarization_on_insert()

    # テスト2: 更新時の自動要約
    result2 = await test_auto_summarization_on_update()

    # 最終結果
    print("\n")
    print("=" * 70)
    print("Phase 5 テスト総合結果")
    print("=" * 70)
    print()

    if result1 and result2:
        print("🎉🎉🎉 Phase 5完全成功！すべてのテストに合格しました 🎉🎉🎉")
        print()
        print("✅ 挿入時の自動要約: 正常動作")
        print("✅ 更新時の自動要約: 正常動作")
        print()
        print("📌 Phase 5機能まとめ:")
        print("   1. 新規レコード挿入時に自動的に要約を生成")
        print("   2. レコード更新時に要約を再生成")
        print("   3. Phase 4の翻訳機能と完全統合")
        print()
        sys.exit(0)
    else:
        print("❌ 一部のテストが失敗しました")
        print()
        print(f"   - 挿入時の自動要約: {'✅' if result1 else '❌'}")
        print(f"   - 更新時の自動要約: {'✅' if result2 else '❌'}")
        print()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
