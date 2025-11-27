#!/usr/bin/env python3
"""
RCA-Kaizen統合: 復旧失敗パターンのナレッジベース化

今回の問題:
- 問題ID: RECOVERY_001
- タイトル: "クラッシュ前の「次のアクション」を素直に再開しなかった"
- 根本原因: セッションログのタスク状態が不明確、TodoList未活用
- 再発防止策: 構造化タスク管理 + 自動復旧ロジック
"""

import json
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
RCA_DIR = PROJECT_ROOT / ".rca_kaizen"
KNOWLEDGE_BASE_FILE = RCA_DIR / "recovery_failures.json"


class RCARecoveryIntegration:
    """RCA-Kaizen復旧統合"""

    def __init__(self) -> None:
        self.ensure_directories()
        self.knowledge_base = self._load_knowledge_base()

    def ensure_directories(self) -> None:
        """ディレクトリ作成"""
        RCA_DIR.mkdir(exist_ok=True)

    def _load_knowledge_base(self) -> list[dict]:
        """ナレッジベースをロード"""
        if not KNOWLEDGE_BASE_FILE.exists():
            return []

        try:
            with open(KNOWLEDGE_BASE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _save_knowledge_base(self) -> None:
        """ナレッジベースを保存"""
        with open(KNOWLEDGE_BASE_FILE, "w", encoding="utf-8") as f:
            json.dump(self.knowledge_base, f, indent=2, ensure_ascii=False)

    def record_recovery_failure(
        self,
        problem_id: str,
        title: str,
        root_cause: str,
        symptoms: list[str],
        prevention_measures: list[str],
        implementation_status: str = "implemented",
    ) -> None:
        """
        復旧失敗パターンを記録

        Args:
            problem_id: 問題ID
            title: タイトル
            root_cause: 根本原因
            symptoms: 症状リスト
            prevention_measures: 再発防止策リスト
            implementation_status: 実装状態（implemented/planned/pending）
        """
        record = {
            "problem_id": problem_id,
            "title": title,
            "root_cause": root_cause,
            "symptoms": symptoms,
            "prevention_measures": prevention_measures,
            "implementation_status": implementation_status,
            "recorded_at": datetime.now().isoformat(),
            "occurrences": 1,
        }

        # 既存レコードを確認
        existing = self._find_record(problem_id)
        if existing:
            existing["occurrences"] += 1
            existing["last_occurrence"] = datetime.now().isoformat()
        else:
            self.knowledge_base.append(record)

        self._save_knowledge_base()

    def _find_record(self, problem_id: str) -> dict | None:
        """レコードを検索"""
        for record in self.knowledge_base:
            if record["problem_id"] == problem_id:
                return record
        return None

    def check_similar_patterns(self, current_symptoms: list[str]) -> list[dict]:
        """
        類似パターンを検索

        Args:
            current_symptoms: 現在の症状リスト

        Returns:
            類似パターンのリスト
        """
        similar = []

        for record in self.knowledge_base:
            # 症状の一致度を計算
            match_count = sum(1 for symptom in current_symptoms if symptom in record["symptoms"])

            if match_count > 0:
                similar.append(
                    {
                        "problem_id": record["problem_id"],
                        "title": record["title"],
                        "match_rate": match_count / len(record["symptoms"]),
                        "prevention_measures": record["prevention_measures"],
                        "occurrences": record["occurrences"],
                    }
                )

        # 一致度順にソート
        similar.sort(key=lambda x: x["match_rate"], reverse=True)

        return similar

    def generate_summary_report(self) -> str:
        """
        サマリーレポートを生成

        Returns:
            Markdownフォーマットのレポート
        """
        lines = []
        lines.append("# RCA-Kaizen 復旧失敗ナレッジベース")
        lines.append("")
        lines.append(f"**記録日時**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**総問題数**: {len(self.knowledge_base)}")
        lines.append("")

        for record in self.knowledge_base:
            lines.append(f"## {record['problem_id']}: {record['title']}")
            lines.append("")
            lines.append(f"**根本原因**: {record['root_cause']}")
            lines.append("")
            lines.append("**症状**:")
            for symptom in record["symptoms"]:
                lines.append(f"- {symptom}")
            lines.append("")
            lines.append("**再発防止策**:")
            for measure in record["prevention_measures"]:
                lines.append(f"- {measure}")
            lines.append("")
            lines.append(f"**実装状態**: {record['implementation_status']}")
            lines.append(f"**発生回数**: {record['occurrences']}")
            lines.append("")
            lines.append("---")
            lines.append("")

        return "\n".join(lines)


def main():
    """今回の問題を記録"""
    rca = RCARecoveryIntegration()

    # RECOVERY_001: クラッシュ復旧の自動化不足
    rca.record_recovery_failure(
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

    print("✅ RECOVERY_001を記録しました")

    # サマリーレポート生成
    report = rca.generate_summary_report()
    report_file = PROJECT_ROOT / "claudedocs" / "rca_recovery_failures_summary.md"
    report_file.parent.mkdir(exist_ok=True)

    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"✅ サマリーレポートを生成: {report_file}")

    # 内容表示
    print("\n" + report)


if __name__ == "__main__":
    main()
