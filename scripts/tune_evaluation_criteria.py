#!/usr/bin/env python3
"""
MCP拡張機能評価基準チューニングツール

Phase 4 Task 3: 評価基準チューニング手法の設計と実装
フィードバックデータを活用して評価スコアを調整し、自動承認精度を向上
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import argparse
import statistics


class EvaluationCriteriaTuner:
    """評価基準チューニングクラス"""

    def __init__(
        self,
        candidates_path: Optional[Path] = None,
        feedback_db_path: Optional[Path] = None
    ):
        """
        初期化

        Args:
            candidates_path: 候補データJSONファイルパス
            feedback_db_path: フィードバックSQLiteデータベースパス
        """
        if candidates_path is None:
            candidates_path = Path(__file__).parent.parent / ".sre" / "discovery" / "cache" / "candidates.json"

        if feedback_db_path is None:
            feedback_db_path = Path(__file__).parent.parent / ".sre" / "discovery" / "cache" / "feedback.db"

        self.candidates_path = candidates_path
        self.feedback_db_path = feedback_db_path

        # データロード
        self.candidates = self._load_candidates()
        self.feedback_exists = self.feedback_db_path.exists()

    def _load_candidates(self) -> List[Dict[str, Any]]:
        """候補データをロード"""
        if not self.candidates_path.exists():
            raise FileNotFoundError(f"Candidates file not found: {self.candidates_path}")

        with open(self.candidates_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("candidates", [])

    def _get_feedback_for_extension(self, extension_id: str) -> List[Dict[str, Any]]:
        """
        特定拡張機能のフィードバックを取得

        Args:
            extension_id: 拡張機能ID

        Returns:
            フィードバックデータのリスト
        """
        if not self.feedback_exists:
            return []

        conn = sqlite3.connect(self.feedback_db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM feedback
            WHERE extension_id = ?
            ORDER BY timestamp DESC
        """, (extension_id,))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def calculate_feedback_based_score(self, feedback_list: List[Dict[str, Any]]) -> Optional[float]:
        """
        フィードバックベーススコアを算出（1-5 Likert → 0-100スケール正規化）

        Args:
            feedback_list: フィードバックデータのリスト

        Returns:
            フィードバックベーススコア（0-100）、フィードバックがない場合はNone
        """
        if not feedback_list:
            return None

        # 5次元の平均を算出
        dimensions = [
            "installation_experience",
            "functionality_satisfaction",
            "performance_rating",
            "security_confidence",
            "documentation_quality"
        ]

        all_scores = []
        for feedback in feedback_list:
            dim_scores = []
            for dim in dimensions:
                if feedback.get(dim) is not None:
                    dim_scores.append(feedback[dim])

            if dim_scores:
                # 各フィードバックの平均スコア
                avg_score = statistics.mean(dim_scores)
                all_scores.append(avg_score)

        if not all_scores:
            return None

        # 全フィードバックの平均を0-100スケールに正規化
        feedback_avg = statistics.mean(all_scores)
        normalized_score = (feedback_avg / 5.0) * 100

        return round(normalized_score, 2)

    def calculate_integrated_score(
        self,
        metadata_score: float,
        feedback_score: Optional[float],
        metadata_weight: float = 0.7,
        feedback_weight: float = 0.3
    ) -> float:
        """
        メタデータスコアとフィードバックスコアの統合

        Args:
            metadata_score: メタデータベーススコア（0-100）
            feedback_score: フィードバックベーススコア（0-100）、Noneの場合はメタデータのみ
            metadata_weight: メタデータの重み（デフォルト: 0.7 = 70%）
            feedback_weight: フィードバックの重み（デフォルト: 0.3 = 30%）

        Returns:
            統合スコア（0-100）
        """
        if feedback_score is None:
            # フィードバックがない場合はメタデータスコアのみ
            return metadata_score

        # 統合スコア算出
        integrated_score = (metadata_score * metadata_weight) + (feedback_score * feedback_weight)

        return round(integrated_score, 2)

    def tune_all_candidates(
        self,
        metadata_weight: float = 0.7,
        feedback_weight: float = 0.3,
        new_quality_threshold: int = 70,
        new_security_threshold: int = 70
    ) -> Dict[str, Any]:
        """
        全候補のスコアチューニングを実行

        Args:
            metadata_weight: メタデータの重み（0.7 = 70%）
            feedback_weight: フィードバックの重み（0.3 = 30%）
            new_quality_threshold: 新しい品質スコア閾値
            new_security_threshold: 新しいセキュリティスコア閾値

        Returns:
            チューニング結果サマリー
        """
        results = {
            "total_candidates": len(self.candidates),
            "candidates_with_feedback": 0,
            "score_changes": [],
            "status_changes": [],
            "before_stats": {
                "approved": 0,
                "manual_review": 0
            },
            "after_stats": {
                "approved": 0,
                "manual_review": 0
            },
            "timestamp": datetime.now().isoformat()
        }

        # Before統計
        for candidate in self.candidates:
            if candidate.get("status") == "approved":
                results["before_stats"]["approved"] += 1
            else:
                results["before_stats"]["manual_review"] += 1

        # スコアチューニング実行
        for candidate in self.candidates:
            extension_id = candidate["extension_id"]
            extension_name = candidate["name"]

            # 現在のスコア
            old_quality_score = candidate.get("quality_score", 0)
            old_security_score = candidate.get("security_score", 0)
            old_status = candidate.get("status", "evaluating")

            # フィードバック取得
            feedback_list = self._get_feedback_for_extension(extension_id)

            if feedback_list:
                results["candidates_with_feedback"] += 1

                # フィードバックスコア算出
                feedback_score = self.calculate_feedback_based_score(feedback_list)

                # 統合スコア算出
                new_quality_score = self.calculate_integrated_score(
                    old_quality_score,
                    feedback_score,
                    metadata_weight,
                    feedback_weight
                )

                # セキュリティスコアもフィードバックのsecurity_confidenceで調整
                security_feedback_scores = [
                    (f["security_confidence"] / 5.0) * 100
                    for f in feedback_list
                    if f.get("security_confidence") is not None
                ]

                if security_feedback_scores:
                    avg_security_feedback = statistics.mean(security_feedback_scores)
                    new_security_score = self.calculate_integrated_score(
                        old_security_score,
                        avg_security_feedback,
                        metadata_weight,
                        feedback_weight
                    )
                else:
                    new_security_score = old_security_score

                # スコア更新
                candidate["quality_score"] = new_quality_score
                candidate["security_score"] = new_security_score

                # スコア変更記録
                results["score_changes"].append({
                    "extension_id": extension_id,
                    "extension_name": extension_name,
                    "quality_score_change": {
                        "old": old_quality_score,
                        "new": new_quality_score,
                        "delta": round(new_quality_score - old_quality_score, 2)
                    },
                    "security_score_change": {
                        "old": old_security_score,
                        "new": new_security_score,
                        "delta": round(new_security_score - old_security_score, 2)
                    },
                    "feedback_count": len(feedback_list)
                })

            # 新しい閾値で承認判定を再実行
            new_status = self._determine_status(
                candidate["quality_score"],
                candidate["security_score"],
                new_quality_threshold,
                new_security_threshold
            )

            # ステータス変更があれば記録
            if new_status != old_status:
                candidate["status"] = new_status
                results["status_changes"].append({
                    "extension_id": extension_id,
                    "extension_name": extension_name,
                    "old_status": old_status,
                    "new_status": new_status,
                    "quality_score": candidate["quality_score"],
                    "security_score": candidate["security_score"]
                })

            # After統計
            if new_status == "approved":
                results["after_stats"]["approved"] += 1
            else:
                results["after_stats"]["manual_review"] += 1

        return results

    def _determine_status(
        self,
        quality_score: float,
        security_score: float,
        quality_threshold: int,
        security_threshold: int
    ) -> str:
        """
        スコアに基づいてステータスを判定

        Args:
            quality_score: 品質スコア
            security_score: セキュリティスコア
            quality_threshold: 品質スコア閾値
            security_threshold: セキュリティスコア閾値

        Returns:
            ステータス（"approved" または "evaluating"）
        """
        if quality_score >= quality_threshold and security_score >= security_threshold:
            return "approved"
        else:
            return "evaluating"

    def save_tuned_candidates(self, output_path: Optional[Path] = None) -> Path:
        """
        チューニング後の候補データを保存

        Args:
            output_path: 出力ファイルパス（未指定時は元ファイルを上書き）

        Returns:
            出力ファイルパス
        """
        if output_path is None:
            output_path = self.candidates_path

        # 既存のJSONフォーマットを保持
        with open(self.candidates_path, "r", encoding="utf-8") as f:
            original_data = json.load(f)

        # candidatesを更新
        original_data["candidates"] = self.candidates

        # タイムスタンプ更新
        original_data["last_tuned"] = datetime.now().isoformat()

        # 保存
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(original_data, f, indent=2, ensure_ascii=False)

        return output_path

    def export_tuning_report(self, results: Dict[str, Any], output_path: Optional[Path] = None) -> Path:
        """
        チューニング結果レポートをJSON形式でエクスポート

        Args:
            results: チューニング結果
            output_path: 出力ファイルパス

        Returns:
            出力ファイルパス
        """
        if output_path is None:
            output_path = self.candidates_path.parent / "tuning_report.json"

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        return output_path


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="MCP拡張機能評価基準チューニングツール"
    )
    parser.add_argument(
        "--candidates",
        type=Path,
        help="候補データJSONファイルパス（デフォルト: .sre/discovery/cache/candidates.json）"
    )
    parser.add_argument(
        "--feedback-db",
        type=Path,
        help="フィードバックSQLiteデータベースパス（デフォルト: .sre/discovery/cache/feedback.db）"
    )
    parser.add_argument(
        "--metadata-weight",
        type=float,
        default=0.7,
        help="メタデータスコアの重み（デフォルト: 0.7 = 70%%）"
    )
    parser.add_argument(
        "--feedback-weight",
        type=float,
        default=0.3,
        help="フィードバックスコアの重み（デフォルト: 0.3 = 30%%）"
    )
    parser.add_argument(
        "--quality-threshold",
        type=int,
        default=70,
        help="品質スコア閾値（デフォルト: 70）"
    )
    parser.add_argument(
        "--security-threshold",
        type=int,
        default=70,
        help="セキュリティスコア閾値（デフォルト: 70）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="テスト実行（候補データを更新しない）"
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="レポート出力先（デフォルト: .sre/discovery/cache/tuning_report.json）"
    )

    args = parser.parse_args()

    # バリデーション
    if args.metadata_weight + args.feedback_weight != 1.0:
        print(f"❌ エラー: メタデータ重み（{args.metadata_weight}）とフィードバック重み（{args.feedback_weight}）の合計は1.0である必要があります")
        return

    # チューニング実行
    tuner = EvaluationCriteriaTuner(
        candidates_path=args.candidates,
        feedback_db_path=args.feedback_db
    )

    print()
    print("=" * 70)
    print("MCP拡張機能評価基準チューニング")
    print("=" * 70)
    print()
    print(f"総候補数: {len(tuner.candidates)} 件")
    print(f"フィードバックDB: {tuner.feedback_db_path}")
    print(f"フィードバック有無: {'✅ 存在' if tuner.feedback_exists else '❌ 未作成'}")
    print()
    print(f"チューニングパラメータ:")
    print(f"  - メタデータ重み: {args.metadata_weight * 100:.0f}%")
    print(f"  - フィードバック重み: {args.feedback_weight * 100:.0f}%")
    print(f"  - 品質スコア閾値: {args.quality_threshold}")
    print(f"  - セキュリティスコア閾値: {args.security_threshold}")
    print()

    # チューニング実行
    results = tuner.tune_all_candidates(
        metadata_weight=args.metadata_weight,
        feedback_weight=args.feedback_weight,
        new_quality_threshold=args.quality_threshold,
        new_security_threshold=args.security_threshold
    )

    # 結果表示
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("チューニング結果サマリー")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()
    print(f"フィードバック適用候補数: {results['candidates_with_feedback']} / {results['total_candidates']} 件")
    print()
    print("Before（チューニング前）:")
    print(f"  ✅ 自動承認: {results['before_stats']['approved']} 件 ({results['before_stats']['approved'] / results['total_candidates'] * 100:.1f}%)")
    print(f"  ⚠️  手動レビュー: {results['before_stats']['manual_review']} 件 ({results['before_stats']['manual_review'] / results['total_candidates'] * 100:.1f}%)")
    print()
    print("After（チューニング後）:")
    print(f"  ✅ 自動承認: {results['after_stats']['approved']} 件 ({results['after_stats']['approved'] / results['total_candidates'] * 100:.1f}%)")
    print(f"  ⚠️  手動レビュー: {results['after_stats']['manual_review']} 件 ({results['after_stats']['manual_review'] / results['total_candidates'] * 100:.1f}%)")
    print()

    # 改善効果
    approval_increase = results['after_stats']['approved'] - results['before_stats']['approved']
    if approval_increase > 0:
        print(f"🎉 改善効果: +{approval_increase} 件の自動承認候補が追加されました！")
    elif approval_increase < 0:
        print(f"⚠️  注意: {abs(approval_increase)} 件の自動承認候補が削減されました（精度向上のため）")
    else:
        print("ℹ️  現時点ではフィードバックデータが不足しているため、スコア変更はありませんでした")

    print()

    # スコア変更詳細（上位5件）
    if results["score_changes"]:
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("スコア変更詳細（上位5件）")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()

        # 品質スコア変動が大きい順にソート
        sorted_changes = sorted(
            results["score_changes"],
            key=lambda x: abs(x["quality_score_change"]["delta"]),
            reverse=True
        )

        for i, change in enumerate(sorted_changes[:5], 1):
            print(f"{i}. {change['extension_name']}")
            print(f"   品質スコア: {change['quality_score_change']['old']:.2f} → {change['quality_score_change']['new']:.2f} (Δ{change['quality_score_change']['delta']:+.2f})")
            print(f"   セキュリティスコア: {change['security_score_change']['old']:.2f} → {change['security_score_change']['new']:.2f} (Δ{change['security_score_change']['delta']:+.2f})")
            print(f"   フィードバック数: {change['feedback_count']} 件")
            print()

    # ステータス変更詳細
    if results["status_changes"]:
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("ステータス変更詳細")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()

        for change in results["status_changes"]:
            status_emoji = "✅" if change["new_status"] == "approved" else "⚠️ "
            print(f"{status_emoji} {change['extension_name']}")
            print(f"   ステータス: {change['old_status']} → {change['new_status']}")
            print(f"   品質スコア: {change['quality_score']:.2f}")
            print(f"   セキュリティスコア: {change['security_score']:.2f}")
            print()

    # 保存処理
    if not args.dry_run:
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("データ保存")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()

        # 候補データ保存
        saved_path = tuner.save_tuned_candidates()
        print(f"✅ チューニング後の候補データを保存しました: {saved_path}")

        # レポート保存
        report_path = tuner.export_tuning_report(results, output_path=args.report)
        print(f"✅ チューニングレポートを保存しました: {report_path}")
        print()
    else:
        print()
        print("ℹ️  Dry Run モード: データは保存されませんでした")
        print()

    print("=" * 70)
    print("チューニング完了")
    print("=" * 70)
    print()


if __name__ == "__main__":
    main()
