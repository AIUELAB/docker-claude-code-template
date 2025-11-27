"""
TechScorerのユニットテスト
"""

import pytest

from src.tech_auto_adopter.evaluation.scorer import TechScorer


class TestTechScorer:
    """TechScorerクラスのテスト"""

    def test_scorer_initialization(self):
        """スコアラーの初期化テスト"""
        scorer = TechScorer()

        assert scorer.weights["popularity"] == 0.3
        assert scorer.weights["quality"] == 0.3
        assert scorer.weights["security"] == 0.2
        assert scorer.weights["compatibility"] == 0.2
        assert sum(scorer.weights.values()) == 1.0

    def test_calculate_total_score_perfect(self):
        """完璧なスコアの計算テスト"""
        scorer = TechScorer()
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

    def test_calculate_total_score_weighted(self):
        """加重平均スコアの計算テスト"""
        scorer = TechScorer()
        tech = {
            "scores": {
                "popularity": 90.0,   # 90 * 0.3 = 27.0
                "quality": 80.0,      # 80 * 0.3 = 24.0
                "security": 85.0,     # 85 * 0.2 = 17.0
                "compatibility": 95.0, # 95 * 0.2 = 19.0
            }
        }

        total = scorer.calculate_total_score(tech)
        expected = 27.0 + 24.0 + 17.0 + 19.0
        assert total == expected  # 87.0

    def test_calculate_total_score_missing_scores(self):
        """スコアが欠損している場合のテスト"""
        scorer = TechScorer()
        tech = {"scores": {}}

        total = scorer.calculate_total_score(tech)
        assert total == 0.0

    @pytest.mark.parametrize("stars,expected", [
        (15000, 90.0),
        (10000, 90.0),
        (7000, 80.0),
        (5000, 80.0),
        (2000, 70.0),
        (1000, 70.0),
        (700, 60.0),
        (500, 60.0),
        (100, 50.0),
    ])
    def test_evaluate_popularity(self, stars, expected):
        """人気度評価のテスト"""
        scorer = TechScorer()
        score = scorer.evaluate_popularity(github_stars=stars)
        assert score == expected

    @pytest.mark.parametrize("has_tests,has_docs,has_ci,expected", [
        (True, True, True, 100.0),
        (True, True, False, 90.0),
        (True, False, True, 80.0),
        (False, True, True, 80.0),
        (True, False, False, 70.0),
        (False, True, False, 70.0),
        (False, False, True, 60.0),
        (False, False, False, 50.0),
    ])
    def test_evaluate_quality(self, has_tests, has_docs, has_ci, expected):
        """品質評価のテスト"""
        scorer = TechScorer()
        score = scorer.evaluate_quality(
            has_tests=has_tests,
            has_docs=has_docs,
            has_ci=has_ci
        )
        assert score == expected

    @pytest.mark.parametrize("vuln_count,expected", [
        (0, 95.0),
        (1, 80.0),
        (2, 80.0),
        (3, 65.0),
        (5, 65.0),
        (6, 40.0),
        (10, 40.0),
    ])
    def test_evaluate_security(self, vuln_count, expected):
        """セキュリティ評価のテスト"""
        scorer = TechScorer()
        score = scorer.evaluate_security(vulnerability_count=vuln_count)
        assert score == expected

    @pytest.mark.parametrize("py_version,expected", [
        ("3.12", 95.0),
        ("3.11", 95.0),
        ("3.10", 85.0),
        ("3.9", 85.0),
        ("3.8", 70.0),
        ("3.7", 70.0),
    ])
    def test_evaluate_compatibility(self, py_version, expected):
        """互換性評価のテスト"""
        scorer = TechScorer()
        score = scorer.evaluate_compatibility(python_version=py_version)
        assert score == expected

    def test_full_evaluation_workflow(self):
        """完全な評価ワークフローのテスト"""
        scorer = TechScorer()

        # 実際の評価を模擬
        popularity = scorer.evaluate_popularity(github_stars=8000)
        quality = scorer.evaluate_quality(has_tests=True, has_docs=True, has_ci=True)
        security = scorer.evaluate_security(vulnerability_count=1)
        compatibility = scorer.evaluate_compatibility(python_version="3.11")

        tech = {
            "scores": {
                "popularity": popularity,
                "quality": quality,
                "security": security,
                "compatibility": compatibility,
            }
        }

        total = scorer.calculate_total_score(tech)

        # 期待値計算
        expected = (
            popularity * 0.3 +
            quality * 0.3 +
            security * 0.2 +
            compatibility * 0.2
        )

        assert total == round(expected, 2)
        assert 70.0 <= total <= 100.0  # 閾値範囲内
