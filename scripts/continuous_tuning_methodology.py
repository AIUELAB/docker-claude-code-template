#!/usr/bin/env python3
"""
継続的チューニング手法実装

Phase 4 Task 3 Subtask D: 継続的チューニング手法の確立
フィードバック蓄積に応じた動的な評価基準調整を実現
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import argparse


@dataclass
class DynamicWeightConfig:
    """動的重み付け設定"""
    min_feedback_count: int
    max_feedback_count: int
    metadata_weight: float
    feedback_weight: float
    confidence_level: str  # "low", "medium", "high", "very_high"


class ContinuousTuningEngine:
    """継続的チューニングエンジン"""

    # フィードバック蓄積閾値定義
    FEEDBACK_THRESHOLDS = {
        "minimum": 3,      # 最小サンプル数（信頼性確保）
        "recommended": 5,  # 推奨サンプル数（高信頼性）
        "ideal": 10,       # 理想サンプル数（統計的有意性）
        "optimal": 20,     # 最適サンプル数（最高精度）
    }

    # 動的重み付けテーブル
    DYNAMIC_WEIGHT_TABLE: List[DynamicWeightConfig] = [
        DynamicWeightConfig(0, 2, 0.90, 0.10, "low"),          # フィードバック不足
        DynamicWeightConfig(3, 4, 0.80, 0.20, "medium"),       # 最小閾値達成
        DynamicWeightConfig(5, 9, 0.70, 0.30, "high"),         # 推奨閾値達成
        DynamicWeightConfig(10, 19, 0.60, 0.40, "very_high"),  # 理想閾値達成
        DynamicWeightConfig(20, 9999, 0.50, 0.50, "very_high"), # 最適閾値達成
    ]

    def __init__(self,
                 feedback_db_path: Optional[Path] = None,
                 candidates_path: Optional[Path] = None,
                 config_path: Optional[Path] = None):
        """
        初期化

        Args:
            feedback_db_path: フィードバックデータベースパス
            candidates_path: 候補データJSONパス
            config_path: チューニング設定JSONパス
        """
        project_root = Path(__file__).parent.parent

        self.feedback_db_path = feedback_db_path or (
            project_root / ".sre" / "discovery" / "cache" / "feedback.db"
        )
        self.candidates_path = candidates_path or (
            project_root / ".sre" / "discovery" / "cache" / "candidates.json"
        )
        self.config_path = config_path or (
            project_root / ".sre" / "discovery" / "cache" / "tuning_config.json"
        )

        # 設定ロード
        self.config = self._load_or_create_config()

    def _load_or_create_config(self) -> Dict[str, Any]:
        """チューニング設定をロードまたは作成"""
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)

        # デフォルト設定
        default_config = {
            "version": "1.0.0",
            "created_at": datetime.now().isoformat(),
            "tuning_mode": "dynamic",  # "static" or "dynamic"
            "static_weights": {
                "metadata_weight": 0.70,
                "feedback_weight": 0.30
            },
            "dynamic_weights_enabled": True,
            "auto_adjust_thresholds": False,
            "review_cycle": {
                "monthly_analysis": True,
                "quarterly_review": True,
                "annual_optimization": True
            },
            "monitoring": {
                "track_feedback_collection": True,
                "track_score_changes": True,
                "track_approval_rate": True
            },
            "last_updated": datetime.now().isoformat()
        }

        # 設定保存
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(default_config, f, indent=2, ensure_ascii=False)

        return default_config

    def calculate_dynamic_weights(self, feedback_count: int) -> Tuple[float, float, str]:
        """
        フィードバック数に基づく動的重み計算

        Args:
            feedback_count: フィードバック件数

        Returns:
            (metadata_weight, feedback_weight, confidence_level)
        """
        for config in self.DYNAMIC_WEIGHT_TABLE:
            if config.min_feedback_count <= feedback_count <= config.max_feedback_count:
                return (
                    config.metadata_weight,
                    config.feedback_weight,
                    config.confidence_level
                )

        # フォールバック（デフォルト）
        return (0.70, 0.30, "medium")

    def get_feedback_statistics(self) -> Dict[str, Any]:
        """フィードバック収集状況の統計を取得"""
        if not self.feedback_db_path.exists():
            return {
                "total_feedback": 0,
                "unique_extensions": 0,
                "avg_feedback_per_extension": 0.0,
                "extensions_by_feedback_count": {}
            }

        conn = sqlite3.connect(self.feedback_db_path)
        cursor = conn.cursor()

        # 総フィードバック数
        cursor.execute("SELECT COUNT(*) FROM feedback")
        total_feedback = cursor.fetchone()[0]

        # 拡張機能ごとのフィードバック数
        cursor.execute("""
            SELECT extension_id, extension_name, COUNT(*) as feedback_count
            FROM feedback
            GROUP BY extension_id
            ORDER BY feedback_count DESC
        """)
        extensions_feedback = cursor.fetchall()

        conn.close()

        # 統計計算
        unique_extensions = len(extensions_feedback)
        avg_feedback = total_feedback / unique_extensions if unique_extensions > 0 else 0.0

        # フィードバック数別の拡張機能分布
        feedback_distribution = {
            "insufficient (<3)": 0,
            "minimum (3-4)": 0,
            "recommended (5-9)": 0,
            "ideal (10-19)": 0,
            "optimal (20+)": 0
        }

        for _, _, count in extensions_feedback:
            if count < 3:
                feedback_distribution["insufficient (<3)"] += 1
            elif count <= 4:
                feedback_distribution["minimum (3-4)"] += 1
            elif count <= 9:
                feedback_distribution["recommended (5-9)"] += 1
            elif count <= 19:
                feedback_distribution["ideal (10-19)"] += 1
            else:
                feedback_distribution["optimal (20+)"] += 1

        return {
            "total_feedback": total_feedback,
            "unique_extensions": unique_extensions,
            "avg_feedback_per_extension": round(avg_feedback, 2),
            "extensions_by_feedback_count": [
                {
                    "extension_id": ext_id,
                    "extension_name": ext_name,
                    "feedback_count": count
                }
                for ext_id, ext_name, count in extensions_feedback
            ],
            "feedback_distribution": feedback_distribution
        }

    def analyze_tuning_effectiveness(self) -> Dict[str, Any]:
        """チューニング効果の分析"""
        stats = self.get_feedback_statistics()

        # 現在の重み付け方式
        if self.config["tuning_mode"] == "dynamic":
            tuning_mode = "動的重み付け（フィードバック数に応じて自動調整）"
        else:
            tuning_mode = "静的重み付け（固定: メタデータ70% / フィードバック30%）"

        # 各拡張機能の推奨重み付け
        recommendations = []
        for ext in stats["extensions_by_feedback_count"]:
            metadata_weight, feedback_weight, confidence = self.calculate_dynamic_weights(
                ext["feedback_count"]
            )
            recommendations.append({
                "extension_id": ext["extension_id"],
                "extension_name": ext["extension_name"],
                "feedback_count": ext["feedback_count"],
                "recommended_weights": {
                    "metadata": metadata_weight,
                    "feedback": feedback_weight
                },
                "confidence_level": confidence
            })

        return {
            "current_tuning_mode": tuning_mode,
            "feedback_statistics": stats,
            "weight_recommendations": recommendations,
            "thresholds": self.FEEDBACK_THRESHOLDS,
            "timestamp": datetime.now().isoformat()
        }

    def generate_monthly_report(self) -> Dict[str, Any]:
        """月次分析レポート生成"""
        effectiveness = self.analyze_tuning_effectiveness()

        # 改善推奨事項
        recommendations = []

        stats = effectiveness["feedback_statistics"]
        distribution = stats["feedback_distribution"]

        # フィードバック不足の拡張機能が多い場合
        if distribution["insufficient (<3)"] > distribution["recommended (5-9)"]:
            recommendations.append({
                "priority": "high",
                "category": "data_collection",
                "title": "フィードバック収集の促進",
                "description": f"{distribution['insufficient (<3)']}件の拡張機能で"
                              f"フィードバックが不足しています。"
                              f"Top 10候補を優先的にフィードバック収集対象としてください。",
                "action": "フィードバック収集キャンペーンの実施"
            })

        # 平均フィードバック数が推奨値未満の場合
        if stats["avg_feedback_per_extension"] < self.FEEDBACK_THRESHOLDS["recommended"]:
            recommendations.append({
                "priority": "medium",
                "category": "quality_improvement",
                "title": "フィードバック品質向上",
                "description": f"平均フィードバック数が{stats['avg_feedback_per_extension']:.2f}件で"
                              f"推奨値{self.FEEDBACK_THRESHOLDS['recommended']}件未満です。",
                "action": "ユーザーエンゲージメント向上施策の実施"
            })

        # 最適閾値達成拡張機能がある場合
        if distribution["optimal (20+)"] > 0:
            recommendations.append({
                "priority": "low",
                "category": "optimization",
                "title": "重み付け最適化",
                "description": f"{distribution['optimal (20+)']}件の拡張機能が最適閾値を達成。"
                              f"これらの拡張機能でフィードバック重み50%への移行を検討してください。",
                "action": "高信頼性拡張機能の重み調整"
            })

        return {
            "report_type": "monthly_analysis",
            "period": datetime.now().strftime("%Y年%m月"),
            "generated_at": datetime.now().isoformat(),
            "effectiveness_analysis": effectiveness,
            "recommendations": recommendations,
            "next_review_date": (datetime.now() + timedelta(days=30)).strftime("%Y年%m月%d日")
        }

    def generate_quarterly_review(self) -> Dict[str, Any]:
        """四半期レビューレポート生成"""
        monthly_report = self.generate_monthly_report()

        # 四半期での改善トレンド分析（簡易版）
        quarterly_recommendations = [
            {
                "priority": "high",
                "category": "weight_adjustment",
                "title": "重み付けパラメータの見直し",
                "description": "過去3ヶ月のフィードバックデータに基づき、"
                              "動的重み付けテーブルの閾値を見直してください。",
                "action": "A/Bテストによる最適重み探索の実施"
            },
            {
                "priority": "medium",
                "category": "threshold_optimization",
                "title": "承認閾値の最適化",
                "description": "自動承認率が目標値に達しているか確認し、"
                              "必要に応じてQuality/Security閾値を調整してください。",
                "action": "ROC曲線分析による閾値最適化"
            }
        ]

        return {
            "report_type": "quarterly_review",
            "quarter": f"{datetime.now().year}Q{(datetime.now().month - 1) // 3 + 1}",
            "generated_at": datetime.now().isoformat(),
            "monthly_summary": monthly_report,
            "quarterly_recommendations": quarterly_recommendations,
            "next_review_date": (datetime.now() + timedelta(days=90)).strftime("%Y年%m月%d日")
        }

    def generate_annual_optimization(self) -> Dict[str, Any]:
        """年次最適化レポート生成"""
        quarterly_review = self.generate_quarterly_review()

        # 年次での大規模最適化提案
        annual_recommendations = [
            {
                "priority": "high",
                "category": "algorithm_reevaluation",
                "title": "評価アルゴリズム全体の再評価",
                "description": "過去1年間のデータに基づき、"
                              "評価基準全体の妥当性を検証してください。",
                "action": "機械学習モデルの導入検討（教師あり学習による自動評価）"
            },
            {
                "priority": "medium",
                "category": "new_metrics",
                "title": "新規メトリクスの追加",
                "description": "現在の評価基準で捕捉できていない品質側面があるか分析してください。",
                "action": "セキュリティ監査結果、アップデート頻度、コミュニティ活動度等の追加検討"
            },
            {
                "priority": "low",
                "category": "automation",
                "title": "自動化レベルの向上",
                "description": "チューニングプロセスのさらなる自動化を検討してください。",
                "action": "自動A/Bテスト、自動閾値調整システムの導入"
            }
        ]

        return {
            "report_type": "annual_optimization",
            "year": datetime.now().year,
            "generated_at": datetime.now().isoformat(),
            "quarterly_summary": quarterly_review,
            "annual_recommendations": annual_recommendations,
            "next_review_date": f"{datetime.now().year + 1}年{datetime.now().month}月{datetime.now().day}日"
        }

    def save_report(self, report: Dict[str, Any], output_path: Optional[Path] = None):
        """レポートをJSON形式で保存"""
        if output_path is None:
            report_type = report.get("report_type", "unknown")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = (
                self.config_path.parent / f"{report_type}_{timestamp}.json"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"✅ レポート保存: {output_path}")

        return output_path


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="継続的チューニング手法 - 定期レポート生成ツール"
    )
    parser.add_argument(
        "--mode",
        choices=["monthly", "quarterly", "annual", "effectiveness"],
        default="effectiveness",
        help="レポートモード（デフォルト: effectiveness）"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="出力ファイルパス（未指定時は自動生成）"
    )
    parser.add_argument(
        "--print",
        action="store_true",
        help="レポートを標準出力に表示"
    )

    args = parser.parse_args()

    # エンジン初期化
    engine = ContinuousTuningEngine()

    print()
    print("=" * 70)
    print("継続的チューニング手法 - レポート生成")
    print("=" * 70)
    print()

    # レポート生成
    if args.mode == "monthly":
        report = engine.generate_monthly_report()
        print(f"📅 月次分析レポート生成（{report['period']}）")
    elif args.mode == "quarterly":
        report = engine.generate_quarterly_review()
        print(f"📊 四半期レビューレポート生成（{report['quarter']}）")
    elif args.mode == "annual":
        report = engine.generate_annual_optimization()
        print(f"🎯 年次最適化レポート生成（{report['year']}年）")
    else:
        report = engine.analyze_tuning_effectiveness()
        print("🔍 チューニング効果分析レポート生成")

    # レポート保存
    output_file = engine.save_report(report, args.output)

    # 標準出力表示
    if args.print:
        print()
        print("=" * 70)
        print("レポート内容")
        print("=" * 70)
        print(json.dumps(report, indent=2, ensure_ascii=False))

    print()
    print("=" * 70)
    print("📝 レポート生成完了")
    print("=" * 70)
    print()
    print(f"ファイル: {output_file}")
    print(f"サイズ: {output_file.stat().st_size} bytes")
    print()

    # サマリー表示
    if args.mode in ["monthly", "quarterly", "annual"]:
        recommendations = report.get("recommendations", []) or report.get("quarterly_recommendations", []) or report.get("annual_recommendations", [])
        if recommendations:
            print("推奨アクション:")
            for rec in recommendations:
                priority_icon = "🔴" if rec["priority"] == "high" else "🟡" if rec["priority"] == "medium" else "🟢"
                print(f"  {priority_icon} {rec['title']}")
                print(f"     {rec['description']}")
                print(f"     → {rec['action']}")
                print()

    print("次回レポート生成日:")
    print(f"  月次: {(datetime.now() + timedelta(days=30)).strftime('%Y年%m月%d日')}")
    print(f"  四半期: {(datetime.now() + timedelta(days=90)).strftime('%Y年%m月%d日')}")
    print(f"  年次: {datetime.now().year + 1}年{datetime.now().month}月{datetime.now().day}日")
    print()


if __name__ == "__main__":
    main()
