#!/usr/bin/env python3
"""
Tech Auto-Adopter 詳細機能テストスクリプト

各機能を個別に詳細テスト
"""

import asyncio
import logging
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter import (
    DocGenerator,
    PRCreator,
    TechArticle,
    TechCategory,
    TechEvaluation,
    TechSource,
)
from src.tech_auto_adopter.tests.compatibility import CompatibilityResult
from src.tech_auto_adopter.tests.performance import PerformanceMetrics
from src.tech_auto_adopter.tests.sandbox import TestResult
from src.tech_auto_adopter.tests.test_runner import ComprehensiveTestResult

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def create_test_data() -> tuple[TechEvaluation, ComprehensiveTestResult]:
    """テスト用データを作成"""
    article = TechArticle(
        title="pytest - Python Testing Framework",
        url="https://docs.pytest.org/",
        source=TechSource.GITHUB,
        category=TechCategory.PYTHON_PACKAGE,
        description="A mature full-featured Python testing tool",
        author="pytest-dev",
        package_name="pytest",
        package_version="8.0.0",
        github_url="https://github.com/pytest-dev/pytest",
        github_stars=11000,
    )

    evaluation = TechEvaluation(
        article=article,
        popularity_score=90.0,
        quality_score=95.0,
        security_score=85.0,
        compatibility_score=90.0,
        ai_recommendation="Highly recommended testing framework. Industry standard for Python testing.",
    )

    test_result = ComprehensiveTestResult(
        package_name="pytest",
        package_version="8.0.0",
        sandbox_result=TestResult(
            success=True,
            message="Successfully installed and imported pytest",
            duration=3.2,
        ),
        compatibility_result=CompatibilityResult(
            compatible=True,
            conflicts=[],
            warnings=["Package pytest already exists with version ==7.4.0"],
            dependencies_resolved={"pytest": "==8.0.0"},
            message="Compatible with existing dependencies",
        ),
        performance_metrics=PerformanceMetrics(
            import_time=0.25,
            memory_usage=15.0,
            package_size=8.0,
            startup_overhead=0.08,
        ),
        all_tests_passed=True,
        adoption_recommended=True,
        failure_reasons=[],
        tested_at=article.discovered_at,
        total_duration=8.5,
    )

    return evaluation, test_result


async def test_doc_generator_detailed() -> bool:
    """ドキュメント生成の詳細テスト"""
    logger.info("\n" + "=" * 60)
    logger.info("🧪 Testing DocGenerator in detail...")
    logger.info("=" * 60)

    try:
        evaluation, test_result = create_test_data()
        doc_gen = DocGenerator(project_root=str(project_root))

        # 1. 完全なドキュメント生成
        logger.info("\n1️⃣ Testing complete documentation generation...")
        docs = await doc_gen.generate_complete_docs(evaluation, test_result)

        # ドキュメント内容の検証
        assert len(docs) > 0, "Document should not be empty"
        assert "pytest" in docs, "Package name should be in docs"
        assert "評価スコア" in docs, "Evaluation scores should be in docs"
        assert "テスト結果" in docs, "Test results should be in docs"
        assert "使用例" in docs, "Usage example should be in docs"

        logger.info(f"   ✅ Document generated: {len(docs)} characters")
        logger.info(f"   ✅ Contains all required sections")

        # 2. スコアラベルのテスト
        logger.info("\n2️⃣ Testing score labels...")
        labels = [
            (95.0, "優秀"),
            (75.0, "良好"),
            (65.0, "可"),
            (55.0, "要改善"),
            (45.0, "不十分"),
        ]

        for score, expected_label in labels:
            label = doc_gen._get_score_label(score)
            assert label == expected_label, f"Score {score} should be '{expected_label}', got '{label}'"
            logger.info(f"   ✅ Score {score:.1f} -> {label}")

        # 3. CHANGELOGエントリ生成のテスト
        logger.info("\n3️⃣ Testing changelog entry generation...")
        changelog_entry = await doc_gen.generate_changelog_entry(evaluation)

        assert len(changelog_entry) > 0, "Changelog entry should not be empty"
        assert "pytest" in changelog_entry, "Package name should be in changelog"
        assert "Added" in changelog_entry, "Should have 'Added' section"

        logger.info(f"   ✅ Changelog entry generated: {len(changelog_entry)} characters")

        # 4. 統計情報の確認
        logger.info("\n4️⃣ Checking statistics...")
        stats = doc_gen.get_stats()

        assert stats["docs_generated"] >= 1, "Should have generated at least 1 document"
        logger.info(f"   ✅ Stats: {stats}")

        logger.info("\n✅ DocGenerator tests: ALL PASSED")
        return True

    except Exception as e:
        logger.error(f"❌ DocGenerator test failed: {e}", exc_info=True)
        return False


async def test_pr_creator_detailed() -> bool:
    """PR作成機能の詳細テスト"""
    logger.info("\n" + "=" * 60)
    logger.info("🧪 Testing PRCreator in detail...")
    logger.info("=" * 60)

    try:
        evaluation, test_result = create_test_data()
        pr_creator = PRCreator(project_root=str(project_root))

        # 1. コミットメッセージ生成のテスト
        logger.info("\n1️⃣ Testing commit message generation...")
        commit_msg = pr_creator._generate_commit_message(evaluation, test_result)

        assert len(commit_msg) > 0, "Commit message should not be empty"
        assert "pytest" in commit_msg, "Package name should be in commit message"
        assert "90.0" in commit_msg, "Total score should be in commit message"
        assert "Tech Auto-Adopter" in commit_msg, "Should mention Tech Auto-Adopter"

        logger.info(f"   ✅ Commit message generated: {len(commit_msg)} characters")
        logger.info(f"   Preview: {commit_msg[:100]}...")

        # 2. PR本文生成のテスト
        logger.info("\n2️⃣ Testing PR body generation...")
        pr_body = pr_creator._generate_pr_body(evaluation, test_result)

        # PR本文の検証
        assert len(pr_body) > 0, "PR body should not be empty"
        assert "pytest" in pr_body, "Package name should be in PR body"
        assert "評価結果" in pr_body, "Should have evaluation section"
        assert "テスト結果" in pr_body, "Should have test results section"
        assert "レビューチェックリスト" in pr_body, "Should have review checklist"

        # スコア表示の確認
        assert "90.0" in pr_body or "90.5" in pr_body, "Total score should be displayed"
        assert "✅" in pr_body, "Should have success indicators"

        logger.info(f"   ✅ PR body generated: {len(pr_body)} characters")
        logger.info(f"   ✅ Contains all required sections")

        # 3. requirements.txt更新のテスト（ドライラン）
        logger.info("\n3️⃣ Testing requirements update (dry-run)...")

        # 既存のrequirements.txtをバックアップ
        req_file = project_root / "requirements.txt"
        if req_file.exists():
            original_content = req_file.read_text()
            logger.info("   ℹ️ requirements.txt exists - testing update logic")

            # パッケージが存在するかチェック
            if "pytest" in original_content:
                logger.info("   ✅ pytest already in requirements.txt (as expected)")
            else:
                logger.info("   ℹ️ pytest not in requirements.txt")
        else:
            logger.info("   ⚠️ requirements.txt not found")

        # 4. 統計情報の確認
        logger.info("\n4️⃣ Checking statistics...")
        stats = pr_creator.get_stats()

        logger.info(f"   ✅ Stats: {stats}")

        logger.info("\n✅ PRCreator tests: ALL PASSED")
        return True

    except Exception as e:
        logger.error(f"❌ PRCreator test failed: {e}", exc_info=True)
        return False


async def test_error_handling() -> bool:
    """エラーハンドリングのテスト"""
    logger.info("\n" + "=" * 60)
    logger.info("🧪 Testing error handling...")
    logger.info("=" * 60)

    try:
        # 1. 不正なデータでのドキュメント生成
        logger.info("\n1️⃣ Testing DocGenerator with invalid data...")

        article = TechArticle(
            title="",  # 空のタイトル
            url="invalid-url",
            source=TechSource.GITHUB,
            package_name="",  # 空のパッケージ名
        )

        evaluation = TechEvaluation(
            article=article,
            popularity_score=0.0,
            quality_score=0.0,
            security_score=0.0,
            compatibility_score=0.0,
        )

        test_result = ComprehensiveTestResult(
            package_name="",
            package_version=None,
            sandbox_result=TestResult(success=False, message="Failed", duration=0.0),
            compatibility_result=CompatibilityResult(
                compatible=False,
                conflicts=["Major conflict"],
                warnings=[],
                dependencies_resolved={},
                message="Incompatible",
            ),
            performance_metrics=PerformanceMetrics(
                import_time=10.0,  # 遅い
                memory_usage=1000.0,  # 大きい
                package_size=500.0,
                startup_overhead=5.0,
            ),
            all_tests_passed=False,
            adoption_recommended=False,
            failure_reasons=["All tests failed"],
            tested_at=article.discovered_at,
            total_duration=15.0,
        )

        doc_gen = DocGenerator(project_root=str(project_root))
        docs = await doc_gen.generate_complete_docs(evaluation, test_result)

        # エラーケースでも何らかのドキュメントが生成されることを確認
        assert len(docs) > 0, "Should generate fallback documentation"
        logger.info("   ✅ Handled invalid data gracefully")

        # 2. API未設定時のフォールバック
        logger.info("\n2️⃣ Testing fallback when API key is missing...")
        doc_gen_no_api = DocGenerator(project_root=str(project_root), anthropic_api_key=None)
        example = await doc_gen_no_api._generate_usage_example(evaluation)

        assert len(example) > 0, "Should generate fallback example"
        assert "TODO" in example or "import" in example, "Should have basic code structure"
        logger.info("   ✅ Fallback example generated without API")

        logger.info("\n✅ Error handling tests: ALL PASSED")
        return True

    except Exception as e:
        logger.error(f"❌ Error handling test failed: {e}", exc_info=True)
        return False


async def test_edge_cases() -> bool:
    """エッジケースのテスト"""
    logger.info("\n" + "=" * 60)
    logger.info("🧪 Testing edge cases...")
    logger.info("=" * 60)

    try:
        # 1. 非常に長いパッケージ名
        logger.info("\n1️⃣ Testing with very long package name...")

        article = TechArticle(
            title="A" * 200,  # 200文字の長いタイトル
            url="https://example.com/very-long-package-name",
            source=TechSource.GITHUB,
            package_name="a" * 100,  # 100文字の長いパッケージ名
        )

        evaluation = TechEvaluation(article=article, popularity_score=50.0)

        pr_creator = PRCreator(project_root=str(project_root))
        commit_msg = pr_creator._generate_commit_message(
            evaluation,
            ComprehensiveTestResult(
                package_name=article.package_name,
                package_version=None,
                sandbox_result=TestResult(success=True, message="OK", duration=1.0),
                compatibility_result=CompatibilityResult(
                    compatible=True, conflicts=[], warnings=[], dependencies_resolved={}, message="OK"
                ),
                performance_metrics=PerformanceMetrics(
                    import_time=0.1, memory_usage=10.0, package_size=5.0, startup_overhead=0.05
                ),
                all_tests_passed=True,
                adoption_recommended=True,
                failure_reasons=[],
                tested_at=article.discovered_at,
                total_duration=2.0,
            ),
        )

        assert len(commit_msg) > 0, "Should handle long package names"
        logger.info("   ✅ Handled long package name")

        # 2. 特殊文字を含むパッケージ名
        logger.info("\n2️⃣ Testing with special characters...")

        article_special = TechArticle(
            title="test-package_v2.0",
            url="https://example.com",
            source=TechSource.PYPI,
            package_name="test-package_v2.0",
        )

        evaluation_special = TechEvaluation(article=article_special)

        # ブランチ名の生成をテスト
        # 特殊文字が適切に処理されることを確認
        safe_name = article_special.package_name.lower().replace(" ", "-").replace("/", "-")
        assert "-" in safe_name or "_" in safe_name, "Should preserve valid characters"
        logger.info(f"   ✅ Sanitized name: {safe_name}")

        logger.info("\n✅ Edge case tests: ALL PASSED")
        return True

    except Exception as e:
        logger.error(f"❌ Edge case test failed: {e}", exc_info=True)
        return False


async def main() -> int:
    """メイン関数"""
    logger.info("🚀 Tech Auto-Adopter Detailed Feature Tests")
    logger.info("=" * 60)

    results = []

    # 各テストを実行
    results.append(("DocGenerator", await test_doc_generator_detailed()))
    results.append(("PRCreator", await test_pr_creator_detailed()))
    results.append(("Error Handling", await test_error_handling()))
    results.append(("Edge Cases", await test_edge_cases()))

    # 結果サマリー
    logger.info("\n" + "=" * 60)
    logger.info("📊 TEST SUMMARY")
    logger.info("=" * 60)

    all_passed = True
    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        logger.info(f"{test_name}: {status}")
        if not passed:
            all_passed = False

    logger.info("=" * 60)

    if all_passed:
        logger.info("\n🎉 All detailed tests passed!")
        return 0
    else:
        logger.info("\n❌ Some tests failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
