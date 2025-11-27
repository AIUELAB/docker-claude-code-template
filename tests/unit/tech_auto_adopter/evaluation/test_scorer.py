#!/usr/bin/env python3
"""
Tech Auto-Adopter Scorer Unit Tests

スコアリングエンジンのユニットテスト
"""

import pytest

from src.tech_auto_adopter.evaluation.scorer import TechScorer


@pytest.fixture
def scorer():
    """TechScorerインスタンス"""
    return TechScorer()


class TestTechScorerInit:
    """TechScorer初期化テスト"""

    def test_init(self, scorer):
        """初期化テスト"""
        assert scorer.weights["popularity"] == 0.3
        assert scorer.weights["quality"] == 0.3
        assert scorer.weights["security"] == 0.2
        assert scorer.weights["compatibility"] == 0.2

        # 重みの合計が1.0
        total_weight = sum(scorer.weights.values())
        assert total_weight == 1.0


class TestCalculateTotalScore:
    """総合スコア算出テスト"""

    def test_calculate_total_score_perfect(self, scorer):
        """完璧なスコア（100点）"""
        tech = {
            "scores": {
                "popularity": 100.0,
                "quality": 100.0,
                "security": 100.0,
                "compatibility": 100.0,
            }
        }

        total = scorer.calculate_total_score(tech)

        assert total == 100.0

    def test_calculate_total_score_weighted(self, scorer):
        """重み付けスコア計算"""
        tech = {
            "scores": {
                "popularity": 80.0,  # 80 * 0.3 = 24
                "quality": 90.0,  # 90 * 0.3 = 27
                "security": 70.0,  # 70 * 0.2 = 14
                "compatibility": 85.0,  # 85 * 0.2 = 17
            }
        }
        # 合計: 24 + 27 + 14 + 17 = 82

        total = scorer.calculate_total_score(tech)

        assert total == 82.0

    def test_calculate_total_score_low(self, scorer):
        """低スコア"""
        tech = {
            "scores": {
                "popularity": 50.0,  # 50 * 0.3 = 15
                "quality": 50.0,  # 50 * 0.3 = 15
                "security": 50.0,  # 50 * 0.2 = 10
                "compatibility": 50.0,  # 50 * 0.2 = 10
            }
        }
        # 合計: 50

        total = scorer.calculate_total_score(tech)

        assert total == 50.0

    def test_calculate_total_score_missing_scores(self, scorer):
        """一部スコア欠損"""
        tech = {
            "scores": {
                "popularity": 80.0,
                "quality": 90.0,
                # security, compatibility なし
            }
        }
        # 80 * 0.3 + 90 * 0.3 = 51

        total = scorer.calculate_total_score(tech)

        assert total == 51.0

    def test_calculate_total_score_empty_scores(self, scorer):
        """全スコア欠損"""
        tech = {"scores": {}}

        total = scorer.calculate_total_score(tech)

        assert total == 0.0

    def test_calculate_total_score_no_scores_key(self, scorer):
        """scoresキー自体が存在しない"""
        tech = {}

        total = scorer.calculate_total_score(tech)

        assert total == 0.0


class TestEvaluatePopularity:
    """人気度スコア評価テスト"""

    def test_evaluate_popularity_very_high(self, scorer):
        """非常に高い人気（10000+ stars）"""
        score = scorer.evaluate_popularity(github_stars=15000)

        assert score == 90.0

    def test_evaluate_popularity_high(self, scorer):
        """高い人気（5000+ stars）"""
        score = scorer.evaluate_popularity(github_stars=7000)

        assert score == 80.0

    def test_evaluate_popularity_medium_high(self, scorer):
        """中〜高人気（1000+ stars）"""
        score = scorer.evaluate_popularity(github_stars=2000)

        assert score == 70.0

    def test_evaluate_popularity_medium(self, scorer):
        """中程度の人気（500+ stars）"""
        score = scorer.evaluate_popularity(github_stars=800)

        assert score == 60.0

    def test_evaluate_popularity_low(self, scorer):
        """低い人気（< 500 stars）"""
        score = scorer.evaluate_popularity(github_stars=100)

        assert score == 50.0

    def test_evaluate_popularity_zero(self, scorer):
        """人気なし（0 stars）"""
        score = scorer.evaluate_popularity(github_stars=0)

        assert score == 50.0

    def test_evaluate_popularity_boundary_10000(self, scorer):
        """境界値テスト（10000）"""
        assert scorer.evaluate_popularity(github_stars=9999) == 80.0
        assert scorer.evaluate_popularity(github_stars=10000) == 90.0

    def test_evaluate_popularity_boundary_5000(self, scorer):
        """境界値テスト（5000）"""
        assert scorer.evaluate_popularity(github_stars=4999) == 70.0
        assert scorer.evaluate_popularity(github_stars=5000) == 80.0

    def test_evaluate_popularity_boundary_1000(self, scorer):
        """境界値テスト（1000）"""
        assert scorer.evaluate_popularity(github_stars=999) == 60.0
        assert scorer.evaluate_popularity(github_stars=1000) == 70.0

    def test_evaluate_popularity_boundary_500(self, scorer):
        """境界値テスト（500）"""
        assert scorer.evaluate_popularity(github_stars=499) == 50.0
        assert scorer.evaluate_popularity(github_stars=500) == 60.0


class TestEvaluateQuality:
    """品質スコア評価テスト"""

    def test_evaluate_quality_perfect(self, scorer):
        """完璧な品質（全て有り）"""
        score = scorer.evaluate_quality(has_tests=True, has_docs=True, has_ci=True)

        assert score == 100.0

    def test_evaluate_quality_tests_and_docs(self, scorer):
        """テストとドキュメント有り"""
        score = scorer.evaluate_quality(has_tests=True, has_docs=True, has_ci=False)

        assert score == 90.0

    def test_evaluate_quality_tests_and_ci(self, scorer):
        """テストとCI有り"""
        score = scorer.evaluate_quality(has_tests=True, has_docs=False, has_ci=True)

        assert score == 80.0

    def test_evaluate_quality_docs_and_ci(self, scorer):
        """ドキュメントとCI有り"""
        score = scorer.evaluate_quality(has_tests=False, has_docs=True, has_ci=True)

        assert score == 80.0

    def test_evaluate_quality_tests_only(self, scorer):
        """テストのみ"""
        score = scorer.evaluate_quality(has_tests=True, has_docs=False, has_ci=False)

        assert score == 70.0

    def test_evaluate_quality_docs_only(self, scorer):
        """ドキュメントのみ"""
        score = scorer.evaluate_quality(has_tests=False, has_docs=True, has_ci=False)

        assert score == 70.0

    def test_evaluate_quality_ci_only(self, scorer):
        """CIのみ"""
        score = scorer.evaluate_quality(has_tests=False, has_docs=False, has_ci=True)

        assert score == 60.0

    def test_evaluate_quality_none(self, scorer):
        """何もなし"""
        score = scorer.evaluate_quality(has_tests=False, has_docs=False, has_ci=False)

        assert score == 50.0


class TestEvaluateSecurity:
    """セキュリティスコア評価テスト"""

    def test_evaluate_security_no_vulnerabilities(self, scorer):
        """脆弱性なし"""
        score = scorer.evaluate_security(vulnerability_count=0)

        assert score == 95.0

    def test_evaluate_security_few_vulnerabilities(self, scorer):
        """少ない脆弱性（1-2件）"""
        assert scorer.evaluate_security(vulnerability_count=1) == 80.0
        assert scorer.evaluate_security(vulnerability_count=2) == 80.0

    def test_evaluate_security_some_vulnerabilities(self, scorer):
        """いくつかの脆弱性（3-5件）"""
        assert scorer.evaluate_security(vulnerability_count=3) == 65.0
        assert scorer.evaluate_security(vulnerability_count=4) == 65.0
        assert scorer.evaluate_security(vulnerability_count=5) == 65.0

    def test_evaluate_security_many_vulnerabilities(self, scorer):
        """多くの脆弱性（6件以上）"""
        assert scorer.evaluate_security(vulnerability_count=6) == 40.0
        assert scorer.evaluate_security(vulnerability_count=10) == 40.0
        assert scorer.evaluate_security(vulnerability_count=100) == 40.0

    def test_evaluate_security_boundary_3(self, scorer):
        """境界値テスト（3件）"""
        assert scorer.evaluate_security(vulnerability_count=2) == 80.0
        assert scorer.evaluate_security(vulnerability_count=3) == 65.0

    def test_evaluate_security_boundary_6(self, scorer):
        """境界値テスト（6件）"""
        assert scorer.evaluate_security(vulnerability_count=5) == 65.0
        assert scorer.evaluate_security(vulnerability_count=6) == 40.0


class TestEvaluateCompatibility:
    """互換性スコア評価テスト"""

    def test_evaluate_compatibility_python_311(self, scorer):
        """Python 3.11対応"""
        score = scorer.evaluate_compatibility(python_version="3.11")

        assert score == 95.0

    def test_evaluate_compatibility_python_312(self, scorer):
        """Python 3.12対応"""
        score = scorer.evaluate_compatibility(python_version="3.12")

        assert score == 95.0

    def test_evaluate_compatibility_python_39(self, scorer):
        """Python 3.9対応"""
        score = scorer.evaluate_compatibility(python_version="3.9")

        assert score == 85.0

    def test_evaluate_compatibility_python_310(self, scorer):
        """Python 3.10対応"""
        score = scorer.evaluate_compatibility(python_version="3.10")

        assert score == 85.0

    def test_evaluate_compatibility_python_38(self, scorer):
        """Python 3.8対応"""
        score = scorer.evaluate_compatibility(python_version="3.8")

        assert score == 70.0

    def test_evaluate_compatibility_python_37(self, scorer):
        """Python 3.7対応"""
        score = scorer.evaluate_compatibility(python_version="3.7")

        assert score == 70.0

    def test_evaluate_compatibility_unknown_version(self, scorer):
        """不明なバージョン"""
        score = scorer.evaluate_compatibility(python_version="unknown")

        assert score == 70.0

    def test_evaluate_compatibility_empty_string(self, scorer):
        """空文字列"""
        score = scorer.evaluate_compatibility(python_version="")

        assert score == 70.0

    def test_evaluate_compatibility_full_version_string(self, scorer):
        """完全バージョン文字列"""
        assert (
            scorer.evaluate_compatibility(python_version="Python 3.11.2") == 95.0
        )
        assert (
            scorer.evaluate_compatibility(python_version="requires: 3.10+") == 85.0
        )
