#!/usr/bin/env python3
"""
RCA-Kaizen統合のユニットテスト

Phase 2実装:
- RCA記録機能のテスト
- 類似パターン検索のテスト
- サマリーレポート生成のテスト
"""

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from rca_recovery_integration import RCARecoveryIntegration


class TestRCARecoveryIntegration:
    """RCA-Kaizen統合のテスト"""

    @pytest.fixture
    def temp_rca_dir(self, tmp_path):
        """一時的なRCAディレクトリを作成"""
        rca_dir = tmp_path / ".rca_kaizen"
        rca_dir.mkdir(exist_ok=True)
        return rca_dir

    @pytest.fixture
    def rca_integration(self, temp_rca_dir, monkeypatch):
        """RCA統合インスタンスを作成"""
        # RCA_DIRを一時ディレクトリに変更
        import rca_recovery_integration

        monkeypatch.setattr(rca_recovery_integration, "RCA_DIR", temp_rca_dir)
        monkeypatch.setattr(
            rca_recovery_integration,
            "KNOWLEDGE_BASE_FILE",
            temp_rca_dir / "recovery_failures.json",
        )

        return RCARecoveryIntegration()

    def test_ensure_directories(self, rca_integration, temp_rca_dir):
        """ディレクトリ作成のテスト"""
        assert temp_rca_dir.exists()
        assert temp_rca_dir.is_dir()

    def test_record_recovery_failure(self, rca_integration, temp_rca_dir):
        """復旧失敗パターンの記録テスト"""
        # 新規記録
        rca_integration.record_recovery_failure(
            problem_id="TEST_001",
            title="テスト問題",
            root_cause="テスト根本原因",
            symptoms=["症状1", "症状2"],
            prevention_measures=["対策1", "対策2"],
            implementation_status="implemented",
        )

        # ナレッジベースファイルが作成されているか確認
        kb_file = temp_rca_dir / "recovery_failures.json"
        assert kb_file.exists()

        # 内容を検証
        with open(kb_file, encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["problem_id"] == "TEST_001"
        assert data[0]["title"] == "テスト問題"
        assert data[0]["root_cause"] == "テスト根本原因"
        assert data[0]["symptoms"] == ["症状1", "症状2"]
        assert data[0]["prevention_measures"] == ["対策1", "対策2"]
        assert data[0]["implementation_status"] == "implemented"
        assert data[0]["occurrences"] == 1

    def test_record_duplicate_problem(self, rca_integration, temp_rca_dir):
        """同一問題の重複記録テスト（発生回数がインクリメントされる）"""
        # 初回記録
        rca_integration.record_recovery_failure(
            problem_id="TEST_002",
            title="重複テスト",
            root_cause="原因",
            symptoms=["症状"],
            prevention_measures=["対策"],
        )

        # 同じ問題を再記録
        rca_integration.record_recovery_failure(
            problem_id="TEST_002",
            title="重複テスト（2回目）",
            root_cause="原因2",
            symptoms=["症状2"],
            prevention_measures=["対策2"],
        )

        # ナレッジベース確認
        kb_file = temp_rca_dir / "recovery_failures.json"
        with open(kb_file, encoding="utf-8") as f:
            data = json.load(f)

        # 1件のみ、発生回数が2にインクリメント
        assert len(data) == 1
        assert data[0]["problem_id"] == "TEST_002"
        assert data[0]["occurrences"] == 2
        assert "last_occurrence" in data[0]

    def test_check_similar_patterns(self, rca_integration):
        """類似パターン検索のテスト"""
        # 複数の問題を記録
        rca_integration.record_recovery_failure(
            problem_id="PATTERN_001",
            title="パターン1",
            root_cause="原因1",
            symptoms=["セッションログ問題", "TodoList未使用", "復旧失敗"],
            prevention_measures=["対策1"],
        )

        rca_integration.record_recovery_failure(
            problem_id="PATTERN_002",
            title="パターン2",
            root_cause="原因2",
            symptoms=["セッションログ問題", "自動復旧なし"],
            prevention_measures=["対策2"],
        )

        rca_integration.record_recovery_failure(
            problem_id="PATTERN_003",
            title="パターン3",
            root_cause="原因3",
            symptoms=["全く異なる症状"],
            prevention_measures=["対策3"],
        )

        # 類似パターン検索
        current_symptoms = ["セッションログ問題", "TodoList未使用"]
        similar = rca_integration.check_similar_patterns(current_symptoms)

        # 結果検証
        assert len(similar) == 2  # PATTERN_001とPATTERN_002が一致
        assert similar[0]["problem_id"] == "PATTERN_001"  # 一致度が高い順
        assert similar[0]["match_rate"] > similar[1]["match_rate"]

    def test_generate_summary_report(self, rca_integration):
        """サマリーレポート生成のテスト"""
        # 複数問題を記録
        rca_integration.record_recovery_failure(
            problem_id="SUMMARY_001",
            title="サマリーテスト1",
            root_cause="原因1",
            symptoms=["症状A"],
            prevention_measures=["対策A"],
            implementation_status="implemented",
        )

        rca_integration.record_recovery_failure(
            problem_id="SUMMARY_002",
            title="サマリーテスト2",
            root_cause="原因2",
            symptoms=["症状B", "症状C"],
            prevention_measures=["対策B", "対策C"],
            implementation_status="planned",
        )

        # サマリー生成
        report = rca_integration.generate_summary_report()

        # Markdown形式で出力されているか確認
        assert "# RCA-Kaizen 復旧失敗ナレッジベース" in report
        assert "**総問題数**: 2" in report
        assert "SUMMARY_001: サマリーテスト1" in report
        assert "SUMMARY_002: サマリーテスト2" in report
        assert "**根本原因**: 原因1" in report
        assert "**根本原因**: 原因2" in report
        assert "**実装状態**: implemented" in report
        assert "**実装状態**: planned" in report

    def test_empty_knowledge_base(self, rca_integration):
        """空のナレッジベースのテスト"""
        # 何も記録していない状態
        assert len(rca_integration.knowledge_base) == 0

        # 類似パターン検索（空の結果）
        similar = rca_integration.check_similar_patterns(["症状X"])
        assert len(similar) == 0

        # サマリー生成
        report = rca_integration.generate_summary_report()
        assert "**総問題数**: 0" in report

    def test_recovery_001_recording(self, rca_integration, temp_rca_dir):
        """RECOVERY_001問題の記録テスト（実際のユースケース）"""
        # RECOVERY_001を記録
        rca_integration.record_recovery_failure(
            problem_id="RECOVERY_001",
            title="クラッシュ前の「次のアクション」を素直に再開しなかった",
            root_cause="セッションログのタスク状態が不明確（EXECUTING vs PLANNED）、TodoList未活用による進捗管理の欠如、自動復旧ロジックの不完全性",
            symptoms=[
                "セッションログに「次のアクション」が記録されていた",
                "ユーザーに「何をしますか？」と質問した",
                "ユーザーが再度指示する必要があった",
                "TodoListで管理していなかった",
            ],
            prevention_measures=[
                "セッションログ構造化: タスク状態（EXECUTING/PLANNED/COMPLETED）を明記",
                "TodoList統合: すべての作業をTodoListで管理し、in_progressタスクを復旧時に自動検出",
                "自動復旧ロジック: in_progressタスクがあれば自動確認付きで再開",
                "RCA-Kaizen統合: 復旧失敗パターンの自動学習",
            ],
            implementation_status="implemented",
        )

        # 検証
        kb_file = temp_rca_dir / "recovery_failures.json"
        with open(kb_file, encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["problem_id"] == "RECOVERY_001"
        assert len(data[0]["symptoms"]) == 4
        assert len(data[0]["prevention_measures"]) == 4

        # 類似パターン検索
        similar = rca_integration.check_similar_patterns(
            ["セッションログに「次のアクション」が記録されていた", "TodoListで管理していなかった"]
        )
        assert len(similar) == 1
        assert similar[0]["problem_id"] == "RECOVERY_001"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
