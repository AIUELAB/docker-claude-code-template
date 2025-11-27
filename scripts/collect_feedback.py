#!/usr/bin/env python3
"""
MCP拡張機能フィードバック収集スクリプト

Phase 4 Task 2: フィードバック収集メカニズム
ユーザーからの実戦フィードバックを収集し、評価基準の改善に活用
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import argparse


class FeedbackCollector:
    """フィードバック収集・管理クラス"""

    def __init__(self, db_path: Optional[Path] = None):
        """
        初期化

        Args:
            db_path: SQLiteデータベースファイルパス（未指定時はデフォルト）
        """
        if db_path is None:
            db_path = Path(__file__).parent.parent / ".sre" / "discovery" / "cache" / "feedback.db"

        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # データベース初期化
        self._init_database()

    def _init_database(self):
        """データベーステーブルの初期化"""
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

        # インデックス作成
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_extension_id
            ON feedback(extension_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_timestamp
            ON feedback(timestamp)
        """)

        conn.commit()
        conn.close()

    def collect_feedback_interactive(self) -> Dict[str, Any]:
        """
        対話的にフィードバックを収集

        Returns:
            収集したフィードバックデータ
        """
        print("=" * 70)
        print("MCP拡張機能 フィードバック収集")
        print("=" * 70)
        print()

        # 拡張機能情報
        print("📦 拡張機能情報")
        extension_id = input("拡張機能ID（例: ms-azuretools.vscode-azure-mcp-server）: ").strip()
        extension_name = input("拡張機能名: ").strip()
        publisher = input("パブリッシャー名: ").strip()
        print()

        # ユーザー情報（オプション）
        print("👤 ユーザー情報（任意）")
        user_id = input("ユーザーID/メールアドレス（任意、Enter でスキップ）: ").strip() or None
        print()

        # 5段階評価
        print("⭐ 評価（1-5の5段階評価、5が最高）")
        print()

        installation_experience = self._get_rating_input(
            "インストール体験（スムーズにインストールできましたか？）"
        )

        functionality_satisfaction = self._get_rating_input(
            "機能満足度（期待した機能が提供されていますか？）"
        )

        performance_rating = self._get_rating_input(
            "パフォーマンス（動作速度に問題はありませんか？）"
        )

        security_confidence = self._get_rating_input(
            "セキュリティ信頼度（セキュリティ上の懸念はありませんか？）"
        )

        documentation_quality = self._get_rating_input(
            "ドキュメント品質（ガイドは十分でしたか？）"
        )

        # 総合評価
        overall_rating = (
            installation_experience +
            functionality_satisfaction +
            performance_rating +
            security_confidence +
            documentation_quality
        ) / 5.0

        print()
        print(f"📊 総合評価: {overall_rating:.2f} / 5.0")
        print()

        # 推奨度
        would_recommend_input = input("この拡張機能を他の人に推奨しますか？ (y/n): ").strip().lower()
        would_recommend = would_recommend_input in ["y", "yes", "はい", "推奨"]
        print()

        # 自由記述
        print("💬 自由記述（任意）")
        print()
        positive_feedback = input("良かった点: ").strip() or None
        negative_feedback = input("改善が必要な点: ").strip() or None
        suggestions = input("提案・要望: ").strip() or None
        print()

        # フィードバックデータ構築
        feedback_data = {
            "extension_id": extension_id,
            "extension_name": extension_name,
            "publisher": publisher,
            "user_id": user_id,
            "timestamp": datetime.now().isoformat(),
            "installation_experience": installation_experience,
            "functionality_satisfaction": functionality_satisfaction,
            "performance_rating": performance_rating,
            "security_confidence": security_confidence,
            "documentation_quality": documentation_quality,
            "positive_feedback": positive_feedback,
            "negative_feedback": negative_feedback,
            "suggestions": suggestions,
            "would_recommend": would_recommend,
            "overall_rating": overall_rating,
        }

        return feedback_data

    def _get_rating_input(self, prompt: str) -> int:
        """
        1-5の評価入力を取得

        Args:
            prompt: 質問文

        Returns:
            1-5の評価値
        """
        while True:
            try:
                rating = int(input(f"  {prompt} (1-5): ").strip())
                if 1 <= rating <= 5:
                    return rating
                else:
                    print("  ❌ 1-5の範囲で入力してください")
            except ValueError:
                print("  ❌ 数値を入力してください")

    def save_feedback(self, feedback_data: Dict[str, Any]):
        """
        フィードバックをデータベースに保存

        Args:
            feedback_data: フィードバックデータ
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 拡張機能マスター更新
        cursor.execute("""
            INSERT OR REPLACE INTO extensions (
                extension_id, extension_name, publisher, last_updated
            ) VALUES (?, ?, ?, ?)
        """, (
            feedback_data["extension_id"],
            feedback_data["extension_name"],
            feedback_data["publisher"],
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
            feedback_data["extension_id"],
            feedback_data["extension_name"],
            feedback_data["publisher"],
            feedback_data["user_id"],
            feedback_data["installation_experience"],
            feedback_data["functionality_satisfaction"],
            feedback_data["performance_rating"],
            feedback_data["security_confidence"],
            feedback_data["documentation_quality"],
            feedback_data["positive_feedback"],
            feedback_data["negative_feedback"],
            feedback_data["suggestions"],
            feedback_data["would_recommend"],
            feedback_data["overall_rating"],
        ))

        conn.commit()
        conn.close()

        print()
        print("=" * 70)
        print("✅ フィードバックを保存しました")
        print("=" * 70)
        print()
        print(f"保存先: {self.db_path}")
        print(f"拡張機能: {feedback_data['extension_name']} ({feedback_data['extension_id']})")
        print(f"総合評価: {feedback_data['overall_rating']:.2f} / 5.0")
        print()

    def get_feedback_summary(self, extension_id: Optional[str] = None) -> Dict[str, Any]:
        """
        フィードバックサマリーを取得

        Args:
            extension_id: 拡張機能ID（未指定時は全体）

        Returns:
            サマリーデータ
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if extension_id:
            # 特定拡張機能のサマリー
            cursor.execute("""
                SELECT
                    COUNT(*) as total_feedback,
                    AVG(installation_experience) as avg_installation,
                    AVG(functionality_satisfaction) as avg_functionality,
                    AVG(performance_rating) as avg_performance,
                    AVG(security_confidence) as avg_security,
                    AVG(documentation_quality) as avg_documentation,
                    AVG(overall_rating) as avg_overall,
                    SUM(CASE WHEN would_recommend = 1 THEN 1 ELSE 0 END) as recommend_count
                FROM feedback
                WHERE extension_id = ?
            """, (extension_id,))
        else:
            # 全体サマリー
            cursor.execute("""
                SELECT
                    COUNT(*) as total_feedback,
                    AVG(installation_experience) as avg_installation,
                    AVG(functionality_satisfaction) as avg_functionality,
                    AVG(performance_rating) as avg_performance,
                    AVG(security_confidence) as avg_security,
                    AVG(documentation_quality) as avg_documentation,
                    AVG(overall_rating) as avg_overall,
                    SUM(CASE WHEN would_recommend = 1 THEN 1 ELSE 0 END) as recommend_count
                FROM feedback
            """)

        result = cursor.fetchone()
        conn.close()

        if result and result[0] > 0:
            return {
                "total_feedback": result[0],
                "avg_installation_experience": round(result[1], 2),
                "avg_functionality_satisfaction": round(result[2], 2),
                "avg_performance_rating": round(result[3], 2),
                "avg_security_confidence": round(result[4], 2),
                "avg_documentation_quality": round(result[5], 2),
                "avg_overall_rating": round(result[6], 2),
                "recommend_count": result[7],
                "recommendation_rate": round(result[7] / result[0] * 100, 1) if result[0] > 0 else 0.0,
            }
        else:
            return {
                "total_feedback": 0,
                "message": "フィードバックがありません",
            }

    def export_feedback_json(self, output_path: Optional[Path] = None) -> Path:
        """
        フィードバックをJSON形式でエクスポート

        Args:
            output_path: 出力ファイルパス（未指定時はデフォルト）

        Returns:
            出力ファイルパス
        """
        if output_path is None:
            output_path = self.db_path.parent / "feedback_export.json"

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 全フィードバック取得
        cursor.execute("SELECT * FROM feedback ORDER BY timestamp DESC")
        rows = cursor.fetchall()

        feedback_list = [dict(row) for row in rows]

        # サマリー取得
        summary = self.get_feedback_summary()

        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "total_feedback": len(feedback_list),
            "summary": summary,
            "feedback": feedback_list,
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        conn.close()

        print(f"✅ フィードバックをエクスポートしました: {output_path}")

        return output_path


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="MCP拡張機能フィードバック収集ツール"
    )
    parser.add_argument(
        "--db",
        type=Path,
        help="SQLiteデータベースファイルパス（デフォルト: .sre/discovery/cache/feedback.db）"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="フィードバックサマリーを表示"
    )
    parser.add_argument(
        "--export",
        type=Path,
        nargs="?",
        const="auto",
        help="フィードバックをJSON形式でエクスポート"
    )
    parser.add_argument(
        "--extension-id",
        type=str,
        help="特定の拡張機能IDでフィルタ"
    )

    args = parser.parse_args()

    collector = FeedbackCollector(db_path=args.db)

    if args.summary:
        # サマリー表示
        summary = collector.get_feedback_summary(extension_id=args.extension_id)

        print()
        print("=" * 70)
        print("📊 フィードバックサマリー")
        print("=" * 70)
        print()

        if summary.get("total_feedback", 0) > 0:
            print(f"総フィードバック数: {summary['total_feedback']} 件")
            print()
            print("平均評価:")
            print(f"  インストール体験: {summary['avg_installation_experience']:.2f} / 5.0")
            print(f"  機能満足度: {summary['avg_functionality_satisfaction']:.2f} / 5.0")
            print(f"  パフォーマンス: {summary['avg_performance_rating']:.2f} / 5.0")
            print(f"  セキュリティ信頼度: {summary['avg_security_confidence']:.2f} / 5.0")
            print(f"  ドキュメント品質: {summary['avg_documentation_quality']:.2f} / 5.0")
            print()
            print(f"総合評価: {summary['avg_overall_rating']:.2f} / 5.0")
            print(f"推奨率: {summary['recommendation_rate']:.1f}% ({summary['recommend_count']}/{summary['total_feedback']})")
        else:
            print(summary.get("message", "フィードバックがありません"))

        print()

    elif args.export:
        # エクスポート
        output_path = None if args.export == "auto" else args.export
        collector.export_feedback_json(output_path=output_path)

    else:
        # 対話的フィードバック収集
        feedback_data = collector.collect_feedback_interactive()
        collector.save_feedback(feedback_data)


if __name__ == "__main__":
    main()
