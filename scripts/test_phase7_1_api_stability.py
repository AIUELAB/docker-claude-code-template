#!/usr/bin/env python3
"""
Phase 7.1 動作確認テストスクリプト: YouTube Monitor API安定化

Phase 7.1で実装した以下の機能をテスト:
1. Quota管理機能（ロード/保存/追跡）
2. エクスポネンシャルバックオフ付きリトライメカニズム
3. エラーハンドリング改善

使用方法:
    python3 scripts/test_phase7_1_api_stability.py
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
import json

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tech_auto_adopter.discovery.youtube_monitor import YouTubeMonitor


class Phase7_1_Tester:
    """Phase 7.1機能テスター"""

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

    async def test_1_quota_initialization(self):
        """Test 1: Quota管理の初期化"""
        self.test_header("Test 1: Quota管理の初期化")

        try:
            monitor = YouTubeMonitor(self.project_root)

            # Quota関連の属性が存在するか
            assert hasattr(monitor, "quota_used_today"), "quota_used_today属性が存在しません"
            assert hasattr(monitor, "quota_limit"), "quota_limit属性が存在しません"
            assert hasattr(monitor, "quota_warning_threshold"), "quota_warning_threshold属性が存在しません"

            # デフォルト値チェック
            assert monitor.quota_limit == 10000, f"quota_limitが不正: {monitor.quota_limit}"
            assert monitor.quota_warning_threshold == 0.95, f"quota_warning_thresholdが不正: {monitor.quota_warning_threshold}"

            self.test_result(
                "Quota管理初期化",
                True,
                f"quota_used_today={monitor.quota_used_today}, quota_limit={monitor.quota_limit}"
            )
            return True

        except Exception as e:
            self.test_result("Quota管理初期化", False, str(e))
            return False

    async def test_2_quota_persistence(self):
        """Test 2: Quota状態の永続化"""
        self.test_header("Test 2: Quota状態の永続化")

        try:
            monitor = YouTubeMonitor(self.project_root)

            # テスト用のQuota使用量を設定
            monitor.quota_used_today = 1000
            monitor._save_quota_state()

            # 保存されたファイルを確認
            quota_file = self.project_root / ".tech_cache" / "youtube_quota.json"
            assert quota_file.exists(), "Quotaファイルが作成されていません"

            with open(quota_file, "r") as f:
                quota_data = json.load(f)

            assert quota_data["used"] == 1000, f"保存されたQuota使用量が不正: {quota_data['used']}"
            assert quota_data["date"] == datetime.now().date().isoformat(), "保存された日付が不正"

            # 新しいインスタンスでロード
            monitor2 = YouTubeMonitor(self.project_root)
            assert monitor2.quota_used_today == 1000, f"Quotaのロードに失敗: {monitor2.quota_used_today}"

            # クリーンアップ
            monitor.quota_used_today = 0
            monitor._save_quota_state()

            self.test_result("Quota永続化", True, "保存→ロードが正常に動作")
            return True

        except Exception as e:
            self.test_result("Quota永続化", False, str(e))
            return False

    async def test_3_quota_tracking(self):
        """Test 3: Quota使用量の追跡"""
        self.test_header("Test 3: Quota使用量の追跡")

        try:
            monitor = YouTubeMonitor(self.project_root)
            initial_quota = monitor.quota_used_today

            # search操作をシミュレート（コスト: 100）
            monitor._track_quota_usage("search", count=1)
            assert monitor.quota_used_today == initial_quota + 100, "search操作のQuota追跡が不正"

            # videos操作をシミュレート（コスト: 1）
            monitor._track_quota_usage("videos", count=1)
            assert monitor.quota_used_today == initial_quota + 101, "videos操作のQuota追跡が不正"

            # クリーンアップ
            monitor.quota_used_today = 0
            monitor._save_quota_state()

            self.test_result(
                "Quota追跡",
                True,
                "search(+100), videos(+1)が正常に追跡された"
            )
            return True

        except Exception as e:
            self.test_result("Quota追跡", False, str(e))
            return False

    async def test_4_quota_available_check(self):
        """Test 4: Quota可用性チェック"""
        self.test_header("Test 4: Quota可用性チェック")

        try:
            monitor = YouTubeMonitor(self.project_root)

            # 十分なQuotaがある場合
            monitor.quota_used_today = 0
            assert monitor._check_quota_available("search"), "Quota可用性チェックが失敗（十分なQuota有り）"

            # Quotaが不足している場合
            monitor.quota_used_today = 9950  # 残り50
            assert not monitor._check_quota_available("search"), "Quota可用性チェックが失敗（Quota不足）"

            # クリーンアップ
            monitor.quota_used_today = 0
            monitor._save_quota_state()

            self.test_result(
                "Quota可用性チェック",
                True,
                "十分な場合はTrue、不足時はFalseを返す"
            )
            return True

        except Exception as e:
            self.test_result("Quota可用性チェック", False, str(e))
            return False

    async def test_5_retry_mechanism_exists(self):
        """Test 5: リトライメカニズムの存在確認"""
        self.test_header("Test 5: リトライメカニズムの存在確認")

        try:
            monitor = YouTubeMonitor(self.project_root)

            # _fetch_with_retryメソッドが存在するか
            assert hasattr(monitor, "_fetch_with_retry"), "_fetch_with_retryメソッドが存在しません"

            # メソッドが呼び出し可能か
            assert callable(monitor._fetch_with_retry), "_fetch_with_retryが呼び出し可能ではありません"

            self.test_result(
                "リトライメカニズム",
                True,
                "_fetch_with_retryメソッドが正常に定義されている"
            )
            return True

        except Exception as e:
            self.test_result("リトライメカニズム", False, str(e))
            return False

    async def test_6_light_channel_check(self):
        """Test 6: 軽量チャンネルチェック（実際のAPI呼び出し）"""
        self.test_header("Test 6: 軽量チャンネルチェック")

        try:
            monitor = YouTubeMonitor(self.project_root)

            if monitor.youtube is None:
                self.test_result(
                    "チャンネルチェック",
                    False,
                    "YouTube API Key未設定のためスキップ"
                )
                return False

            # 軽量テスト: 過去1時間の動画のみチェック
            print("⏳ YouTube APIを使用してチャンネルをチェック中...")
            discoveries = await monitor.check_all_channels(hours_back=1)

            print(f"📊 発見された動画数: {len(discoveries)}")
            print(f"📊 Quota使用量: {monitor.quota_used_today}/{monitor.quota_limit}")

            # キャッシュファイルの確認
            cache_file = self.project_root / ".tech_cache" / "youtube_discoveries.jsonl"
            if cache_file.exists():
                print(f"✅ キャッシュファイル作成: {cache_file}")

            self.test_result(
                "チャンネルチェック",
                True,
                f"{len(discoveries)}件の動画を発見、Quota使用量: {monitor.quota_used_today}"
            )
            return True

        except Exception as e:
            self.test_result("チャンネルチェック", False, str(e))
            return False

    def print_summary(self):
        """テスト結果サマリー表示"""
        print("\n" + "=" * 70)
        print("Phase 7.1 テスト結果サマリー")
        print("=" * 70)
        print()

        total_tests = self.passed_tests + self.failed_tests
        success_rate = (self.passed_tests / total_tests * 100) if total_tests > 0 else 0

        print(f"📊 実行テスト数: {total_tests}")
        print(f"✅ 合格: {self.passed_tests}")
        print(f"❌ 失敗: {self.failed_tests}")
        print(f"📈 成功率: {success_rate:.1f}%")
        print()

        if self.failed_tests == 0:
            print("🎉 Phase 7.1: すべてのテストが合格しました！")
        else:
            print("⚠️  一部のテストに失敗がありました。上記のエラーメッセージを確認してください。")
        print()


async def main():
    """メイン処理"""
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "Phase 7.1 動作確認テスト" + " " * 27 + "║")
    print("╚" + "═" * 68 + "╝")
    print()

    tester = Phase7_1_Tester()

    # テストを順次実行
    await tester.test_1_quota_initialization()
    await tester.test_2_quota_persistence()
    await tester.test_3_quota_tracking()
    await tester.test_4_quota_available_check()
    await tester.test_5_retry_mechanism_exists()
    await tester.test_6_light_channel_check()

    # 結果サマリー
    tester.print_summary()

    # 終了コード
    sys.exit(0 if tester.failed_tests == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
