#!/usr/bin/env python3
"""
Phase 11: GitHub発見リポジトリを評価データに変換

Phase 10で発見した280件のGitHubリポジトリを
Tech Auto-Adopter評価データ形式に変換します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List
from collections import defaultdict

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# 入力ファイル
GITHUB_DISCOVERIES = TECH_CACHE / "github_search_discoveries.json"

# 出力ファイル
OUTPUT_FILE = TECH_CACHE / "github_discoveries_evaluations.jsonl"
STATS_FILE = TECH_CACHE / "phase11_conversion_stats.json"


def calculate_popularity_score(stars: int, forks: int, watchers: int) -> float:
    """
    Popularityスコアを計算（20点満点）

    Args:
        stars: スター数
        forks: フォーク数
        watchers: ウォッチャー数

    Returns:
        Popularityスコア（0-20）
    """
    score = 0.0

    # 1. スター数（15点満点）
    # 1000スター = 10点、10000スター = 15点
    if stars > 0:
        star_score = min(stars / 1000 * 10, 15)
        score += star_score

    # 2. フォーク数（3点満点）
    # 100フォーク = 2点、500フォーク = 3点
    if forks > 0:
        fork_score = min(forks / 100 * 2, 3)
        score += fork_score

    # 3. ウォッチャー数（2点満点）
    # 50ウォッチャー = 1点、200ウォッチャー = 2点
    if watchers > 0:
        watcher_score = min(watchers / 50 * 1, 2)
        score += watcher_score

    return round(score, 2)


def calculate_relevance_score(repo: Dict) -> float:
    """
    Relevanceスコア（関連性）を計算（20点満点）

    Args:
        repo: リポジトリデータ

    Returns:
        Relevanceスコア（0-20）
    """
    score = 0.0

    name = repo.get("name", "").lower()
    description = repo.get("description", "").lower() if repo.get("description") else ""
    topics = [t.lower() for t in repo.get("topics", [])]

    # 1. Claude関連キーワード（10点満点）
    claude_keywords = ["claude", "anthropic", "claude-code", "claude-ai"]
    claude_count = sum(
        1 for kw in claude_keywords
        if kw in name or kw in description or kw in topics
    )
    score += min(claude_count * 3, 10)

    # 2. MCP関連（5点満点）
    mcp_keywords = ["mcp", "model-context-protocol", "mcp-server"]
    mcp_count = sum(
        1 for kw in mcp_keywords
        if kw in name or kw in description or kw in topics
    )
    score += min(mcp_count * 2, 5)

    # 3. AI/LLM関連（5点満点）
    ai_keywords = ["ai", "llm", "gpt", "language-model", "chatbot"]
    ai_count = sum(
        1 for kw in ai_keywords
        if kw in name or kw in description or kw in topics
    )
    score += min(ai_count * 1, 5)

    return round(score, 2)


def calculate_novelty_score(repo: Dict) -> float:
    """
    Noveltyスコア（新規性）を計算（20点満点）

    Args:
        repo: リポジトリデータ

    Returns:
        Noveltyスコア（0-20）
    """
    score = 0.0

    # 1. 更新日の新しさ（10点満点）
    updated_at = repo.get("updated_at", "")
    if updated_at:
        try:
            updated_date = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
            now = datetime.now(updated_date.tzinfo)
            days_ago = (now - updated_date).days

            # 30日以内 = 10点、90日以内 = 7点、180日以内 = 5点、365日以内 = 3点
            if days_ago <= 30:
                score += 10
            elif days_ago <= 90:
                score += 7
            elif days_ago <= 180:
                score += 5
            elif days_ago <= 365:
                score += 3
        except:
            pass

    # 2. 作成日の新しさ（5点満点）
    created_at = repo.get("created_at", "")
    if created_at:
        try:
            created_date = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            now = datetime.now(created_date.tzinfo)
            days_ago = (now - created_date).days

            # 180日以内 = 5点、365日以内 = 3点、730日以内 = 2点
            if days_ago <= 180:
                score += 5
            elif days_ago <= 365:
                score += 3
            elif days_ago <= 730:
                score += 2
        except:
            pass

    # 3. トピックの多様性（5点満点）
    topics = repo.get("topics", [])
    topic_score = min(len(topics) * 0.5, 5)
    score += topic_score

    return round(score, 2)


def convert_repo_to_evaluation(repo: Dict, source_query: str) -> Dict:
    """
    GitHubリポジトリを評価データ形式に変換

    Args:
        repo: リポジトリデータ
        source_query: 発見元のクエリ名

    Returns:
        評価データ
    """
    # スコア計算
    popularity = calculate_popularity_score(
        repo.get("stars", 0),
        repo.get("forks", 0),
        repo.get("watchers", 0)
    )

    relevance = calculate_relevance_score(repo)
    novelty = calculate_novelty_score(repo)

    # 総合スコア（60点満点）
    total_score = round(popularity + relevance + novelty, 2)

    # 評価データ構造
    evaluation = {
        "url": repo["url"],
        "title": repo["name"],
        "description": repo.get("description", ""),
        "source": "github_search_api",
        "source_query": source_query,
        "discovered_at": datetime.now().isoformat(),

        # GitHub固有情報
        "github_url": repo["url"],
        "github_stars": repo.get("stars", 0),
        "github_forks": repo.get("forks", 0),
        "github_watchers": repo.get("watchers", 0),
        "github_language": repo.get("language"),
        "github_topics": repo.get("topics", []),
        "github_license": repo.get("license"),
        "github_homepage": repo.get("homepage"),
        "github_created_at": repo.get("created_at"),
        "github_updated_at": repo.get("updated_at"),

        # スコア
        "popularity_score": popularity,
        "relevance_score": relevance,
        "novelty_score": novelty,
        "total_score": total_score,

        # 評価フラグ
        "is_high_quality": total_score >= 42,  # 70%以上
        "is_medium_quality": 36 <= total_score < 42,  # 60-70%
        "is_official": "anthropics/" in repo["name"].lower() or "anthropic/" in repo["name"].lower(),

        # メタデータ
        "evaluation_version": "phase11_github_discovery",
        "auto_evaluated": True
    }

    return evaluation


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 11: GitHub発見リポジトリを評価データに変換")
    print("=" * 80)

    # 1. Phase 10の発見結果を読み込み
    print(f"\n📂 Phase 10発見結果を読み込み中: {GITHUB_DISCOVERIES}")

    if not GITHUB_DISCOVERIES.exists():
        print(f"\n❌ エラー: {GITHUB_DISCOVERIES} が見つかりません")
        print("   Phase 10を先に実行してください")
        return

    with open(GITHUB_DISCOVERIES, 'r', encoding='utf-8') as f:
        discoveries_data = json.load(f)

    total_repos = discoveries_data.get("unique_repositories", 0)
    print(f"  ✅ {total_repos}件のリポジトリを読み込み")

    # 2. 各リポジトリを評価データに変換
    print("\n📊 評価データに変換中...")

    evaluations = []
    query_stats = defaultdict(lambda: {
        "count": 0,
        "high_quality": 0,
        "medium_quality": 0,
        "total_score_sum": 0.0
    })

    for query_name, query_data in discoveries_data.get("queries", {}).items():
        repositories = query_data.get("repositories", [])

        print(f"\n  🔍 {query_name}: {len(repositories)}件")

        for repo in repositories:
            evaluation = convert_repo_to_evaluation(repo, query_name)
            evaluations.append(evaluation)

            # 統計更新
            stats = query_stats[query_name]
            stats["count"] += 1
            stats["total_score_sum"] += evaluation["total_score"]

            if evaluation["is_high_quality"]:
                stats["high_quality"] += 1
            elif evaluation["is_medium_quality"]:
                stats["medium_quality"] += 1

    print(f"\n  ✅ {len(evaluations)}件の評価データを生成")

    # 3. 評価データを保存（JSONL形式）
    print(f"\n💾 評価データを保存中: {OUTPUT_FILE}")

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        for evaluation in evaluations:
            f.write(json.dumps(evaluation, ensure_ascii=False) + "\n")

    print(f"  ✅ {len(evaluations)}件を保存完了")

    # 4. 統計情報を計算
    print("\n📈 統計情報を計算中...")

    total_stats = {
        "total_evaluations": len(evaluations),
        "high_quality_count": sum(1 for e in evaluations if e["is_high_quality"]),
        "medium_quality_count": sum(1 for e in evaluations if e["is_medium_quality"]),
        "official_count": sum(1 for e in evaluations if e["is_official"]),
        "average_scores": {
            "popularity": round(sum(e["popularity_score"] for e in evaluations) / len(evaluations), 2),
            "relevance": round(sum(e["relevance_score"] for e in evaluations) / len(evaluations), 2),
            "novelty": round(sum(e["novelty_score"] for e in evaluations) / len(evaluations), 2),
            "total": round(sum(e["total_score"] for e in evaluations) / len(evaluations), 2)
        },
        "score_distribution": {
            "70_plus": sum(1 for e in evaluations if e["total_score"] >= 42),
            "60_69": sum(1 for e in evaluations if 36 <= e["total_score"] < 42),
            "50_59": sum(1 for e in evaluations if 30 <= e["total_score"] < 36),
            "below_50": sum(1 for e in evaluations if e["total_score"] < 30)
        },
        "by_query": {}
    }

    # クエリ別統計
    for query_name, stats in query_stats.items():
        total_stats["by_query"][query_name] = {
            "count": stats["count"],
            "high_quality": stats["high_quality"],
            "medium_quality": stats["medium_quality"],
            "average_score": round(stats["total_score_sum"] / stats["count"], 2) if stats["count"] > 0 else 0
        }

    # 統計を保存
    print(f"\n💾 統計情報を保存中: {STATS_FILE}")

    stats_output = {
        "phase": "Phase 11",
        "timestamp": datetime.now().isoformat(),
        "input_file": str(GITHUB_DISCOVERIES),
        "output_file": str(OUTPUT_FILE),
        "statistics": total_stats
    }

    with open(STATS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stats_output, f, indent=2, ensure_ascii=False)

    # 5. レポート表示
    print("\n" + "=" * 80)
    print("📊 Phase 11 変換結果")
    print("=" * 80)

    print(f"\n【総合統計】")
    print(f"  総評価データ数: {total_stats['total_evaluations']}件")
    print(f"  高品質（70%以上）: {total_stats['high_quality_count']}件 ({total_stats['high_quality_count']/total_stats['total_evaluations']*100:.1f}%)")
    print(f"  中品質（60-70%）: {total_stats['medium_quality_count']}件 ({total_stats['medium_quality_count']/total_stats['total_evaluations']*100:.1f}%)")
    print(f"  公式リポジトリ: {total_stats['official_count']}件")

    print(f"\n【平均スコア】")
    print(f"  Popularity: {total_stats['average_scores']['popularity']:.2f}/20")
    print(f"  Relevance: {total_stats['average_scores']['relevance']:.2f}/20")
    print(f"  Novelty: {total_stats['average_scores']['novelty']:.2f}/20")
    print(f"  総合: {total_stats['average_scores']['total']:.2f}/60")

    print(f"\n【スコア分布】")
    print(f"  70点以上: {total_stats['score_distribution']['70_plus']}件")
    print(f"  60-69点: {total_stats['score_distribution']['60_69']}件")
    print(f"  50-59点: {total_stats['score_distribution']['50_59']}件")
    print(f"  50点未満: {total_stats['score_distribution']['below_50']}件")

    print(f"\n【クエリ別統計】")
    for query_name, stats in total_stats["by_query"].items():
        print(f"  {query_name}:")
        print(f"    件数: {stats['count']}件")
        print(f"    高品質: {stats['high_quality']}件")
        print(f"    平均スコア: {stats['average_score']:.2f}/60")

    # トップ10
    sorted_evaluations = sorted(evaluations, key=lambda x: x["total_score"], reverse=True)[:10]

    print(f"\n【トップ10リポジトリ】")
    for i, evaluation in enumerate(sorted_evaluations, 1):
        print(f"\n  {i}. {evaluation['title']}")
        print(f"     スコア: {evaluation['total_score']:.1f}/60 (Pop:{evaluation['popularity_score']:.1f} Rel:{evaluation['relevance_score']:.1f} Nov:{evaluation['novelty_score']:.1f})")
        print(f"     スター: {evaluation['github_stars']:,}")
        print(f"     言語: {evaluation['github_language']}")

    print("\n" + "=" * 80)
    print("✅ Phase 11 - GitHub発見リポジトリの評価データ変換完了")
    print("=" * 80)
    print(f"\n出力ファイル:")
    print(f"  評価データ: {OUTPUT_FILE}")
    print(f"  統計情報: {STATS_FILE}")
    print(f"\n次のステップ: 既存評価データとの統合")


if __name__ == "__main__":
    main()
