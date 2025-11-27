#!/usr/bin/env python3
"""
評価アルゴリズム分析ツール
現在の評価データを分析して改善提案を生成
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
from collections import defaultdict

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# データファイル
EVALUATIONS_JSONL = TECH_CACHE / "auto_evaluations.jsonl"
NEWS_DB = TECH_CACHE / "news_articles.db"


class EvaluationAnalyzer:
    """評価アルゴリズム分析クラス"""

    def __init__(self):
        self.evaluations: List[Dict[str, Any]] = []
        self.stats: Dict[str, Any] = {}

    def load_evaluations(self):
        """評価データ読み込み"""
        if not EVALUATIONS_JSONL.exists():
            print("❌ 評価データファイルが見つかりません")
            return

        print("📊 評価データ読み込み中...")
        with open(EVALUATIONS_JSONL, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    # total_scoreまたはscores.totalをチェック
                    if 'total_score' in data:
                        self.evaluations.append(data)
                    elif 'scores' in data and isinstance(data['scores'], dict) and 'total' in data['scores']:
                        # スコアを正規化
                        normalized = {
                            'total_score': data['scores']['total'],
                            'popularity_score': data['scores'].get('popularity'),
                            'quality_score': data['scores'].get('quality'),
                            'security_score': data['scores'].get('security'),
                            'compatibility_score': data['scores'].get('compatibility'),
                            'source': data.get('source', 'unknown'),
                            'category': data.get('category', 'unknown'),
                            'title': data.get('title', ''),
                            'url': data.get('url', '')
                        }
                        self.evaluations.append(normalized)
                except json.JSONDecodeError:
                    pass

        print(f"✅ {len(self.evaluations)}件の評価データを読み込みました")

    def analyze_score_distribution(self) -> Dict[str, Any]:
        """スコア分布分析"""
        if not self.evaluations:
            return {}

        scores = [e['total_score'] for e in self.evaluations]
        scores.sort()

        distribution = {
            "total": len(scores),
            "mean": sum(scores) / len(scores),
            "median": scores[len(scores) // 2],
            "min": min(scores),
            "max": max(scores),
            "ranges": {
                "0-30": len([s for s in scores if s < 30]),
                "30-50": len([s for s in scores if 30 <= s < 50]),
                "50-70": len([s for s in scores if 50 <= s < 70]),
                "70-80": len([s for s in scores if 70 <= s < 80]),
                "80-90": len([s for s in scores if 80 <= s < 90]),
                "90-100": len([s for s in scores if s >= 90])
            },
            "high_score_70": len([s for s in scores if s >= 70]),
            "high_score_80": len([s for s in scores if s >= 80]),
            "high_score_90": len([s for s in scores if s >= 90])
        }

        return distribution

    def analyze_category_distribution(self) -> Dict[str, Any]:
        """カテゴリ別分布分析"""
        category_scores = defaultdict(list)

        for e in self.evaluations:
            category = e.get('category', 'unknown')
            category_scores[category].append(e['total_score'])

        category_stats = {}
        for category, scores in category_scores.items():
            if scores:
                category_stats[category] = {
                    "count": len(scores),
                    "mean": sum(scores) / len(scores),
                    "median": sorted(scores)[len(scores) // 2],
                    "high_score_70": len([s for s in scores if s >= 70])
                }

        return category_stats

    def analyze_source_distribution(self) -> Dict[str, Any]:
        """ソース別分布分析"""
        source_scores = defaultdict(list)

        for e in self.evaluations:
            source = e.get('source', 'unknown')
            source_scores[source].append(e['total_score'])

        source_stats = {}
        for source, scores in source_scores.items():
            if scores:
                source_stats[source] = {
                    "count": len(scores),
                    "mean": sum(scores) / len(scores),
                    "median": sorted(scores)[len(scores) // 2],
                    "high_score_70": len([s for s in scores if s >= 70])
                }

        return source_stats

    def analyze_score_components(self) -> Dict[str, Any]:
        """スコア構成要素分析"""
        components = {
            "popularity": [],
            "quality": [],
            "security": [],
            "compatibility": []
        }

        for e in self.evaluations:
            if 'popularity_score' in e and e['popularity_score'] is not None:
                components["popularity"].append(e['popularity_score'])
            if 'quality_score' in e and e['quality_score'] is not None:
                components["quality"].append(e['quality_score'])
            if 'security_score' in e and e['security_score'] is not None:
                components["security"].append(e['security_score'])
            if 'compatibility_score' in e and e['compatibility_score'] is not None:
                components["compatibility"].append(e['compatibility_score'])

        component_stats = {}
        for name, scores in components.items():
            if scores:
                component_stats[name] = {
                    "count": len(scores),
                    "mean": sum(scores) / len(scores),
                    "median": sorted(scores)[len(scores) // 2],
                    "min": min(scores),
                    "max": max(scores)
                }

        return component_stats

    def generate_improvement_suggestions(self, distribution: Dict, category_stats: Dict,
                                       source_stats: Dict, component_stats: Dict) -> List[str]:
        """改善提案生成"""
        suggestions = []

        # スコア分布に基づく提案
        if distribution.get("mean", 0) < 60:
            suggestions.append({
                "priority": "high",
                "type": "scoring_adjustment",
                "title": "スコアリング基準の緩和",
                "description": f"平均スコアが{distribution['mean']:.1f}点と低いため、評価基準を見直す必要があります",
                "recommendation": "各スコア構成要素の重み付けを調整し、より多くの技術が70点台に入るようにする"
            })

        # 高スコア比率に基づく提案
        high_score_ratio = distribution.get("high_score_70", 0) / distribution.get("total", 1) * 100
        if high_score_ratio < 20:
            suggestions.append({
                "priority": "medium",
                "type": "threshold_adjustment",
                "title": "閾値の調整",
                "description": f"70点以上の技術が{high_score_ratio:.1f}%と少ないため、通知閾値を下げることを検討",
                "recommendation": "通知閾値を60-65点に下げることで、より多くの有用な技術をキャッチアップ可能"
            })

        # カテゴリ別の提案
        if category_stats:
            low_categories = [cat for cat, stats in category_stats.items()
                            if stats.get("mean", 0) < 50]
            if low_categories:
                suggestions.append({
                    "priority": "medium",
                    "type": "category_weighting",
                    "title": "カテゴリ別重み付けの導入",
                    "description": f"特定カテゴリ（{', '.join(low_categories[:3])}）のスコアが低い",
                    "recommendation": "カテゴリごとに異なる評価基準や重み付けを適用"
                })

        # スコア構成要素に基づく提案
        if component_stats:
            # 各構成要素の平均を確認
            for component, stats in component_stats.items():
                if stats.get("mean", 0) < 40:
                    suggestions.append({
                        "priority": "low",
                        "type": "component_adjustment",
                        "title": f"{component}スコアの調整",
                        "description": f"{component}スコアの平均が{stats['mean']:.1f}と低い",
                        "recommendation": f"{component}の評価ロジックを見直し、より現実的な値を設定"
                    })

        # データ不足に基づく提案
        if distribution.get("total", 0) < 100:
            suggestions.append({
                "priority": "high",
                "type": "data_collection",
                "title": "評価データの拡充",
                "description": f"評価データが{distribution['total']}件と少ない",
                "recommendation": "より多くのソースからデータを収集し、評価アルゴリズムの精度を向上"
            })

        return suggestions

    def generate_report(self):
        """分析レポート生成"""
        print("=" * 80)
        print("📊 評価アルゴリズム分析レポート")
        print("=" * 80)
        print(f"生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # データ読み込み
        self.load_evaluations()
        if not self.evaluations:
            print("❌ 評価データがありません")
            return

        # スコア分布分析
        print("\n" + "=" * 80)
        print("1. スコア分布分析")
        print("=" * 80)
        distribution = self.analyze_score_distribution()
        print(f"\n総評価数: {distribution['total']}件")
        print(f"平均スコア: {distribution['mean']:.1f}点")
        print(f"中央値: {distribution['median']:.1f}点")
        print(f"最小値: {distribution['min']:.1f}点")
        print(f"最大値: {distribution['max']:.1f}点")
        print("\nスコア範囲別分布:")
        for range_name, count in distribution['ranges'].items():
            percentage = count / distribution['total'] * 100
            print(f"  {range_name}点: {count}件 ({percentage:.1f}%)")

        print("\n高スコア技術:")
        print(f"  70点以上: {distribution['high_score_70']}件 ({distribution['high_score_70']/distribution['total']*100:.1f}%)")
        print(f"  80点以上: {distribution['high_score_80']}件 ({distribution['high_score_80']/distribution['total']*100:.1f}%)")
        print(f"  90点以上: {distribution['high_score_90']}件 ({distribution['high_score_90']/distribution['total']*100:.1f}%)")

        # カテゴリ別分析
        print("\n" + "=" * 80)
        print("2. カテゴリ別分析")
        print("=" * 80)
        category_stats = self.analyze_category_distribution()
        for category, stats in sorted(category_stats.items(), key=lambda x: x[1]['mean'], reverse=True):
            print(f"\n{category}:")
            print(f"  件数: {stats['count']}件")
            print(f"  平均: {stats['mean']:.1f}点")
            print(f"  中央値: {stats['median']:.1f}点")
            print(f"  70点以上: {stats['high_score_70']}件")

        # ソース別分析
        print("\n" + "=" * 80)
        print("3. ソース別分析")
        print("=" * 80)
        source_stats = self.analyze_source_distribution()
        for source, stats in sorted(source_stats.items(), key=lambda x: x[1]['mean'], reverse=True):
            print(f"\n{source}:")
            print(f"  件数: {stats['count']}件")
            print(f"  平均: {stats['mean']:.1f}点")
            print(f"  中央値: {stats['median']:.1f}点")
            print(f"  70点以上: {stats['high_score_70']}件")

        # スコア構成要素分析
        print("\n" + "=" * 80)
        print("4. スコア構成要素分析")
        print("=" * 80)
        component_stats = self.analyze_score_components()
        for component, stats in component_stats.items():
            print(f"\n{component.capitalize()}:")
            print(f"  件数: {stats['count']}件")
            print(f"  平均: {stats['mean']:.1f}点")
            print(f"  中央値: {stats['median']:.1f}点")
            print(f"  範囲: {stats['min']:.1f} - {stats['max']:.1f}点")

        # 改善提案
        print("\n" + "=" * 80)
        print("5. 改善提案")
        print("=" * 80)
        suggestions = self.generate_improvement_suggestions(
            distribution, category_stats, source_stats, component_stats
        )

        if suggestions:
            for i, suggestion in enumerate(suggestions, 1):
                priority_icon = "🔴" if suggestion['priority'] == 'high' else "🟡" if suggestion['priority'] == 'medium' else "🟢"
                print(f"\n{priority_icon} 提案 {i}: {suggestion['title']}")
                print(f"   優先度: {suggestion['priority'].upper()}")
                print(f"   タイプ: {suggestion['type']}")
                print(f"   説明: {suggestion['description']}")
                print(f"   推奨: {suggestion['recommendation']}")
        else:
            print("\n✅ 現在の評価アルゴリズムは適切に機能しています")

        # レポート保存
        report_data = {
            "timestamp": datetime.now().isoformat(),
            "distribution": distribution,
            "category_stats": category_stats,
            "source_stats": source_stats,
            "component_stats": component_stats,
            "suggestions": suggestions
        }

        report_file = TECH_CACHE / "evaluation_analysis_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        print("\n" + "=" * 80)
        print(f"📄 レポート保存: {report_file}")
        print("=" * 80)


def main():
    """メイン関数"""
    analyzer = EvaluationAnalyzer()
    analyzer.generate_report()


if __name__ == "__main__":
    main()
