#!/usr/bin/env python3
"""
サンプルフィードバックデータ生成スクリプト

Phase 4 Task 3 Subtask B: チューニングアルゴリズムの効果実証用
トップ評価MCP候補に対して現実的なフィードバックデータを生成
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import argparse


class SampleFeedbackGenerator:
    """サンプルフィードバックデータ生成クラス"""

    def __init__(self, db_path: Path, candidates_path: Path):
        """
        初期化

        Args:
            db_path: フィードバックデータベースパス
            candidates_path: 候補データJSONパス
        """
        self.db_path = db_path
        self.candidates_path = candidates_path

        # データベース初期化
        self._init_database()

    def _init_database(self):
        """データベース初期化（collect_feedback.pyと同じスキーマ）"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # フィードバックメインテーブル
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                extension_id TEXT NOT NULL,
                extension_name TEXT NOT NULL,
                publisher TEXT NOT NULL,
                user_id TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,

                -- 5段階評価項目
                installation_experience INTEGER CHECK(installation_experience BETWEEN 1 AND 5),
                functionality_satisfaction INTEGER CHECK(functionality_satisfaction BETWEEN 1 AND 5),
                performance_rating INTEGER CHECK(performance_rating BETWEEN 1 AND 5),
                security_confidence INTEGER CHECK(security_confidence BETWEEN 1 AND 5),
                documentation_quality INTEGER CHECK(documentation_quality BETWEEN 1 AND 5),

                -- 自由記述
                positive_feedback TEXT,
                negative_feedback TEXT,
                suggestions TEXT,

                -- メタデータ
                would_recommend BOOLEAN,
                overall_rating REAL,

                FOREIGN KEY (extension_id) REFERENCES extensions(extension_id)
            )
        """)

        # 拡張機能マスターテーブル
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS extensions (
                extension_id TEXT PRIMARY KEY,
                extension_name TEXT NOT NULL,
                publisher TEXT NOT NULL,
                current_quality_score INTEGER,
                current_security_score INTEGER,
                status TEXT,
                last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    def load_candidates(self) -> List[Dict[str, Any]]:
        """候補データを読み込み"""
        with open(self.candidates_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            # candidates.jsonは {"candidates": [...]} 構造
            return data.get("candidates", [])

    def generate_sample_feedbacks(self) -> List[Dict[str, Any]]:
        """
        サンプルフィードバックデータを生成

        現実的なシナリオ:
        - Top 5候補から選択（多様性確保）
        - 評価は正規分布的にばらつかせる
        - 高評価（4-5）が多いが、一部3以下も含む

        Returns:
            サンプルフィードバックのリスト
        """
        candidates = self.load_candidates()

        # Top 5候補を取得（インストール数順）
        top_candidates = sorted(
            candidates,
            key=lambda x: x.get("install_count", 0),
            reverse=True
        )[:5]

        sample_feedbacks = []

        # Azure MCP Server - 非常に高評価（4-5点中心）
        azure_feedback = {
            "extension_id": "ms-azuretools.vscode-azure-mcp-server",
            "extension_name": "Azure MCP Server",
            "publisher": "ms-azuretools",
            "user_id": "user001@example.com",
            "installation_experience": 5,
            "functionality_satisfaction": 5,
            "performance_rating": 4,
            "security_confidence": 5,
            "documentation_quality": 5,
            "positive_feedback": "Microsoft公式なので安心感抜群。Azure統合が完璧。",
            "negative_feedback": None,
            "suggestions": "特になし、素晴らしい品質です。",
            "would_recommend": True,
        }
        sample_feedbacks.append(azure_feedback)

        # Azure MCP Server - もう1件追加（別ユーザー、やや控えめ）
        azure_feedback_2 = {
            "extension_id": "ms-azuretools.vscode-azure-mcp-server",
            "extension_name": "Azure MCP Server",
            "publisher": "ms-azuretools",
            "user_id": "user002@example.com",
            "installation_experience": 4,
            "functionality_satisfaction": 5,
            "performance_rating": 4,
            "security_confidence": 5,
            "documentation_quality": 4,
            "positive_feedback": "Azureリソース管理が直感的。認証もスムーズ。",
            "negative_feedback": "初回セットアップがやや複雑。",
            "suggestions": "セットアップウィザードがあると嬉しい。",
            "would_recommend": True,
        }
        sample_feedbacks.append(azure_feedback_2)

        # Datamates - 高評価（4点中心）
        datamates_feedback = {
            "extension_id": "codegen-tool.datamates",
            "extension_name": "Datamates",
            "publisher": "codegen-tool",
            "user_id": "user003@example.com",
            "installation_experience": 4,
            "functionality_satisfaction": 4,
            "performance_rating": 4,
            "security_confidence": 4,
            "documentation_quality": 3,
            "positive_feedback": "データ分析機能が便利。UIがシンプル。",
            "negative_feedback": "ドキュメントがもう少し詳しいと嬉しい。",
            "suggestions": "チュートリアル動画を追加してほしい。",
            "would_recommend": True,
        }
        sample_feedbacks.append(datamates_feedback)

        # Copilot MCP - 中程度評価（3-4点）
        copilot_feedback = {
            "extension_id": "jonesm24.github-mcp-copilot-chat",
            "extension_name": "Copilot MCP",
            "publisher": "jonesm24",
            "user_id": "user004@example.com",
            "installation_experience": 4,
            "functionality_satisfaction": 3,
            "performance_rating": 3,
            "security_confidence": 4,
            "documentation_quality": 3,
            "positive_feedback": "コンセプトは良い。GitHub統合も便利。",
            "negative_feedback": "パフォーマンスが少し遅い時がある。",
            "suggestions": "レスポンス速度の改善を希望。",
            "would_recommend": False,
        }
        sample_feedbacks.append(copilot_feedback)

        # Context7 MCP Server - 高評価（4-5点）
        context7_feedback = {
            "extension_id": "context7.mcp-server",
            "extension_name": "Context7 MCP Server",
            "publisher": "context7",
            "user_id": "user005@example.com",
            "installation_experience": 5,
            "functionality_satisfaction": 5,
            "performance_rating": 5,
            "security_confidence": 4,
            "documentation_quality": 5,
            "positive_feedback": "ドキュメント検索が超高速。ライブラリサポートが豊富。",
            "negative_feedback": None,
            "suggestions": "オフラインモードがあると完璧。",
            "would_recommend": True,
        }
        sample_feedbacks.append(context7_feedback)

        # GoCodeo - 中程度評価（3-4点）
        gocodeo_feedback = {
            "extension_id": "gocodeo.go-codeo-mc-pserver",
            "extension_name": "GoCodeo",
            "publisher": "gocodeo",
            "user_id": "user006@example.com",
            "installation_experience": 3,
            "functionality_satisfaction": 4,
            "performance_rating": 3,
            "security_confidence": 3,
            "documentation_quality": 3,
            "positive_feedback": "コード補完機能が使いやすい。",
            "negative_feedback": "インストール手順が分かりにくかった。セキュリティポリシーが不明瞭。",
            "suggestions": "インストールガイドを改善してほしい。",
            "would_recommend": False,
        }
        sample_feedbacks.append(gocodeo_feedback)

        # Datamates - 別ユーザーフィードバック（高評価）
        datamates_feedback_2 = {
            "extension_id": "codegen-tool.datamates",
            "extension_name": "Datamates",
            "publisher": "codegen-tool",
            "user_id": "user007@example.com",
            "installation_experience": 5,
            "functionality_satisfaction": 5,
            "performance_rating": 4,
            "security_confidence": 4,
            "documentation_quality": 4,
            "positive_feedback": "データマイニング機能が強力。使い勝手が良い。",
            "negative_feedback": "特になし。",
            "suggestions": "継続してアップデートをお願いします。",
            "would_recommend": True,
        }
        sample_feedbacks.append(datamates_feedback_2)

        # Context7 - 別ユーザーフィードバック（やや控えめ）
        context7_feedback_2 = {
            "extension_id": "context7.mcp-server",
            "extension_name": "Context7 MCP Server",
            "publisher": "context7",
            "user_id": "user008@example.com",
            "installation_experience": 4,
            "functionality_satisfaction": 4,
            "performance_rating": 4,
            "security_confidence": 4,
            "documentation_quality": 4,
            "positive_feedback": "ドキュメント検索が便利。API連携も簡単。",
            "negative_feedback": "初回起動が少し遅い。",
            "suggestions": "起動速度の改善。",
            "would_recommend": True,
        }
        sample_feedbacks.append(context7_feedback_2)

        # 総合評価を自動計算
        for feedback in sample_feedbacks:
            ratings = [
                feedback.get("installation_experience", 0),
                feedback.get("functionality_satisfaction", 0),
                feedback.get("performance_rating", 0),
                feedback.get("security_confidence", 0),
                feedback.get("documentation_quality", 0),
            ]
            feedback["overall_rating"] = sum(ratings) / len(ratings)

        return sample_feedbacks

    def save_feedbacks(self, feedbacks: List[Dict[str, Any]]):
        """フィードバックをデータベースに保存"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for feedback in feedbacks:
            # 拡張機能マスター更新
            cursor.execute("""
                INSERT OR REPLACE INTO extensions (
                    extension_id, extension_name, publisher, last_updated
                ) VALUES (?, ?, ?, ?)
            """, (
                feedback["extension_id"],
                feedback["extension_name"],
                feedback["publisher"],
                datetime.now()
            ))

            # フィードバック挿入
            cursor.execute("""
                INSERT INTO feedback (
                    extension_id, extension_name, publisher, user_id,
                    installation_experience, functionality_satisfaction,
                    performance_rating, security_confidence, documentation_quality,
                    positive_feedback, negative_feedback, suggestions,
                    would_recommend, overall_rating
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                feedback["extension_id"],
                feedback["extension_name"],
                feedback["publisher"],
                feedback.get("user_id"),
                feedback["installation_experience"],
                feedback["functionality_satisfaction"],
                feedback["performance_rating"],
                feedback["security_confidence"],
                feedback["documentation_quality"],
                feedback.get("positive_feedback"),
                feedback.get("negative_feedback"),
                feedback.get("suggestions"),
                feedback["would_recommend"],
                feedback["overall_rating"],
            ))

        conn.commit()
        conn.close()

    def print_summary(self, feedbacks: List[Dict[str, Any]]):
        """生成サマリーを表示"""
        print()
        print("=" * 70)
        print("サンプルフィードバック生成完了")
        print("=" * 70)
        print()
        print(f"生成件数: {len(feedbacks)} 件")
        print(f"保存先: {self.db_path}")
        print()
        print("拡張機能別内訳:")

        # 拡張機能ごとにグループ化
        by_extension = {}
        for feedback in feedbacks:
            ext_id = feedback["extension_id"]
            if ext_id not in by_extension:
                by_extension[ext_id] = {
                    "name": feedback["extension_name"],
                    "count": 0,
                    "avg_rating": 0,
                    "ratings": []
                }
            by_extension[ext_id]["count"] += 1
            by_extension[ext_id]["ratings"].append(feedback["overall_rating"])

        for ext_id, info in by_extension.items():
            avg_rating = sum(info["ratings"]) / len(info["ratings"])
            print(f"  - {info['name']}: {info['count']} 件 (平均: {avg_rating:.2f}/5.0)")

        print()


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="MCP拡張機能サンプルフィードバック生成ツール"
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path(__file__).parent.parent / ".sre" / "discovery" / "cache" / "feedback.db",
        help="フィードバックデータベースパス"
    )
    parser.add_argument(
        "--candidates",
        type=Path,
        default=Path(__file__).parent.parent / ".sre" / "discovery" / "cache" / "candidates.json",
        help="候補データJSONパス"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="既存のフィードバックデータを削除して再生成"
    )

    args = parser.parse_args()

    # データベースパスのディレクトリ作成
    args.db.parent.mkdir(parents=True, exist_ok=True)

    # 既存データベース削除（--forceオプション）
    if args.force and args.db.exists():
        print(f"既存データベースを削除: {args.db}")
        args.db.unlink()

    # ジェネレーター初期化
    generator = SampleFeedbackGenerator(args.db, args.candidates)

    # サンプルフィードバック生成
    feedbacks = generator.generate_sample_feedbacks()

    # データベースに保存
    generator.save_feedbacks(feedbacks)

    # サマリー表示
    generator.print_summary(feedbacks)

    print("=" * 70)
    print("✅ サンプルフィードバック生成が完了しました")
    print("=" * 70)
    print()
    print("次のステップ:")
    print("  1. フィードバック内容確認:")
    print(f"     python3 {Path(__file__).parent}/analyze_feedback.py --summary")
    print()
    print("  2. スコア調整実行:")
    print(f"     python3 {Path(__file__).parent}/tune_evaluation_criteria.py")
    print()


if __name__ == "__main__":
    main()
