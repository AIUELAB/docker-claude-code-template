#!/usr/bin/env python3
"""
テストランナー - 全テストを統合実行
"""

import logging
from dataclasses import dataclass
from datetime import datetime

from ..models import TechArticle, TechEvaluation
from .compatibility import CompatibilityChecker, CompatibilityResult
from .performance import PerformanceMetrics, PerformanceTester
from .sandbox import SandboxTester, TestResult

logger = logging.getLogger(__name__)


@dataclass
class ComprehensiveTestResult:
    """包括的テスト結果"""

    package_name: str
    package_version: str | None

    # 各テスト結果
    sandbox_result: TestResult
    compatibility_result: CompatibilityResult
    performance_metrics: PerformanceMetrics

    # 総合判定
    all_tests_passed: bool
    adoption_recommended: bool
    failure_reasons: list[str]

    # メタ情報
    tested_at: datetime
    total_duration: float

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            "package": {
                "name": self.package_name,
                "version": self.package_version or "latest",
            },
            "test_results": {
                "sandbox": {
                    "passed": self.sandbox_result.success,
                    "duration": self.sandbox_result.duration,
                    "message": self.sandbox_result.message,
                },
                "compatibility": {
                    "compatible": self.compatibility_result.compatible,
                    "conflicts": self.compatibility_result.conflicts,
                    "warnings": self.compatibility_result.warnings,
                },
                "performance": self.performance_metrics.to_dict(),
            },
            "summary": {
                "all_tests_passed": self.all_tests_passed,
                "adoption_recommended": self.adoption_recommended,
                "failure_reasons": self.failure_reasons,
                "total_duration": round(self.total_duration, 2),
            },
            "tested_at": self.tested_at.isoformat(),
        }


class TestRunner:
    """
    テストランナー

    全テストを統合実行して総合判定を行う
    """

    def __init__(self, project_root: str = ".") -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = project_root

        # テスターの初期化
        self.sandbox_tester = SandboxTester(project_root)
        self.compatibility_checker = CompatibilityChecker(project_root)
        self.performance_tester = PerformanceTester(project_root)

        # 統計情報
        self.stats = {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "adopted_packages": 0,
        }

    async def run_comprehensive_tests(
        self, package_name: str, package_version: str | None = None
    ) -> ComprehensiveTestResult:
        """
        包括的テストを実行

        Args:
            package_name: パッケージ名
            package_version: バージョン

        Returns:
            包括的テスト結果
        """
        logger.info(f"🧪 Running comprehensive tests: {package_name}")

        import time

        start_time = time.time()
        self.stats["total_tests"] += 1

        failure_reasons = []

        # 1. サンドボックステスト（基本的なインストール・インポート）
        logger.info("1️⃣ Running sandbox test...")
        sandbox_result = await self.sandbox_tester.test_package_installation(
            package_name, package_version
        )

        if not sandbox_result.success:
            failure_reasons.append(f"Sandbox test failed: {sandbox_result.message}")
            logger.error("❌ Sandbox test failed - aborting further tests")

            # サンドボックス失敗時は他のテストをスキップ
            return ComprehensiveTestResult(
                package_name=package_name,
                package_version=package_version,
                sandbox_result=sandbox_result,
                compatibility_result=CompatibilityResult(
                    compatible=False,
                    conflicts=[],
                    warnings=["Skipped due to sandbox failure"],
                    dependencies_resolved={},
                    message="Test skipped",
                ),
                performance_metrics=PerformanceMetrics(
                    import_time=0.0,
                    memory_usage=0.0,
                    package_size=0.0,
                    startup_overhead=0.0,
                ),
                all_tests_passed=False,
                adoption_recommended=False,
                failure_reasons=failure_reasons,
                tested_at=datetime.now(),
                total_duration=time.time() - start_time,
            )

        # 2. 互換性チェック（既存依存関係との競合）
        logger.info("2️⃣ Running compatibility check...")
        compatibility_result = await self.compatibility_checker.check_compatibility(
            package_name, package_version
        )

        if not compatibility_result.compatible:
            failure_reasons.append(
                f"Compatibility issues: {len(compatibility_result.conflicts)} conflict(s)"
            )
            logger.warning("⚠️ Compatibility issues detected")

        # 3. パフォーマンステスト（性能影響測定）
        logger.info("3️⃣ Running performance test...")
        performance_metrics = await self.performance_tester.measure_performance(
            package_name, package_version
        )

        if not performance_metrics.is_acceptable:
            failure_reasons.append("Performance metrics not acceptable")
            logger.warning("⚠️ Performance concerns detected")

        # 総合判定
        all_tests_passed = (
            sandbox_result.success
            and compatibility_result.compatible
            and performance_metrics.is_acceptable
        )

        # 導入推奨判定（多少の警告は許容）
        adoption_recommended = sandbox_result.success and compatibility_result.compatible

        if all_tests_passed:
            self.stats["passed_tests"] += 1
            logger.info("✅ All tests passed!")
        else:
            self.stats["failed_tests"] += 1
            logger.warning(f"⚠️ Some tests failed: {', '.join(failure_reasons)}")

        if adoption_recommended:
            self.stats["adopted_packages"] += 1
            logger.info("🎯 Adoption recommended")

        duration = time.time() - start_time

        return ComprehensiveTestResult(
            package_name=package_name,
            package_version=package_version,
            sandbox_result=sandbox_result,
            compatibility_result=compatibility_result,
            performance_metrics=performance_metrics,
            all_tests_passed=all_tests_passed,
            adoption_recommended=adoption_recommended,
            failure_reasons=failure_reasons,
            tested_at=datetime.now(),
            total_duration=duration,
        )

    async def run_tests_for_evaluation(self, evaluation: TechEvaluation) -> ComprehensiveTestResult:
        """
        評価結果に基づいてテストを実行

        Args:
            evaluation: 技術評価結果

        Returns:
            包括的テスト結果
        """
        article = evaluation.article

        # パッケージ名を特定
        package_name = article.package_name or self._extract_package_name(article)

        if not package_name:
            logger.error("❌ Cannot determine package name")
            raise ValueError("Package name is required for testing")

        return await self.run_comprehensive_tests(package_name, article.package_version)

    def _extract_package_name(self, article: TechArticle) -> str | None:
        """
        記事からパッケージ名を推定

        Args:
            article: 技術記事

        Returns:
            パッケージ名（推定できない場合はNone）
        """
        # GitHubリポジトリ名から推定
        min_github_url_parts = 2
        if article.github_url:
            parts = article.github_url.rstrip("/").split("/")
            if len(parts) >= min_github_url_parts:
                return parts[-1]

        # タイトルから推定（簡易版）
        # 例: "awesome-package の紹介" -> "awesome-package"
        import re

        match = re.search(r"([a-zA-Z0-9_-]+)", article.title)
        if match:
            return match.group(1)

        return None

    async def cleanup(self) -> None:
        """リソースのクリーンアップ"""
        logger.info("🧹 Cleaning up test resources...")
        await self.sandbox_tester.cleanup_docker_resources()

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return {
            **self.stats,
            "pass_rate": (
                self.stats["passed_tests"] / self.stats["total_tests"]
                if self.stats["total_tests"] > 0
                else 0.0
            ),
            "adoption_rate": (
                self.stats["adopted_packages"] / self.stats["total_tests"]
                if self.stats["total_tests"] > 0
                else 0.0
            ),
        }

    def get_all_stats(self) -> dict:
        """全テスターの統計情報を取得"""
        return {
            "runner": self.get_stats(),
            "sandbox": self.sandbox_tester.get_stats(),
            "compatibility": self.compatibility_checker.get_stats(),
            "performance": self.performance_tester.get_stats(),
        }
