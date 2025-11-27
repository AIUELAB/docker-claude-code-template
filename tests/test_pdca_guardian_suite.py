#!/usr/bin/env python3
"""
PDCA Guardian Comprehensive Test Suite
包括的なテストカバレッジ
"""

import asyncio
import json
import os

# テスト対象のモジュールをインポート
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import numpy as np
import pytest

pytest.importorskip("watchdog", reason="watchdog package is required for PDCA realtime monitor tests.")

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.pdca_pattern_learner import PatternLearner
from src.pdca_guardian import PDCAGuardian, Violation, ViolationType
from src.pdca_ml_predictor import PDCAMLPredictor, ViolationPrediction
from src.pdca_realtime_monitor import PDCARealtimeMonitor, ViolationEvent


class TestPDCAGuardian:
    """PDCAガーディアンのテスト"""

    @pytest.fixture
    def guardian(self):
        """PDCAガーディアンのフィクスチャ"""
        return PDCAGuardian()

    @pytest.fixture
    def sample_code_with_violations(self):
        """違反を含むサンプルコード"""
        return """
def calculate_score(data):
    # calibrated_scoreを使用（違反）
    calibrated_score = data.get('calibrated_score', 0)

    # ダミーデータ返却（違反）
    if not data:
        return "dummy"

    # ハードコードされたパスワード（違反）
    password = "admin123"

    return calibrated_score

def process_api():
    # API未使用（違反）
    result = {"status": "success"}
    return result
"""

    @pytest.fixture
    def sample_code_clean(self):
        """違反のないクリーンなコード"""
        return """
def calculate_score(data):
    # 正しいスコア計算
    score = data.get('score', 0)

    # エラーハンドリング
    if not data:
        raise ValueError("データが必要です")

    # 環境変数からパスワード取得
    password = os.environ.get('PASSWORD')

    return score

async def process_api():
    # APIを正しく使用
    async with aiohttp.ClientSession() as session:
        async with session.get('https://api.example.com') as response:
            return await response.json()
"""

    def test_violation_detection(self, guardian, sample_code_with_violations):
        """違反検出のテスト"""
        violations = guardian.analyze_code(sample_code_with_violations, "test.py")

        assert len(violations) > 0

        # 違反タイプの確認
        violation_types = [v.violation_type for v in violations]
        assert ViolationType.CALIBRATED_SCORE_USAGE in violation_types
        assert ViolationType.DUMMY_DATA_RETURN in violation_types

    def test_clean_code_analysis(self, guardian, sample_code_clean):
        """クリーンなコードの分析テスト"""
        violations = guardian.analyze_code(sample_code_clean, "clean.py")
        assert len(violations) == 0

    def test_risk_score_calculation(self, guardian):
        """リスクスコア計算のテスト"""
        # 違反なし
        violations = []
        score = guardian.calculate_risk_score(violations)
        assert score == 0.0

        # 複数の違反
        violations = [
            Violation(ViolationType.CALIBRATED_SCORE_USAGE, 10, "test.py", "violation", "HIGH"),
            Violation(ViolationType.API_NOT_USED, 20, "test.py", "violation", "MEDIUM"),
            Violation(ViolationType.DUMMY_DATA_RETURN, 30, "test.py", "violation", "CRITICAL"),
        ]
        score = guardian.calculate_risk_score(violations)
        assert 0.0 < score <= 1.0

    def test_quality_gate_check(self, guardian):
        """品質ゲートチェックのテスト"""
        # 合格ケース
        result = guardian.check_quality_gate(violations=[], risk_score=0.1)
        assert result["passed"] == True

        # 失敗ケース（違反多数）
        violations = [Mock() for _ in range(15)]
        result = guardian.check_quality_gate(violations=violations, risk_score=0.3)
        assert result["passed"] == False
        assert "violations" in result["reasons"]

        # 失敗ケース（高リスク）
        result = guardian.check_quality_gate(violations=[], risk_score=0.8)
        assert result["passed"] == False
        assert "risk_score" in result["reasons"]

    @pytest.mark.asyncio
    async def test_async_analysis(self, guardian, tmp_path):
        """非同期分析のテスト"""
        # テストファイル作成
        test_file = tmp_path / "async_test.py"
        test_file.write_text("calibrated_score = 100")

        # 非同期分析
        violations = await guardian.analyze_file_async(str(test_file))
        assert len(violations) > 0

    def test_json_export(self, guardian, sample_code_with_violations):
        """JSON出力のテスト"""
        violations = guardian.analyze_code(sample_code_with_violations, "test.py")
        report = guardian.generate_json_report(violations)

        # JSON形式確認
        assert "timestamp" in report
        assert "total_violations" in report
        assert "violations" in report
        assert "risk_score" in report

        # JSON変換可能か確認
        json_str = json.dumps(report)
        assert json_str


class TestPDCARealtimeMonitor:
    """リアルタイムモニターのテスト"""

    @pytest.fixture
    def monitor(self):
        """リアルタイムモニターのフィクスチャ"""
        return PDCARealtimeMonitor(auto_fix=True)

    @pytest.fixture
    def violation_event(self):
        """違反イベントのフィクスチャ"""
        violation = Violation(
            ViolationType.CALIBRATED_SCORE_USAGE,
            10, "test.py", "calibrated_score = 100", "HIGH"
        )
        return ViolationEvent(
            file_path="test.py",
            violation=violation,
            timestamp=datetime.now()
        )

    def test_auto_fix_calibrated_score(self, monitor, tmp_path):
        """calibrated_score自動修正のテスト"""
        test_file = tmp_path / "fix_test.py"
        test_file.write_text("calibrated_score = data['calibrated_score']")

        event = ViolationEvent(
            file_path=str(test_file),
            violation=Violation(
                ViolationType.CALIBRATED_SCORE_USAGE,
                1, str(test_file), "calibrated_score", "HIGH"
            ),
            timestamp=datetime.now()
        )

        # 自動修正適用
        fixed = monitor.apply_auto_fix(event)
        assert fixed == True

        # ファイル内容確認
        content = test_file.read_text()
        assert "calibrated_score" not in content
        assert "score" in content

    def test_auto_fix_dummy_data(self, monitor, tmp_path):
        """ダミーデータ自動修正のテスト"""
        test_file = tmp_path / "dummy_test.py"
        test_file.write_text('return "dummy"')

        event = ViolationEvent(
            file_path=str(test_file),
            violation=Violation(
                ViolationType.DUMMY_DATA_RETURN,
                1, str(test_file), 'return "dummy"', "CRITICAL"
            ),
            timestamp=datetime.now()
        )

        # 自動修正適用
        fixed = monitor.apply_auto_fix(event)
        assert fixed == True

        # ファイル内容確認
        content = test_file.read_text()
        assert '"dummy"' not in content
        assert "None" in content or "raise" in content

    @pytest.mark.asyncio
    async def test_websocket_notification(self, monitor):
        """WebSocket通知のテスト"""
        with patch('websockets.serve') as mock_serve:
            # WebSocketサーバー起動
            server_task = asyncio.create_task(
                monitor.start_websocket_server()
            )

            # 少し待つ
            await asyncio.sleep(0.1)

            # サーバーが起動されたことを確認
            mock_serve.assert_called_once()

            # タスクキャンセル
            server_task.cancel()

    def test_violation_history(self, monitor, violation_event):
        """違反履歴管理のテスト"""
        # 初期状態
        assert len(monitor.violation_history) == 0

        # 違反追加
        monitor.record_violation(violation_event)
        assert len(monitor.violation_history) == 1

        # 統計取得
        stats = monitor.get_statistics()
        assert stats["total_violations"] == 1
        assert "violations_by_type" in stats

    @patch('watchdog.observers.Observer')
    def test_file_monitoring_start(self, mock_observer, monitor):
        """ファイル監視開始のテスト"""
        monitor.start_monitoring("/test/path")

        # Observerが作成され、開始されたことを確認
        mock_observer.return_value.schedule.assert_called()
        mock_observer.return_value.start.assert_called()


class TestPDCAMLPredictor:
    """機械学習予測器のテスト"""

    @pytest.fixture
    def predictor(self):
        """ML予測器のフィクスチャ"""
        predictor = PDCAMLPredictor()
        # モックモデルをセット
        predictor.ensemble_model = Mock()
        predictor.ensemble_model.predict_proba = Mock(
            return_value=np.array([[0.1, 0.2, 0.5, 0.2]])
        )
        return predictor

    @pytest.fixture
    def sample_features(self):
        """サンプル特徴量"""
        return {
            'lines_of_code': 100,
            'cyclomatic_complexity': 5,
            'function_count': 10,
            'class_count': 2,
            'import_count': 8,
            'comment_ratio': 0.15,
            'has_calibrated_score': 1,
            'has_dummy_return': 0,
            'has_hardcoded_secrets': 0,
            'has_api_calls': 1,
            'has_error_handling': 1,
            'has_tests': 1
        }

    def test_feature_extraction(self, predictor, tmp_path):
        """特徴量抽出のテスト"""
        test_file = tmp_path / "feature_test.py"
        test_file.write_text("""
import os
import sys

class TestClass:
    def method(self):
        # コメント
        if True:
            return "test"
        else:
            return None

def function():
    pass
""")

        features = predictor.extract_features(str(test_file))

        assert features['lines_of_code'] > 0
        assert features['function_count'] == 1
        assert features['class_count'] == 1
        assert features['import_count'] == 2
        assert 0 <= features['comment_ratio'] <= 1

    def test_prediction(self, predictor, tmp_path):
        """予測のテスト"""
        test_file = tmp_path / "predict_test.py"
        test_file.write_text("score = 100")

        prediction = predictor.predict(str(test_file))

        assert isinstance(prediction, ViolationPrediction)
        assert prediction.file_path == str(test_file)
        assert prediction.risk_level in ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
        assert 0 <= prediction.confidence <= 1
        assert isinstance(prediction.predicted_violations, list)

    def test_model_training(self, predictor):
        """モデル訓練のテスト"""
        # トレーニングデータ
        X_train = np.random.rand(100, 12)
        y_train = np.random.randint(0, 4, 100)

        with patch.object(predictor, '_prepare_training_data',
                         return_value=(X_train, y_train)):
            predictor.train()

            # モデルが訓練されたことを確認
            assert predictor.ensemble_model is not None

    def test_model_persistence(self, predictor, tmp_path):
        """モデルの永続化テスト"""
        model_path = tmp_path / "test_model.pkl"

        # モデル保存
        predictor.model_path = model_path
        predictor.save_model()
        assert model_path.exists()

        # モデル読み込み
        new_predictor = PDCAMLPredictor()
        new_predictor.model_path = model_path
        new_predictor.load_model()
        assert new_predictor.ensemble_model is not None

    def test_batch_prediction(self, predictor, tmp_path):
        """バッチ予測のテスト"""
        # 複数のテストファイル作成
        files = []
        for i in range(5):
            test_file = tmp_path / f"batch_test_{i}.py"
            test_file.write_text(f"value = {i}")
            files.append(str(test_file))

        predictions = predictor.predict_batch(files)

        assert len(predictions) == 5
        for pred in predictions:
            assert isinstance(pred, ViolationPrediction)


class TestPatternLearner:
    """パターン学習器のテスト"""

    @pytest.fixture
    def learner(self):
        """パターン学習器のフィクスチャ"""
        return PatternLearner(history_days=7)

    def test_pattern_extraction(self, learner):
        """パターン抽出のテスト"""
        diff = """
--- a/test.py
+++ b/test.py
@@ -1,5 +1,5 @@
 def calculate():
-    calibrated_score = 100
+    score = 100
     return score
"""

        learner._extract_patterns_from_diff(
            diff, "Fix calibrated_score usage", "2024-01-01"
        )

        assert len(learner.violation_history) > 0
        assert "calibrated_score" in learner.fix_patterns

    def test_ml_pattern_learning(self, learner):
        """ML パターン学習のテスト"""
        # テスト用違反履歴
        learner.violation_history = [
            {
                "before": "calibrated_score = data['calibrated_score']",
                "after": "score = data['score']",
                "pattern": "calibrated_score",
                "file": "test1.py",
                "date": "2024-01-01",
                "message": "Fix"
            },
            {
                "before": "return 'dummy'",
                "after": "raise NotImplementedError()",
                "pattern": "dummy_data",
                "file": "test2.py",
                "date": "2024-01-02",
                "message": "Fix"
            }
        ] * 3  # 最低限のデータ数確保

        patterns = learner.learn_patterns_with_ml()
        assert isinstance(patterns, dict)

    def test_custom_rule_generation(self, learner, tmp_path):
        """カスタムルール生成のテスト"""
        learner.rules_path = tmp_path / "custom_rules.py"

        patterns = {
            "test_pattern": ["calibrated.*score", "dummy.*data"]
        }

        learner.generate_custom_rules(patterns)

        assert learner.rules_path.exists()
        content = learner.rules_path.read_text()
        assert "PDCACustomRules" in content
        assert "CustomViolation" in content

    def test_statistics_calculation(self, learner):
        """統計計算のテスト"""
        learner.violation_history = [
            {"pattern": "type1", "file": "file1.py", "date": "2024-01-01"},
            {"pattern": "type1", "file": "file2.py", "date": "2024-01-01"},
            {"pattern": "type2", "file": "file1.py", "date": "2024-01-02"},
        ]

        stats = learner._calculate_statistics()

        assert "most_common_patterns" in stats
        assert "most_affected_files" in stats
        assert "violations_by_date" in stats
        assert stats["most_common_patterns"]["type1"] == 2

    @patch('subprocess.run')
    def test_git_history_collection(self, mock_run, learner):
        """Git履歴収集のテスト"""
        # モックGitログ
        mock_run.return_value.stdout = """
abc123|Fix calibrated_score|2024-01-01
def456|Remove dummy data|2024-01-02
"""

        learner.collect_historical_data()

        # Git コマンドが実行されたことを確認
        assert mock_run.called


class TestIntegration:
    """統合テスト"""

    @pytest.mark.asyncio
    async def test_full_workflow(self, tmp_path):
        """完全なワークフローのテスト"""
        # 1. ファイル作成
        test_file = tmp_path / "workflow_test.py"
        test_file.write_text("""
def process():
    calibrated_score = 100
    return "dummy"
""")

        # 2. ガーディアン分析
        guardian = PDCAGuardian()
        violations = guardian.analyze_code(
            test_file.read_text(), str(test_file)
        )
        assert len(violations) > 0

        # 3. ML予測
        predictor = PDCAMLPredictor()
        with patch.object(predictor, 'ensemble_model'):
            predictor.ensemble_model.predict_proba = Mock(
                return_value=np.array([[0.1, 0.1, 0.3, 0.5]])
            )
            prediction = predictor.predict(str(test_file))
            assert prediction.risk_level in ['HIGH', 'CRITICAL']

        # 4. リアルタイム監視と自動修正
        monitor = PDCARealtimeMonitor(auto_fix=True)
        event = ViolationEvent(
            file_path=str(test_file),
            violation=violations[0],
            timestamp=datetime.now()
        )

        fixed = monitor.apply_auto_fix(event)
        assert fixed == True

        # 5. 修正後の再分析
        violations_after = guardian.analyze_code(
            test_file.read_text(), str(test_file)
        )
        # 一部の違反が修正されているはず
        assert len(violations_after) < len(violations)

    def test_ci_integration(self, tmp_path):
        """CI/CD統合のテスト"""
        # CI用JSONレポート生成
        guardian = PDCAGuardian()
        violations = [
            Violation(ViolationType.CALIBRATED_SCORE_USAGE, 10, "test.py", "violation", "HIGH"),
            Violation(ViolationType.API_NOT_USED, 20, "test.py", "violation", "MEDIUM"),
        ]

        report = guardian.generate_json_report(violations)

        # レポートファイル保存
        report_file = tmp_path / "pdca_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f)

        # レポート生成スクリプトのテスト
        from scripts.generate_pdca_report import generate_markdown_report

        md_report = generate_markdown_report(report)

        assert "違反詳細" in md_report
        assert "リスクスコア" in md_report
        assert "推奨事項" in md_report


# パフォーマンステスト
class TestPerformance:
    """パフォーマンステスト"""

    def test_large_file_analysis(self, tmp_path):
        """大規模ファイルの分析パフォーマンス"""
        # 10000行のファイル生成
        large_file = tmp_path / "large.py"
        lines = ["def func():", "    pass"] * 5000
        large_file.write_text("\n".join(lines))

        guardian = PDCAGuardian()

        start_time = time.time()
        violations = guardian.analyze_code(
            large_file.read_text(), str(large_file)
        )
        elapsed = time.time() - start_time

        # 10000行のファイルを1秒以内に分析
        assert elapsed < 1.0
        print(f"Large file analysis: {elapsed:.3f}s")

    def test_batch_prediction_performance(self, tmp_path):
        """バッチ予測のパフォーマンス"""
        # 100ファイル生成
        files = []
        for i in range(100):
            test_file = tmp_path / f"perf_test_{i}.py"
            test_file.write_text(f"value = {i}")
            files.append(str(test_file))

        predictor = PDCAMLPredictor()
        with patch.object(predictor, 'ensemble_model'):
            predictor.ensemble_model.predict_proba = Mock(
                return_value=np.array([[0.25, 0.25, 0.25, 0.25]])
            )

            start_time = time.time()
            predictions = predictor.predict_batch(files)
            elapsed = time.time() - start_time

            # 100ファイルを5秒以内に予測
            assert elapsed < 5.0
            assert len(predictions) == 100
            print(f"Batch prediction (100 files): {elapsed:.3f}s")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
