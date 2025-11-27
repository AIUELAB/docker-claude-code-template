#!/usr/bin/env python3
"""
Phase 7.2 動作確認テストスクリプト: 評価アルゴリズム改善

Phase 7.2で実装した以下の機能をテスト:
1. YouTube Stats Fetcher統合
2. popularity_score計算（YouTube統計ベース）
3. Evaluator統合（metadata優先使用）

使用方法:
    python3 scripts/test_phase7_2_evaluation_algorithm.py
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tech_auto_adopter.discovery.youtube_stats import YouTubeStatsFetcher
from src.tech_auto_adopter.discovery.youtube_evaluator_integration import (
    YouTubeEvaluatorPipeline,
)
from src.tech_auto_adopter.models import TechArticle, TechCategory


class Phase7_2_Tester:
    """Phase 7.2機能テスター"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.passed_tests = 0
        self.failed_tests = 0

    def test_header(self, test_name: str):
        """テストヘッダー表示"""
        print(f"\n{'=' * 70}")
        print(f"テスト: {test_name}")
        print(f"{'=' * 70}")

    def test_result(self, test_name: str, passed: bool, message: str = ""):
        """テスト結果表示"""
        if passed:
            print(f"✅ {test_name}: 合格")
            if message:
                print(f"   {message}")
            self.passed_tests += 1
        else:
            print(f"❌ {test_name}: 失敗")
            if message:
                print(f"   エラー: {message}")
            self.failed_tests += 1

    async def test_1_stats_fetcher_initialization(self):
        """Test 1: YouTube Stats Fetcher初期化"""
        self.test_header("Test 1: YouTube Stats Fetcher初期化")

        try:
            # APIキー未設定の場合はスキップ
            import os

            api_key = os.getenv("YOUTUBE_API_KEY") or os.getenv("GOOGLE_API_KEY")
            if not api_key:
                self.test_result(
                    "Stats Fetcher初期化",
                    True,
                    "API Key未設定のためスキップ（本番では必須）",
                )
                return True

            stats_fetcher = YouTubeStatsFetcher()

            # 必要な属性の確認
            assert hasattr(stats_fetcher, "api_key"), "api_key属性が存在しません"
            assert hasattr(
                stats_fetcher, "extract_video_id_from_url"
            ), "extract_video_id_from_url属性が存在しません"
            assert hasattr(
                stats_fetcher, "calculate_popularity_score"
            ), "calculate_popularity_score属性が存在しません"

            self.test_result(
                "Stats Fetcher初期化", True, "すべての必要なメソッドが存在"
            )
            return True

        except Exception as e:
            self.test_result("Stats Fetcher初期化", False, str(e))
            return False

    async def test_2_video_id_extraction(self):
        """Test 2: 動画ID抽出"""
        self.test_header("Test 2: 動画ID抽出")

        try:
            import os

            api_key = os.getenv("YOUTUBE_API_KEY") or os.getenv("GOOGLE_API_KEY")
            stats_fetcher = YouTubeStatsFetcher(api_key)

            # パターン1: https://www.youtube.com/watch?v=VIDEO_ID
            url1 = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            video_id1 = stats_fetcher.extract_video_id_from_url(url1)
            assert (
                video_id1 == "dQw4w9WgXcQ"
            ), f"動画ID抽出失敗: {video_id1} != dQw4w9WgXcQ"

            # パターン2: https://youtu.be/VIDEO_ID
            url2 = "https://youtu.be/dQw4w9WgXcQ"
            video_id2 = stats_fetcher.extract_video_id_from_url(url2)
            assert (
                video_id2 == "dQw4w9WgXcQ"
            ), f"動画ID抽出失敗: {video_id2} != dQw4w9WgXcQ"

            self.test_result(
                "動画ID抽出", True, "両方のURLパターンから正常に抽出"
            )
            return True

        except Exception as e:
            self.test_result("動画ID抽出", False, str(e))
            return False

    async def test_3_popularity_score_calculation(self):
        """Test 3: popularity_score計算ロジック"""
        self.test_header("Test 3: popularity_score計算ロジック")

        try:
            import os

            api_key = os.getenv("YOUTUBE_API_KEY") or os.getenv("GOOGLE_API_KEY")
            stats_fetcher = YouTubeStatsFetcher(api_key)

            # テストケース1: 高人気動画（100万再生、5000いいね、500コメント）
            score1 = stats_fetcher.calculate_popularity_score(
                view_count=1000000,
                like_count=5000,
                comment_count=500,
                days_since_published=7,
            )
            assert 60 <= score1 <= 85, f"高人気動画のスコアが不正: {score1}"

            # テストケース2: 中程度（10万再生、500いいね、50コメント）
            score2 = stats_fetcher.calculate_popularity_score(
                view_count=100000,
                like_count=500,
                comment_count=50,
                days_since_published=7,
            )
            assert 40 <= score2 <= 70, f"中程度動画のスコアが不正: {score2}"

            # テストケース3: 低人気（1000再生、10いいね、1コメント）
            score3 = stats_fetcher.calculate_popularity_score(
                view_count=1000, like_count=10, comment_count=1, days_since_published=7
            )
            assert 0 <= score3 <= 40, f"低人気動画のスコアが不正: {score3}"

            self.test_result(
                "popularity_score計算",
                True,
                f"高: {score1:.1f}, 中: {score2:.1f}, 低: {score3:.1f}",
            )
            return True

        except Exception as e:
            self.test_result("popularity_score計算", False, str(e))
            return False

    async def test_4_evaluator_pipeline_integration(self):
        """Test 4: Evaluator Pipeline統合"""
        self.test_header("Test 4: Evaluator Pipeline統合")

        try:
            pipeline = YouTubeEvaluatorPipeline(self.project_root)

            # 属性確認
            assert hasattr(pipeline, "monitor"), "monitor属性が存在しません"
            assert hasattr(
                pipeline, "stats_fetcher"
            ), "stats_fetcher属性が存在しません"
            assert hasattr(pipeline, "evaluator"), "evaluator属性が存在しません"

            # メソッド確認
            assert hasattr(
                pipeline, "_enrich_with_youtube_stats"
            ), "_enrich_with_youtube_stats属性が存在しません"

            self.test_result(
                "Pipeline統合", True, "YouTube Stats Fetcherが正常に統合されている"
            )
            return True

        except Exception as e:
            self.test_result("Pipeline統合", False, str(e))
            return False

    async def test_5_metadata_enrichment(self):
        """Test 5: metadataエンリッチメント"""
        self.test_header("Test 5: metadataエンリッチメント")

        try:
            pipeline = YouTubeEvaluatorPipeline(self.project_root)

            # テスト用TechArticle作成
            test_article = TechArticle(
                title="Test YouTube Video",
                url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                description="Test video for metadata enrichment",
                category=TechCategory.TUTORIAL,
                source="YouTube",
                discovered_at=datetime.now(),
            )

            # エンリッチメント実行
            await pipeline._enrich_with_youtube_stats([test_article])

            # metadata確認
            assert (
                "popularity_score" in test_article.metadata
            ), "popularity_scoreがmetadataに追加されていません"

            popularity_score = test_article.metadata["popularity_score"]
            assert (
                0.0 <= popularity_score <= 100.0
            ), f"popularity_scoreの範囲が不正: {popularity_score}"

            # YouTube Stats APIが利用可能な場合のみ、youtube_statsを確認
            if test_article.metadata.get("youtube_stats"):
                self.test_result(
                    "metadataエンリッチメント",
                    True,
                    f"popularity_score={popularity_score:.1f}, youtube_stats存在",
                )
            else:
                self.test_result(
                    "metadataエンリッチメント",
                    True,
                    f"popularity_score={popularity_score:.1f} (APIキー未設定/Quota超過の可能性)",
                )

            return True

        except Exception as e:
            self.test_result("metadataエンリッチメント", False, str(e))
            return False

    async def test_6_evaluator_uses_metadata(self):
        """Test 6: Evaluatorがmetadata["popularity_score"]を優先使用"""
        self.test_header("Test 6: Evaluatorがmetadata優先使用")

        try:
            from src.tech_auto_adopter.evaluator import TechEvaluator

            evaluator = TechEvaluator(self.project_root)

            # テスト用TechArticle作成（metadata["popularity_score"]を設定）
            test_article = TechArticle(
                title="Test Article with Metadata Score",
                url="https://www.youtube.com/watch?v=test123",
                description="Test article for evaluator metadata priority",
                category=TechCategory.TUTORIAL,
                source="YouTube",
                discovered_at=datetime.now(),
                github_stars=1000,  # これは無視されるべき
                likes=500,  # これも無視されるべき
            )

            # metadata["popularity_score"]を明示的に設定
            test_article.metadata["popularity_score"] = 85.0

            # popularity_scoreを計算
            calculated_score = evaluator._calculate_popularity_score(test_article)

            # metadataのスコアが優先使用されるべき
            assert (
                calculated_score == 85.0
            ), f"metadata優先使用が機能していません: {calculated_score} != 85.0"

            self.test_result(
                "Evaluator metadata優先使用",
                True,
                f"metadata[popularity_score]={calculated_score:.1f}（GitHubスター/likesを無視）",
            )
            return True

        except Exception as e:
            self.test_result("Evaluator metadata優先使用", False, str(e))
            return False

    def print_summary(self):
        """テスト結果サマリー表示"""
        print("\n" + "=" * 70)
        print("Phase 7.2 テスト結果サマリー")
        print("=" * 70)
        print()

        total_tests = self.passed_tests + self.failed_tests
        success_rate = (
            (self.passed_tests / total_tests * 100) if total_tests > 0 else 0
        )

        print(f"📊 実行テスト数: {total_tests}")
        print(f"✅ 合格: {self.passed_tests}")
        print(f"❌ 失敗: {self.failed_tests}")
        print(f"📈 成功率: {success_rate:.1f}%")
        print()

        if self.failed_tests == 0:
            print("🎉 Phase 7.2: すべてのテストが合格しました！")
        else:
            print(
                "⚠️  一部のテストに失敗がありました。上記のエラーメッセージを確認してください。"
            )
        print()


async def main():
    """メイン処理"""
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "Phase 7.2 動作確認テスト" + " " * 27 + "║")
    print("╚" + "═" * 68 + "╝")
    print()

    tester = Phase7_2_Tester()

    # テストを順次実行
    await tester.test_1_stats_fetcher_initialization()
    await tester.test_2_video_id_extraction()
    await tester.test_3_popularity_score_calculation()
    await tester.test_4_evaluator_pipeline_integration()
    await tester.test_5_metadata_enrichment()
    await tester.test_6_evaluator_uses_metadata()

    # 結果サマリー
    tester.print_summary()

    # 終了コード
    sys.exit(0 if tester.failed_tests == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
