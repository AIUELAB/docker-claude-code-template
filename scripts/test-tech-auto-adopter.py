#!/usr/bin/env python3
"""
Tech Auto-Adopter 統合テストスクリプト

全体のフローを確認するための統合テスト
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
    TestRunner,
    TechArticle,
    TechCategory,
    TechEvaluation,
    TechSource,
)

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def test_complete_flow() -> bool:
    """完全なフローをテスト"""
    logger.info("🧪 Starting Tech Auto-Adopter integration test...")

    try:
        # 1. テスト用の記事データを作成
        logger.info("1️⃣ Creating test article...")
        test_article = TechArticle(
            title="Test Package for Tech Auto-Adopter",
            url="https://example.com/test-package",
            source=TechSource.GITHUB,
            category=TechCategory.PYTHON_PACKAGE,
            description="A test package for Tech Auto-Adopter integration testing",
            author="test-author",
            package_name="requests",  # 既知のパッケージを使用
            package_version="2.31.0",
            github_url="https://github.com/psf/requests",
            github_stars=51000,
        )
        logger.info(f"✅ Test article created: {test_article.title}")

        # 2. 評価結果を作成
        logger.info("2️⃣ Creating test evaluation...")
        test_evaluation = TechEvaluation(
            article=test_article,
            popularity_score=85.0,
            quality_score=90.0,
            security_score=80.0,
            compatibility_score=85.0,
            ai_recommendation="Highly recommended for HTTP requests. Well-maintained and widely used.",
        )
        logger.info(f"✅ Test evaluation created: Total score = {test_evaluation.total_score:.1f}")

        # 3. テストスイート実行（実際にはスキップ - Dockerが必要）
        logger.info("3️⃣ Running test suite (skipped - requires Docker)...")
        logger.info("⚠️ Skipping actual tests in integration test mode")

        # テスト結果のモック作成
        from src.tech_auto_adopter.tests.compatibility import CompatibilityResult
        from src.tech_auto_adopter.tests.performance import PerformanceMetrics
        from src.tech_auto_adopter.tests.sandbox import TestResult
        from src.tech_auto_adopter.tests.test_runner import ComprehensiveTestResult

        test_result = ComprehensiveTestResult(
            package_name="requests",
            package_version="2.31.0",
            sandbox_result=TestResult(
                success=True,
                message="Successfully installed and imported",
                duration=2.5,
            ),
            compatibility_result=CompatibilityResult(
                compatible=True,
                conflicts=[],
                warnings=[],
                dependencies_resolved={},
                message="Compatible with existing dependencies",
            ),
            performance_metrics=PerformanceMetrics(
                import_time=0.15,
                memory_usage=12.0,
                package_size=5.0,
                startup_overhead=0.05,
            ),
            all_tests_passed=True,
            adoption_recommended=True,
            failure_reasons=[],
            tested_at=test_article.discovered_at,
            total_duration=5.0,
        )
        logger.info("✅ Test results created (mocked)")

        # 4. ドキュメント生成テスト
        logger.info("4️⃣ Testing document generation...")
        doc_generator = DocGenerator(project_root=str(project_root))
        docs = await doc_generator.generate_complete_docs(test_evaluation, test_result)
        logger.info(f"✅ Documentation generated: {len(docs)} characters")

        # 5. PR作成テスト（実際のPRは作成しない）
        logger.info("5️⃣ Testing PR creation (dry-run)...")
        pr_creator = PRCreator(project_root=str(project_root))

        # リポジトリ情報の検出をテスト
        logger.info(f"   Detected repo: {pr_creator.repo_owner}/{pr_creator.repo_name}")

        # PRメッセージ生成をテスト
        pr_body = pr_creator._generate_pr_body(test_evaluation, test_result)
        logger.info(f"✅ PR body generated: {len(pr_body)} characters")

        # 6. 統計情報の確認
        logger.info("6️⃣ Checking statistics...")
        doc_stats = doc_generator.get_stats()
        pr_stats = pr_creator.get_stats()

        logger.info(f"   DocGenerator stats: {doc_stats}")
        logger.info(f"   PRCreator stats: {pr_stats}")

        logger.info("\n" + "=" * 60)
        logger.info("✅ Integration test completed successfully!")
        logger.info("=" * 60)

        return True

    except Exception as e:
        logger.error(f"❌ Integration test failed: {e}", exc_info=True)
        return False


async def test_imports() -> bool:
    """インポートテスト"""
    logger.info("🧪 Testing imports...")

    try:
        # すべてのモジュールがインポートできることを確認
        from src.tech_auto_adopter import (
            AdoptionResult,
            ComprehensiveTestResult,
            DocGenerator,
            PRCreator,
            TechArticle,
            TechCategory,
            TechEvaluation,
            TechSource,
            TestRunner,
        )

        logger.info("✅ All imports successful")
        return True

    except ImportError as e:
        logger.error(f"❌ Import test failed: {e}")
        return False


async def main() -> int:
    """メイン関数"""
    logger.info("🚀 Tech Auto-Adopter Integration Test Suite")
    logger.info("=" * 60)

    # インポートテスト
    if not await test_imports():
        return 1

    # 完全なフローテスト
    if not await test_complete_flow():
        return 1

    logger.info("\n🎉 All tests passed!")
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
