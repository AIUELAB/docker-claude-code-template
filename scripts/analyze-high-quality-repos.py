#!/usr/bin/env python3
"""
Phase 12: 高品質リポジトリの詳細分析

Phase 11で特定した110件の高品質リポジトリを詳細分析し、
カテゴリ分類とユースケース別推奨リストを作成します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set
from collections import defaultdict

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# 入力ファイル
INTEGRATED_EVALUATIONS = TECH_CACHE / "auto_evaluations_phase11.jsonl"

# 出力ファイル
HIGH_QUALITY_ANALYSIS = TECH_CACHE / "phase12_high_quality_analysis.json"
CATEGORY_MAPPING = TECH_CACHE / "phase12_category_mapping.json"
USECASE_RECOMMENDATIONS = TECH_CACHE / "phase12_usecase_recommendations.json"


def categorize_repository(repo: Dict) -> List[str]:
    """
    リポジトリをカテゴリ分類

    Args:
        repo: リポジトリ評価データ

    Returns:
        カテゴリのリスト
    """
    categories = []

    name = repo.get("title", "").lower()
    description = repo.get("description", "").lower() if repo.get("description") else ""
    topics = [t.lower() for t in repo.get("github_topics", [])]
    language = repo.get("github_language", "").lower() if repo.get("github_language") else ""

    # 全テキスト統合
    all_text = f"{name} {description} {' '.join(topics)}"

    # 1. Claude/Anthropic公式・関連
    if any(kw in all_text for kw in ["anthropics/", "anthropic/", "claude-code"]):
        categories.append("claude-official")
    elif any(kw in all_text for kw in ["claude", "anthropic"]):
        categories.append("claude-related")

    # 2. MCP関連
    if any(kw in all_text for kw in ["mcp", "model-context-protocol", "mcp-server"]):
        categories.append("mcp-integration")

    # 3. AI開発ツール
    if any(kw in all_text for kw in ["ai-assistant", "coding-assistant", "ai-tool", "code-generation"]):
        categories.append("ai-dev-tools")

    # 4. チャット/対話インターフェース
    if any(kw in all_text for kw in ["chat", "chatbot", "conversational", "dialogue"]):
        categories.append("chat-interface")

    # 5. エージェント/ワークフロー
    if any(kw in all_text for kw in ["agent", "workflow", "orchestration", "automation"]):
        categories.append("agent-workflow")

    # 6. プロンプト管理
    if any(kw in all_text for kw in ["prompt", "system-prompt", "prompt-engineering"]):
        categories.append("prompt-management")

    # 7. UI/フロントエンド
    if any(kw in all_text for kw in ["ui", "frontend", "web-app", "desktop-app"]):
        categories.append("ui-frontend")

    # 8. バックエンド/API
    if any(kw in all_text for kw in ["api", "backend", "server", "framework"]):
        categories.append("backend-api")

    # 9. データ処理
    if any(kw in all_text for kw in ["data", "database", "vector", "embedding"]):
        categories.append("data-processing")

    # 10. 開発支援
    if any(kw in all_text for kw in ["cli", "sdk", "library", "framework", "tool"]):
        categories.append("dev-support")

    # 11. ドキュメント/学習
    if any(kw in all_text for kw in ["documentation", "tutorial", "example", "guide", "awesome"]):
        categories.append("docs-learning")

    # 12. 統合/プラグイン
    if any(kw in all_text for kw in ["integration", "plugin", "extension", "connector"]):
        categories.append("integration-plugin")

    # カテゴリが1つもない場合は「その他」
    if not categories:
        categories.append("other")

    return categories


def determine_usecases(repo: Dict, categories: List[str]) -> List[str]:
    """
    ユースケースを決定

    Args:
        repo: リポジトリ評価データ
        categories: カテゴリリスト

    Returns:
        ユースケースのリスト
    """
    usecases = []

    name = repo.get("title", "").lower()
    description = repo.get("description", "").lower() if repo.get("description") else ""
    all_text = f"{name} {description}"

    # カテゴリベースのユースケース
    if "claude-official" in categories or "claude-related" in categories:
        usecases.append("claude-development")

    if "mcp-integration" in categories:
        usecases.append("mcp-server-development")

    if "ai-dev-tools" in categories:
        usecases.append("ai-assisted-coding")

    if "chat-interface" in categories:
        usecases.append("conversational-ai")

    if "agent-workflow" in categories:
        usecases.append("ai-automation")

    if "prompt-management" in categories:
        usecases.append("prompt-engineering")

    if "ui-frontend" in categories:
        usecases.append("ui-development")

    if "backend-api" in categories:
        usecases.append("backend-development")

    # キーワードベースの追加ユースケース
    if any(kw in all_text for kw in ["code-review", "review", "analysis"]):
        usecases.append("code-review")

    if any(kw in all_text for kw in ["test", "testing", "qa"]):
        usecases.append("testing-qa")

    if any(kw in all_text for kw in ["deploy", "ci-cd", "devops"]):
        usecases.append("devops-deployment")

    if any(kw in all_text for kw in ["document", "documentation", "docs"]):
        usecases.append("documentation")

    if any(kw in all_text for kw in ["learning", "education", "tutorial"]):
        usecases.append("learning-education")

    # ユースケースが1つもない場合は「汎用」
    if not usecases:
        usecases.append("general-purpose")

    return usecases


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 12: 高品質リポジトリの詳細分析")
    print("=" * 80)

    # 1. Phase 11統合データを読み込み
    print(f"\n📂 Phase 11統合データを読み込み中: {INTEGRATED_EVALUATIONS}")

    if not INTEGRATED_EVALUATIONS.exists():
        print(f"\n❌ エラー: {INTEGRATED_EVALUATIONS} が見つかりません")
        return

    all_evaluations = []
    with open(INTEGRATED_EVALUATIONS, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                all_evaluations.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    print(f"  ✅ {len(all_evaluations)}件の評価データを読み込み")

    # 2. 高品質リポジトリを抽出
    print("\n🔍 高品質リポジトリを抽出中...")

    high_quality_repos = [
        repo for repo in all_evaluations
        if repo.get("is_high_quality", False) and repo.get("github_url")
    ]

    print(f"  ✅ {len(high_quality_repos)}件の高品質リポジトリを抽出")

    # 3. カテゴリ分類とユースケース決定
    print("\n📊 カテゴリ分類とユースケース決定中...")

    category_stats = defaultdict(int)
    usecase_stats = defaultdict(int)
    language_stats = defaultdict(int)

    analyzed_repos = []

    for repo in high_quality_repos:
        # カテゴリ分類
        categories = categorize_repository(repo)
        for category in categories:
            category_stats[category] += 1

        # ユースケース決定
        usecases = determine_usecases(repo, categories)
        for usecase in usecases:
            usecase_stats[usecase] += 1

        # 言語統計
        language = repo.get("github_language")
        if language:
            language_stats[language] += 1

        # 分析結果を追加
        analyzed_repo = repo.copy()
        analyzed_repo["categories"] = categories
        analyzed_repo["usecases"] = usecases
        analyzed_repo["analysis_timestamp"] = datetime.now().isoformat()
        analyzed_repos.append(analyzed_repo)

    print(f"  ✅ {len(analyzed_repos)}件のリポジトリを分析完了")

    # 4. 分析結果を保存
    print(f"\n💾 分析結果を保存中: {HIGH_QUALITY_ANALYSIS}")

    analysis_output = {
        "phase": "Phase 12",
        "timestamp": datetime.now().isoformat(),
        "total_high_quality": len(high_quality_repos),
        "analyzed_count": len(analyzed_repos),
        "statistics": {
            "category_distribution": dict(category_stats),
            "usecase_distribution": dict(usecase_stats),
            "language_distribution": dict(language_stats)
        },
        "repositories": analyzed_repos
    }

    with open(HIGH_QUALITY_ANALYSIS, 'w', encoding='utf-8') as f:
        json.dump(analysis_output, f, indent=2, ensure_ascii=False)

    # 5. カテゴリマッピング作成
    print(f"\n💾 カテゴリマッピングを保存中: {CATEGORY_MAPPING}")

    category_mapping = defaultdict(list)
    for repo in analyzed_repos:
        for category in repo["categories"]:
            category_mapping[category].append({
                "name": repo.get("title"),
                "url": repo.get("github_url"),
                "stars": repo.get("github_stars", 0),
                "total_score": repo.get("total_score", 0),
                "language": repo.get("github_language"),
                "description": (repo.get("description") or "")[:100]
            })

    # カテゴリ内でスター数順にソート
    for category in category_mapping:
        category_mapping[category] = sorted(
            category_mapping[category],
            key=lambda x: x["stars"],
            reverse=True
        )

    category_output = {
        "phase": "Phase 12",
        "timestamp": datetime.now().isoformat(),
        "total_categories": len(category_mapping),
        "categories": dict(category_mapping)
    }

    with open(CATEGORY_MAPPING, 'w', encoding='utf-8') as f:
        json.dump(category_output, f, indent=2, ensure_ascii=False)

    # 6. ユースケース別推奨リスト作成
    print(f"\n💾 ユースケース別推奨リストを保存中: {USECASE_RECOMMENDATIONS}")

    usecase_recommendations = defaultdict(list)
    for repo in analyzed_repos:
        for usecase in repo["usecases"]:
            usecase_recommendations[usecase].append({
                "name": repo.get("title"),
                "url": repo.get("github_url"),
                "stars": repo.get("github_stars", 0),
                "total_score": repo.get("total_score", 0),
                "language": repo.get("github_language"),
                "categories": repo.get("categories", []),
                "description": (repo.get("description") or "")[:100]
            })

    # ユースケース内でスコア順にソート
    for usecase in usecase_recommendations:
        usecase_recommendations[usecase] = sorted(
            usecase_recommendations[usecase],
            key=lambda x: x["total_score"],
            reverse=True
        )[:10]  # 各ユースケースでトップ10のみ

    usecase_output = {
        "phase": "Phase 12",
        "timestamp": datetime.now().isoformat(),
        "total_usecases": len(usecase_recommendations),
        "usecases": dict(usecase_recommendations)
    }

    with open(USECASE_RECOMMENDATIONS, 'w', encoding='utf-8') as f:
        json.dump(usecase_output, f, indent=2, ensure_ascii=False)

    # 7. レポート表示
    print("\n" + "=" * 80)
    print("📊 Phase 12 高品質リポジトリ分析結果")
    print("=" * 80)

    print(f"\n【総合統計】")
    print(f"  総高品質リポジトリ数: {len(high_quality_repos)}件")
    print(f"  分析完了: {len(analyzed_repos)}件")

    print(f"\n【カテゴリ分布】（トップ10）")
    sorted_categories = sorted(category_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    for category, count in sorted_categories:
        print(f"  {category}: {count}件")

    print(f"\n【ユースケース分布】（トップ10）")
    sorted_usecases = sorted(usecase_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    for usecase, count in sorted_usecases:
        print(f"  {usecase}: {count}件")

    print(f"\n【言語分布】（トップ10）")
    sorted_languages = sorted(language_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    for language, count in sorted_languages:
        print(f"  {language}: {count}件")

    print(f"\n【カテゴリ別トップ3リポジトリ】")
    for category, repos in list(category_mapping.items())[:5]:
        print(f"\n  📁 {category}:")
        for i, repo in enumerate(repos[:3], 1):
            print(f"    {i}. {repo['name']} ({repo['stars']:,}⭐)")

    print(f"\n【ユースケース別トップ3推奨】")
    for usecase, repos in list(usecase_recommendations.items())[:5]:
        print(f"\n  🎯 {usecase}:")
        for i, repo in enumerate(repos[:3], 1):
            print(f"    {i}. {repo['name']} (スコア:{repo['total_score']:.1f}/60)")

    print("\n" + "=" * 80)
    print("✅ Phase 12 - 高品質リポジトリ分析完了")
    print("=" * 80)
    print(f"\n出力ファイル:")
    print(f"  詳細分析: {HIGH_QUALITY_ANALYSIS}")
    print(f"  カテゴリマッピング: {CATEGORY_MAPPING}")
    print(f"  ユースケース別推奨: {USECASE_RECOMMENDATIONS}")
    print(f"\n次のステップ: カテゴリ分類システム実装")


if __name__ == "__main__":
    main()
