#!/usr/bin/env python3
"""
既存評価データの再評価スクリプト
GitHubメタデータといいね数を拡充してスコアを再計算
"""

import json
import asyncio
import sys
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.data_enrichment.github_enricher import GitHubEnricher
from src.tech_auto_adopter.data_enrichment.likes_enricher import LikesEnricher

# ディレクトリ
TECH_CACHE = PROJECT_ROOT / ".tech_cache"
EVALUATIONS_JSONL = TECH_CACHE / "auto_evaluations.jsonl"
RE_EVALUATED_JSONL = TECH_CACHE / "auto_evaluations_enriched.jsonl"
COMPARISON_REPORT = TECH_CACHE / "re_evaluation_comparison.json"


class ReEvaluator:
    """再評価クラス"""

    def __init__(self):
        """初期化"""
        self.github_enricher = GitHubEnricher()
        self.likes_enricher = LikesEnricher()
        self.evaluations: List[Dict[str, Any]] = []
        self.enriched_evaluations: List[Dict[str, Any]] = []

    def load_evaluations(self):
        """既存の評価データを読み込み"""
        if not EVALUATIONS_JSONL.exists():
            print("❌ 評価データファイルが見つかりません")
            return

        print("📊 評価データ読み込み中...")
        with open(EVALUATIONS_JSONL, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    # データ正規化
                    if 'scores' in data and isinstance(data['scores'], dict):
                        # scores.total形式を正規化
                        normalized = {
                            'url': data.get('url', ''),
                            'title': data.get('title', ''),
                            'source': data.get('source', 'unknown'),
                            'category': data.get('category', 'unknown'),
                            'total_score': data['scores'].get('total', 0),
                            'popularity_score': data['scores'].get('popularity', 0),
                            'quality_score': data['scores'].get('quality', 0),
                            'security_score': data['scores'].get('security', 0),
                            'compatibility_score': data['scores'].get('compatibility', 0),
                            'evaluated_at': data.get('evaluated_at', ''),
                        }
                        self.evaluations.append(normalized)
                    elif 'total_score' in data:
                        self.evaluations.append(data)
                except json.JSONDecodeError:
                    pass

        print(f"✅ {len(self.evaluations)}件の評価データを読み込みました")

    def calculate_enriched_popularity_score(self,
                                           github_stars: int,
                                           github_forks: int,
                                           github_issues: int,
                                           likes: int) -> float:
        """
        拡充データを使用してPopularityスコアを再計算

        Phase 4で確認したロジック:
        - いいね数: 0-40点 (500いいねで満点)
        - GitHubスター数: 0-60点 (1000スターで満点)
        - GitHubフォーク数: 0-5点ボーナス (100フォークで満点)
        - GitHubIssue数: 0-5点ボーナス (200 Issueで満点)
        """
        score = 0.0

        # いいね数（0-40点）
        if likes > 0:
            normalized_likes = min(likes / 12.5, 40.0)  # 500いいねで40点
            score += normalized_likes

        # GitHubスター数（0-60点）
        if github_stars > 0:
            normalized_stars = min(github_stars / 16.67, 60.0)  # 1000スターで60点
            score += normalized_stars

        # フォーク数ボーナス（0-5点）
        if github_forks > 50:
            fork_bonus = min(github_forks / 20.0, 5.0)  # 100フォークで5点
            score += fork_bonus

        # Issue数ボーナス（0-5点）- 活発なコミュニティの指標
        if github_issues > 20:
            issue_bonus = min(github_issues / 40.0, 5.0)  # 200 Issueで5点
            score += issue_bonus

        return min(score, 100.0)

    def calculate_enriched_total_score(self,
                                      popularity_score: float,
                                      quality_score: float,
                                      security_score: float,
                                      compatibility_score: float) -> float:
        """
        拡充データを使用して総合スコアを再計算

        重み配分（Phase 4で確認済み）:
        - Popularity: 30%
        - Quality: 30%
        - Security: 20%
        - Compatibility: 20%
        """
        total = (
            popularity_score * 0.3 +
            quality_score * 0.3 +
            security_score * 0.2 +
            compatibility_score * 0.2
        )
        return min(total, 100.0)

    async def enrich_single_evaluation(self, evaluation: Dict[str, Any]) -> Dict[str, Any]:
        """
        1件の評価データを拡充

        Args:
            evaluation: 既存の評価データ

        Returns:
            拡充後の評価データ
        """
        url = evaluation.get('url', '')
        source = evaluation.get('source', 'unknown')

        # デフォルト値
        github_stars = 0
        github_forks = 0
        github_issues = 0
        likes = 0

        # GitHub メタデータを取得
        github_metadata = await self.github_enricher.enrich_url(url)
        if github_metadata:
            github_stars = github_metadata.get('stars', 0)
            github_forks = github_metadata.get('forks', 0)
            github_issues = github_metadata.get('open_issues', 0)

        # いいね数を取得（Qiita/Zennの場合）
        if source in ['qiita', 'zenn']:
            likes_count = await self.likes_enricher.enrich_url(url)
            if likes_count is not None:
                likes = likes_count

        # Popularityスコアを再計算
        new_popularity_score = self.calculate_enriched_popularity_score(
            github_stars=github_stars,
            github_forks=github_forks,
            github_issues=github_issues,
            likes=likes
        )

        # 総合スコアを再計算
        new_total_score = self.calculate_enriched_total_score(
            popularity_score=new_popularity_score,
            quality_score=evaluation.get('quality_score', 0),
            security_score=evaluation.get('security_score', 0),
            compatibility_score=evaluation.get('compatibility_score', 0)
        )

        # 拡充後の評価データ
        enriched = {
            **evaluation,
            'github_stars': github_stars,
            'github_forks': github_forks,
            'github_issues': github_issues,
            'likes': likes,
            'old_popularity_score': evaluation.get('popularity_score', 0),
            'old_total_score': evaluation.get('total_score', 0),
            'popularity_score': new_popularity_score,
            'total_score': new_total_score,
            're_evaluated_at': datetime.now().isoformat()
        }

        return enriched

    async def enrich_all_evaluations(self):
        """すべての評価データを拡充"""
        print(f"\n🔄 {len(self.evaluations)}件のデータを拡充中...\n")

        for i, evaluation in enumerate(self.evaluations, 1):
            print(f"[{i}/{len(self.evaluations)}] {evaluation.get('title', 'No Title')[:50]}...")

            enriched = await self.enrich_single_evaluation(evaluation)
            self.enriched_evaluations.append(enriched)

            # 進捗表示
            if i % 10 == 0:
                print(f"  → 進捗: {i}/{len(self.evaluations)} ({i/len(self.evaluations)*100:.1f}%)\n")

        print(f"\n✅ すべてのデータ拡充が完了しました")

    def save_enriched_evaluations(self):
        """拡充後の評価データを保存"""
        print(f"\n💾 拡充データを保存中...")

        with open(RE_EVALUATED_JSONL, 'w', encoding='utf-8') as f:
            for enriched in self.enriched_evaluations:
                f.write(json.dumps(enriched, ensure_ascii=False) + '\n')

        print(f"✅ 保存完了: {RE_EVALUATED_JSONL}")

    def generate_comparison_report(self):
        """比較レポートを生成"""
        print(f"\n📊 比較レポートを生成中...")

        # 統計計算
        old_total_scores = [e['old_total_score'] for e in self.enriched_evaluations]
        new_total_scores = [e['total_score'] for e in self.enriched_evaluations]

        old_popularity_scores = [e['old_popularity_score'] for e in self.enriched_evaluations]
        new_popularity_scores = [e['popularity_score'] for e in self.enriched_evaluations]

        # 改善件数
        improved_count = sum(1 for e in self.enriched_evaluations if e['total_score'] > e['old_total_score'])
        unchanged_count = sum(1 for e in self.enriched_evaluations if e['total_score'] == e['old_total_score'])

        # 70点以上の件数
        old_high_score_count = sum(1 for s in old_total_scores if s >= 70)
        new_high_score_count = sum(1 for s in new_total_scores if s >= 70)

        # 60点以上の件数
        old_medium_score_count = sum(1 for s in old_total_scores if s >= 60)
        new_medium_score_count = sum(1 for s in new_total_scores if s >= 60)

        report = {
            "timestamp": datetime.now().isoformat(),
            "total_evaluations": len(self.enriched_evaluations),
            "before": {
                "average_total_score": sum(old_total_scores) / len(old_total_scores),
                "average_popularity_score": sum(old_popularity_scores) / len(old_popularity_scores),
                "high_score_70_count": old_high_score_count,
                "medium_score_60_count": old_medium_score_count,
            },
            "after": {
                "average_total_score": sum(new_total_scores) / len(new_total_scores),
                "average_popularity_score": sum(new_popularity_scores) / len(new_popularity_scores),
                "high_score_70_count": new_high_score_count,
                "medium_score_60_count": new_medium_score_count,
            },
            "improvements": {
                "improved_count": improved_count,
                "unchanged_count": unchanged_count,
                "improvement_rate": improved_count / len(self.enriched_evaluations) * 100,
                "average_score_increase": (sum(new_total_scores) - sum(old_total_scores)) / len(self.enriched_evaluations),
            },
            "top_improved": sorted(
                [
                    {
                        "title": e['title'],
                        "url": e['url'],
                        "old_score": e['old_total_score'],
                        "new_score": e['total_score'],
                        "increase": e['total_score'] - e['old_total_score'],
                        "github_stars": e.get('github_stars', 0),
                        "likes": e.get('likes', 0),
                    }
                    for e in self.enriched_evaluations
                ],
                key=lambda x: x['increase'],
                reverse=True
            )[:10]
        }

        # レポート保存
        with open(COMPARISON_REPORT, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"✅ レポート保存完了: {COMPARISON_REPORT}")

        # コンソールに表示
        self._print_comparison_report(report)

    def _print_comparison_report(self, report: Dict[str, Any]):
        """比較レポートをコンソールに表示"""
        print("\n" + "=" * 80)
        print("📊 再評価 比較レポート")
        print("=" * 80)

        print(f"\n総評価数: {report['total_evaluations']}件")

        print("\n【変更前】")
        print(f"  平均総合スコア: {report['before']['average_total_score']:.2f}点")
        print(f"  平均Popularityスコア: {report['before']['average_popularity_score']:.2f}点")
        print(f"  70点以上: {report['before']['high_score_70_count']}件")
        print(f"  60点以上: {report['before']['medium_score_60_count']}件")

        print("\n【変更後】")
        print(f"  平均総合スコア: {report['after']['average_total_score']:.2f}点")
        print(f"  平均Popularityスコア: {report['after']['average_popularity_score']:.2f}点")
        print(f"  70点以上: {report['after']['high_score_70_count']}件")
        print(f"  60点以上: {report['after']['medium_score_60_count']}件")

        print("\n【改善効果】")
        print(f"  改善件数: {report['improvements']['improved_count']}件 ({report['improvements']['improvement_rate']:.1f}%)")
        print(f"  未変更: {report['improvements']['unchanged_count']}件")
        print(f"  平均スコア上昇: +{report['improvements']['average_score_increase']:.2f}点")

        print("\n【トップ10 最も改善された技術】")
        for i, item in enumerate(report['top_improved'][:10], 1):
            print(f"\n  {i}. {item['title'][:60]}")
            print(f"     スコア: {item['old_score']:.1f} → {item['new_score']:.1f} (+{item['increase']:.1f})")
            print(f"     ⭐ {item['github_stars']:,} | 👍 {item['likes']:,}")

        print("\n" + "=" * 80)

    async def run(self):
        """実行"""
        print("=" * 80)
        print("🔄 既存評価データの再評価")
        print("=" * 80)

        # データ読み込み
        self.load_evaluations()

        if not self.evaluations:
            print("❌ 評価データがありません")
            return

        # 拡充実行
        await self.enrich_all_evaluations()

        # 保存
        self.save_enriched_evaluations()

        # レポート生成
        self.generate_comparison_report()

        # クリーンアップ
        await self.github_enricher.close()
        await self.likes_enricher.close()

        print("\n" + "=" * 80)
        print("✅ 再評価完了")
        print("=" * 80)


async def main():
    """メイン関数"""
    re_evaluator = ReEvaluator()
    await re_evaluator.run()


if __name__ == "__main__":
    asyncio.run(main())
