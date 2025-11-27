#!/usr/bin/env python3
"""
MCP拡張機能フィードバック分析ツール

Phase 4 Task 2: フィードバック分析ツール実装
収集したフィードバックデータを分析し、評価基準の改善提案を生成
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import argparse
import statistics
from collections import defaultdict


class FeedbackAnalyzer:
    """フィードバック分析クラス"""

    def __init__(self, db_path: Optional[Path] = None):
        """
        初期化

        Args:
            db_path: SQLiteデータベースファイルパス（未指定時はデフォルト）
        """
        if db_path is None:
            db_path = Path(__file__).parent.parent / ".sre" / "discovery" / "cache" / "feedback.db"

        self.db_path = db_path

        if not self.db_path.exists():
            raise FileNotFoundError(f"Feedback database not found: {self.db_path}")

    def get_all_feedback(self) -> List[Dict[str, Any]]:
        """
        全フィードバックデータを取得

        Returns:
            フィードバックデータのリスト
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                f.*,
                e.current_quality_score,
                e.current_security_score
            FROM feedback f
            LEFT JOIN extensions e ON f.extension_id = e.extension_id
            ORDER BY f.timestamp DESC
        """)

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def calculate_satisfaction_distribution(self) -> Dict[str, Any]:
        """
        満足度分布を計算

        Returns:
            各評価項目の分布統計
        """
        feedback_list = self.get_all_feedback()

        if not feedback_list:
            return {"error": "フィードバックデータがありません"}

        dimensions = [
            "installation_experience",
            "functionality_satisfaction",
            "performance_rating",
            "security_confidence",
            "documentation_quality",
            "overall_rating"
        ]

        distribution = {}

        for dim in dimensions:
            values = [f[dim] for f in feedback_list if f.get(dim) is not None]

            if values:
                distribution[dim] = {
                    "mean": round(statistics.mean(values), 2),
                    "median": round(statistics.median(values), 2),
                    "stdev": round(statistics.stdev(values), 2) if len(values) > 1 else 0.0,
                    "min": min(values),
                    "max": max(values),
                    "count": len(values),
                    "percentile_25": round(statistics.quantiles(values, n=4)[0], 2) if len(values) >= 4 else None,
                    "percentile_75": round(statistics.quantiles(values, n=4)[2], 2) if len(values) >= 4 else None,
                }

        return distribution

    def compare_feedback_vs_scores(self) -> Dict[str, Any]:
        """
        ユーザーフィードバックと現行スコアの比較分析

        Returns:
            比較分析結果
        """
        feedback_list = self.get_all_feedback()

        if not feedback_list:
            return {"error": "フィードバックデータがありません"}

        # 拡張機能ごとにグループ化
        extension_comparison = defaultdict(lambda: {
            "feedback_count": 0,
            "avg_overall_rating": 0.0,
            "current_quality_score": None,
            "current_security_score": None,
            "feedback_ratings": []
        })

        for f in feedback_list:
            ext_id = f["extension_id"]
            extension_comparison[ext_id]["feedback_count"] += 1
            extension_comparison[ext_id]["feedback_ratings"].append(f["overall_rating"])
            extension_comparison[ext_id]["current_quality_score"] = f.get("current_quality_score")
            extension_comparison[ext_id]["current_security_score"] = f.get("current_security_score")

        # 平均計算
        for ext_id, data in extension_comparison.items():
            data["avg_overall_rating"] = round(
                statistics.mean(data["feedback_ratings"]),
                2
            )

            # 正規化（1-5スケール → 0-100スケール）
            data["normalized_feedback_score"] = round(
                (data["avg_overall_rating"] / 5.0) * 100,
                2
            )

        # 差分分析
        discrepancies = []

        for ext_id, data in extension_comparison.items():
            if data["current_quality_score"] is not None:
                quality_diff = data["normalized_feedback_score"] - data["current_quality_score"]

                if abs(quality_diff) > 10:  # 10点以上の差
                    discrepancies.append({
                        "extension_id": ext_id,
                        "feedback_score": data["normalized_feedback_score"],
                        "current_quality_score": data["current_quality_score"],
                        "difference": round(quality_diff, 2),
                        "feedback_count": data["feedback_count"],
                        "severity": "high" if abs(quality_diff) > 20 else "medium"
                    })

        # ソート（差分の大きい順）
        discrepancies.sort(key=lambda x: abs(x["difference"]), reverse=True)

        return {
            "extension_comparison": dict(extension_comparison),
            "discrepancies": discrepancies,
            "summary": {
                "total_extensions": len(extension_comparison),
                "high_discrepancy_count": sum(1 for d in discrepancies if d["severity"] == "high"),
                "medium_discrepancy_count": sum(1 for d in discrepancies if d["severity"] == "medium")
            }
        }

    def identify_scoring_issues(self) -> Dict[str, Any]:
        """
        評価基準の問題を特定

        Returns:
            評価基準の問題点と改善提案
        """
        comparison_result = self.compare_feedback_vs_scores()

        if "error" in comparison_result:
            return comparison_result

        issues = []

        # 高差分拡張機能の分析
        for discrepancy in comparison_result["discrepancies"]:
            if discrepancy["severity"] == "high":
                if discrepancy["difference"] > 0:
                    # フィードバックの方が高い → 現行スコアが過小評価
                    issues.append({
                        "issue_type": "undervalued",
                        "extension_id": discrepancy["extension_id"],
                        "description": f"ユーザー満足度が高い（{discrepancy['feedback_score']:.0f}点）のに、"
                                     f"現行スコアが低い（{discrepancy['current_quality_score']:.0f}点）",
                        "recommendation": "Quality Scoreの算出基準を見直し、ユーザー満足度を重視する配点に調整",
                        "difference": discrepancy["difference"],
                        "feedback_count": discrepancy["feedback_count"]
                    })
                else:
                    # 現行スコアの方が高い → フィードバックが低い（期待外れ）
                    issues.append({
                        "issue_type": "overvalued",
                        "extension_id": discrepancy["extension_id"],
                        "description": f"現行スコアが高い（{discrepancy['current_quality_score']:.0f}点）のに、"
                                     f"ユーザー満足度が低い（{discrepancy['feedback_score']:.0f}点）",
                        "recommendation": "メタデータベースのスコアリングに限界。実際の使用感を反映する評価項目追加を検討",
                        "difference": abs(discrepancy["difference"]),
                        "feedback_count": discrepancy["feedback_count"]
                    })

        # 推奨事項のサマリー
        recommendations = []

        if sum(1 for i in issues if i["issue_type"] == "undervalued") > 0:
            recommendations.append({
                "priority": "high",
                "category": "scoring_algorithm",
                "recommendation": "ユーザーフィードバックを直接スコアリング項目に追加することを検討",
                "details": "現行のメタデータベーススコアリングは、実際の使用体験を反映しきれていない可能性"
            })

        if sum(1 for i in issues if i["issue_type"] == "overvalued") > 0:
            recommendations.append({
                "priority": "medium",
                "category": "validation",
                "recommendation": "高スコア拡張機能に対して、実際のフィードバック収集を優先的に実施",
                "details": "インストール数やレーティングだけでは品質を正確に評価できないケースがある"
            })

        return {
            "issues": issues,
            "recommendations": recommendations,
            "summary": {
                "total_issues": len(issues),
                "undervalued_count": sum(1 for i in issues if i["issue_type"] == "undervalued"),
                "overvalued_count": sum(1 for i in issues if i["issue_type"] == "overvalued")
            }
        }

    def suggest_threshold_adjustments(self) -> Dict[str, Any]:
        """
        自動承認閾値の調整案を提案

        Returns:
            閾値調整の提案
        """
        distribution = self.calculate_satisfaction_distribution()

        if "error" in distribution:
            return distribution

        current_thresholds = {
            "quality_score": 70,
            "security_score": 70,
            "combined_score": 140
        }

        # フィードバック平均から逆算した推奨閾値
        overall_mean = distribution["overall_rating"]["mean"]
        overall_median = distribution["overall_rating"]["median"]

        # 1-5スケール → 0-100スケール変換
        normalized_mean = (overall_mean / 5.0) * 100
        normalized_median = (overall_median / 5.0) * 100

        # 提案: 平均-1σをQualityスコア閾値とする
        overall_stdev = distribution["overall_rating"]["stdev"]
        suggested_quality_threshold = round(
            ((overall_mean - overall_stdev) / 5.0) * 100,
            0
        )

        # Securityスコアは現状維持（ユーザーフィードバックでは測定困難）
        suggested_security_threshold = current_thresholds["security_score"]

        suggestions = {
            "current_thresholds": current_thresholds,
            "suggested_thresholds": {
                "quality_score": max(50, min(90, suggested_quality_threshold)),  # 50-90の範囲に制限
                "security_score": suggested_security_threshold,
                "combined_score": max(50, min(90, suggested_quality_threshold)) + suggested_security_threshold
            },
            "analysis": {
                "user_feedback_mean": round(normalized_mean, 2),
                "user_feedback_median": round(normalized_median, 2),
                "recommendation": f"ユーザー満足度の平均は{normalized_mean:.1f}点。"
                                f"現行の閾値70点は{'妥当' if 60 <= normalized_mean <= 80 else '調整が必要'}。"
            }
        }

        return suggestions

    def generate_comprehensive_report(self) -> Dict[str, Any]:
        """
        包括的な分析レポートを生成

        Returns:
            包括的分析レポート
        """
        feedback_list = self.get_all_feedback()

        if not feedback_list:
            return {"error": "フィードバックデータがありません"}

        # 各種分析を実行
        distribution = self.calculate_satisfaction_distribution()
        comparison = self.compare_feedback_vs_scores()
        scoring_issues = self.identify_scoring_issues()
        threshold_suggestions = self.suggest_threshold_adjustments()

        # サマリー統計
        total_feedback = len(feedback_list)
        recommend_count = sum(1 for f in feedback_list if f.get("would_recommend"))
        recommendation_rate = round((recommend_count / total_feedback) * 100, 1) if total_feedback > 0 else 0.0

        report = {
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total_feedback": total_feedback,
                "total_extensions": len(set(f["extension_id"] for f in feedback_list)),
                "recommendation_rate": recommendation_rate,
                "avg_overall_rating": distribution["overall_rating"]["mean"],
            },
            "satisfaction_distribution": distribution,
            "feedback_vs_scores_comparison": comparison,
            "scoring_issues": scoring_issues,
            "threshold_adjustment_suggestions": threshold_suggestions,
        }

        return report

    def export_report_json(self, output_path: Optional[Path] = None) -> Path:
        """
        分析レポートをJSON形式でエクスポート

        Args:
            output_path: 出力ファイルパス（未指定時はデフォルト）

        Returns:
            出力ファイルパス
        """
        if output_path is None:
            output_path = self.db_path.parent / f"feedback_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        report = self.generate_comprehensive_report()

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"✅ 分析レポートをエクスポートしました: {output_path}")

        return output_path

    def print_summary(self):
        """
        分析サマリーをコンソールに表示
        """
        report = self.generate_comprehensive_report()

        if "error" in report:
            print(f"❌ エラー: {report['error']}")
            return

        print()
        print("=" * 70)
        print("📊 MCP拡張機能フィードバック分析サマリー")
        print("=" * 70)
        print()

        # サマリー統計
        summary = report["summary"]
        print(f"総フィードバック数: {summary['total_feedback']} 件")
        print(f"評価対象拡張機能: {summary['total_extensions']} 件")
        print(f"推奨率: {summary['recommendation_rate']}%")
        print(f"平均総合評価: {summary['avg_overall_rating']:.2f} / 5.0")
        print()

        # 満足度分布
        print("📈 満足度分布:")
        print()
        dist = report["satisfaction_distribution"]

        dimension_labels = {
            "installation_experience": "インストール体験",
            "functionality_satisfaction": "機能満足度",
            "performance_rating": "パフォーマンス",
            "security_confidence": "セキュリティ信頼度",
            "documentation_quality": "ドキュメント品質",
            "overall_rating": "総合評価"
        }

        for dim, label in dimension_labels.items():
            if dim in dist:
                d = dist[dim]
                print(f"  {label}: 平均{d['mean']:.2f} (中央値{d['median']:.2f}, SD±{d['stdev']:.2f})")

        print()

        # 評価基準の問題
        issues = report["scoring_issues"]
        print("🔍 評価基準の問題点:")
        print()

        if issues["summary"]["total_issues"] > 0:
            print(f"  検出された問題: {issues['summary']['total_issues']} 件")
            print(f"    - 過小評価: {issues['summary']['undervalued_count']} 件")
            print(f"    - 過大評価: {issues['summary']['overvalued_count']} 件")
            print()

            print("  主要な問題（上位3件）:")
            for i, issue in enumerate(issues["issues"][:3], 1):
                print(f"    {i}. {issue['description']}")
                print(f"       → 推奨: {issue['recommendation']}")
            print()

            print("  推奨事項:")
            for i, rec in enumerate(issues["recommendations"], 1):
                print(f"    {i}. [{rec['priority'].upper()}] {rec['recommendation']}")
        else:
            print("  ✅ 重大な問題は検出されませんでした")

        print()

        # 閾値調整提案
        threshold = report["threshold_adjustment_suggestions"]
        print("🎯 自動承認閾値の調整提案:")
        print()
        print("  現行閾値:")
        print(f"    - Quality Score: {threshold['current_thresholds']['quality_score']} 点")
        print(f"    - Security Score: {threshold['current_thresholds']['security_score']} 点")
        print()
        print("  推奨閾値:")
        print(f"    - Quality Score: {threshold['suggested_thresholds']['quality_score']:.0f} 点")
        print(f"    - Security Score: {threshold['suggested_thresholds']['security_score']} 点")
        print()
        print(f"  分析: {threshold['analysis']['recommendation']}")
        print()

        print("=" * 70)
        print("✅ 分析完了")
        print("=" * 70)
        print()


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="MCP拡張機能フィードバック分析ツール"
    )
    parser.add_argument(
        "--db",
        type=Path,
        help="SQLiteデータベースファイルパス（デフォルト: .sre/discovery/cache/feedback.db）"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="分析サマリーを表示"
    )
    parser.add_argument(
        "--export",
        type=Path,
        nargs="?",
        const="auto",
        help="分析レポートをJSON形式でエクスポート"
    )
    parser.add_argument(
        "--full-report",
        action="store_true",
        help="包括的な分析レポートをJSON形式で出力"
    )

    args = parser.parse_args()

    try:
        analyzer = FeedbackAnalyzer(db_path=args.db)
    except FileNotFoundError as e:
        print(f"❌ エラー: {e}")
        print()
        print("フィードバックデータベースが見つかりません。")
        print("先にフィードバックを収集してください:")
        print("  python3 scripts/collect_feedback.py")
        return

    if args.summary:
        # サマリー表示
        analyzer.print_summary()

    elif args.export or args.full_report:
        # エクスポート
        output_path = None if args.export == "auto" else args.export
        analyzer.export_report_json(output_path=output_path)

    else:
        # デフォルト: サマリー表示
        analyzer.print_summary()


if __name__ == "__main__":
    main()
