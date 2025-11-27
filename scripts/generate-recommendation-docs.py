#!/usr/bin/env python3
"""
Phase 13: 推奨リストMarkdown生成

Phase 12で作成したカテゴリ別・ユースケース別推奨リストを
見やすいMarkdown形式のドキュメントとして生成します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"
DOCS_DIR = PROJECT_ROOT / "docs"

# 入力ファイル
CATEGORY_MAPPING = TECH_CACHE / "phase12_category_mapping.json"
USECASE_RECOMMENDATIONS = TECH_CACHE / "phase12_usecase_recommendations.json"
HIGH_QUALITY_ANALYSIS = TECH_CACHE / "phase12_high_quality_analysis.json"

# 出力ファイル
CATEGORY_README = DOCS_DIR / "RECOMMENDED_REPOS_BY_CATEGORY.md"
USECASE_README = DOCS_DIR / "RECOMMENDED_REPOS_BY_USECASE.md"
MASTER_README = DOCS_DIR / "CLAUDE_RECOMMENDED_REPOSITORIES.md"


def generate_category_readme(category_data: Dict) -> str:
    """
    カテゴリ別推奨リストMarkdown生成

    Args:
        category_data: カテゴリマッピングデータ

    Returns:
        Markdown文字列
    """
    categories = category_data.get("categories", {})

    # カテゴリ名の日本語マッピング
    category_names_ja = {
        "claude-official": "Claude/Anthropic公式",
        "claude-related": "Claude関連プロジェクト",
        "mcp-integration": "MCP統合",
        "ai-dev-tools": "AI開発ツール",
        "chat-interface": "チャット/対話インターフェース",
        "agent-workflow": "エージェント/ワークフロー",
        "prompt-management": "プロンプト管理",
        "ui-frontend": "UI/フロントエンド",
        "backend-api": "バックエンド/API",
        "data-processing": "データ処理",
        "dev-support": "開発支援",
        "docs-learning": "ドキュメント/学習",
        "integration-plugin": "統合/プラグイン",
        "other": "その他"
    }

    md = f"""# Claude開発者向け推奨リポジトリ - カテゴリ別

**最終更新**: {datetime.now().strftime('%Y-%m-%d')}
**総カテゴリ数**: {len(categories)}
**総リポジトリ数**: {sum(len(repos) for repos in categories.values())}

このドキュメントは、Claude/Anthropic開発に役立つ高品質なGitHubリポジトリを
カテゴリ別に分類したものです。各リポジトリはスター数順にソートされています。

---

## 📋 目次

"""

    # 目次生成
    sorted_categories = sorted(categories.items(), key=lambda x: len(x[1]), reverse=True)
    for category, repos in sorted_categories:
        ja_name = category_names_ja.get(category, category)
        md += f"- [{ja_name}](#{category.replace('_', '-').replace('/', '')}) ({len(repos)}件)\n"

    md += "\n---\n\n"

    # 各カテゴリの詳細
    for category, repos in sorted_categories:
        ja_name = category_names_ja.get(category, category)
        md += f"## {ja_name}\n\n"
        md += f"**リポジトリ数**: {len(repos)}件\n\n"

        # トップ10のみ表示
        for i, repo in enumerate(repos[:10], 1):
            md += f"### {i}. [{repo['name']}]({repo['url']})\n\n"
            md += f"- ⭐ **スター数**: {repo['stars']:,}\n"
            md += f"- 📊 **スコア**: {repo['total_score']:.1f}/60\n"

            if repo.get('language'):
                md += f"- 💻 **言語**: {repo['language']}\n"

            if repo.get('description'):
                md += f"- 📝 **説明**: {repo['description']}\n"

            md += "\n"

        if len(repos) > 10:
            md += f"*（他{len(repos) - 10}件のリポジトリがあります）*\n\n"

        md += "---\n\n"

    return md


def generate_usecase_readme(usecase_data: Dict) -> str:
    """
    ユースケース別推奨リストMarkdown生成

    Args:
        usecase_data: ユースケース推奨データ

    Returns:
        Markdown文字列
    """
    usecases = usecase_data.get("usecases", {})

    # ユースケース名の日本語マッピング
    usecase_names_ja = {
        "claude-development": "Claude/Anthropic開発",
        "mcp-server-development": "MCPサーバー開発",
        "ai-assisted-coding": "AI支援コーディング",
        "conversational-ai": "対話型AI",
        "ai-automation": "AI自動化",
        "prompt-engineering": "プロンプトエンジニアリング",
        "ui-development": "UI開発",
        "backend-development": "バックエンド開発",
        "code-review": "コードレビュー",
        "testing-qa": "テスト/QA",
        "devops-deployment": "DevOps/デプロイ",
        "documentation": "ドキュメント作成",
        "learning-education": "学習/教育",
        "general-purpose": "汎用"
    }

    # カテゴリ名の日本語マッピング
    category_names_ja = {
        "claude-official": "Claude/Anthropic公式",
        "claude-related": "Claude関連",
        "mcp-integration": "MCP統合",
        "ai-dev-tools": "AI開発ツール",
        "chat-interface": "チャット/対話",
        "agent-workflow": "エージェント/ワークフロー",
        "prompt-management": "プロンプト管理",
        "ui-frontend": "UI/フロントエンド",
        "backend-api": "バックエンド/API",
        "data-processing": "データ処理",
        "dev-support": "開発支援",
        "docs-learning": "ドキュメント/学習",
        "integration-plugin": "統合/プラグイン",
        "other": "その他"
    }

    md = f"""# Claude開発者向け推奨リポジトリ - ユースケース別

**最終更新**: {datetime.now().strftime('%Y-%m-%d')}
**総ユースケース数**: {len(usecases)}
**推奨リポジトリ数**: {sum(len(repos) for repos in usecases.values())}

このドキュメントは、Claude/Anthropic開発に役立つ高品質なGitHubリポジトリを
ユースケース別に分類したものです。各ユースケースでトップ10を推奨しています。

---

## 📋 目次

"""

    # 目次生成
    sorted_usecases = sorted(usecases.items(), key=lambda x: len(x[1]), reverse=True)
    for usecase, repos in sorted_usecases:
        ja_name = usecase_names_ja.get(usecase, usecase)
        md += f"- [{ja_name}](#{usecase.replace('_', '-').replace('/', '')}) (トップ{len(repos)}推奨)\n"

    md += "\n---\n\n"

    # 各ユースケースの詳細
    for usecase, repos in sorted_usecases:
        ja_name = usecase_names_ja.get(usecase, usecase)
        md += f"## {ja_name}\n\n"
        md += f"**推奨リポジトリ数**: {len(repos)}件（スコア順）\n\n"

        for i, repo in enumerate(repos, 1):
            md += f"### {i}. [{repo['name']}]({repo['url']})\n\n"
            md += f"- 📊 **スコア**: {repo['total_score']:.1f}/60\n"
            md += f"- ⭐ **スター数**: {repo['stars']:,}\n"

            if repo.get('language'):
                md += f"- 💻 **言語**: {repo['language']}\n"

            if repo.get('categories'):
                categories_ja = [category_names_ja.get(c, c) for c in repo['categories']]
                md += f"- 🏷️ **カテゴリ**: {', '.join(categories_ja[:3])}\n"

            if repo.get('description'):
                md += f"- 📝 **説明**: {repo['description']}\n"

            md += "\n"

        md += "---\n\n"

    return md


def generate_master_readme(analysis_data: Dict, category_data: Dict, usecase_data: Dict) -> str:
    """
    統合README生成

    Args:
        analysis_data: 高品質分析データ
        category_data: カテゴリマッピングデータ
        usecase_data: ユースケース推奨データ

    Returns:
        Markdown文字列
    """
    stats = analysis_data.get("statistics", {})
    repositories = analysis_data.get("repositories", [])

    # トップ10リポジトリ（スター数順）
    top_repos = sorted(repositories, key=lambda x: x.get("github_stars", 0), reverse=True)[:10]

    md = f"""# Claude開発者向け推奨GitHubリポジトリ総合ガイド

**最終更新**: {datetime.now().strftime('%Y-%m-%d')}
**総リポジトリ数**: {len(repositories)}件（高品質のみ）
**総カテゴリ数**: {len(category_data.get('categories', {}))}
**総ユースケース数**: {len(usecase_data.get('usecases', {}))}

このガイドは、Claude/Anthropic開発に役立つ高品質なGitHubリポジトリを
**自動分析・評価・分類**したものです。

すべてのリポジトリは以下の基準で選定されています：
- ✅ **高品質**: 総合スコア70%以上（42/60点以上）
- ✅ **Claude関連**: Claude/Anthropic開発に直接関連
- ✅ **アクティブ**: 定期的に更新されているプロジェクト

---

## 📚 ドキュメント

- **[カテゴリ別推奨リポジトリ](RECOMMENDED_REPOS_BY_CATEGORY.md)** - 12カテゴリで分類
- **[ユースケース別推奨リポジトリ](RECOMMENDED_REPOS_BY_USECASE.md)** - 13ユースケースで分類

---

## 📊 統計サマリー

### カテゴリ分布（トップ5）

| カテゴリ | 件数 | 割合 |
|---------|------|------|
"""

    # カテゴリ統計
    category_dist = stats.get("category_distribution", {})
    sorted_categories = sorted(category_dist.items(), key=lambda x: x[1], reverse=True)[:5]
    for category, count in sorted_categories:
        percentage = (count / len(repositories)) * 100
        md += f"| {category} | {count}件 | {percentage:.1f}% |\n"

    md += "\n### ユースケース分布（トップ5）\n\n"
    md += "| ユースケース | 件数 | 割合 |\n"
    md += "|-------------|------|------|\n"

    # ユースケース統計
    usecase_dist = stats.get("usecase_distribution", {})
    sorted_usecases = sorted(usecase_dist.items(), key=lambda x: x[1], reverse=True)[:5]
    for usecase, count in sorted_usecases:
        percentage = (count / len(repositories)) * 100
        md += f"| {usecase} | {count}件 | {percentage:.1f}% |\n"

    md += "\n### 言語分布（トップ5）\n\n"
    md += "| 言語 | 件数 | 割合 |\n"
    md += "|------|------|------|\n"

    # 言語統計
    language_dist = stats.get("language_distribution", {})
    sorted_languages = sorted(language_dist.items(), key=lambda x: x[1], reverse=True)[:5]
    for language, count in sorted_languages:
        percentage = (count / len(repositories)) * 100
        md += f"| {language} | {count}件 | {percentage:.1f}% |\n"

    md += "\n---\n\n"
    md += "## 🏆 トップ10リポジトリ（スター数順）\n\n"

    for i, repo in enumerate(top_repos, 1):
        md += f"### {i}. [{repo.get('title')}]({repo.get('github_url')})\n\n"
        md += f"- ⭐ **スター数**: {repo.get('github_stars', 0):,}\n"
        md += f"- 📊 **スコア**: {repo.get('total_score', 0):.1f}/60\n"

        if repo.get('github_language'):
            md += f"- 💻 **言語**: {repo.get('github_language')}\n"

        if repo.get('categories'):
            md += f"- 🏷️ **カテゴリ**: {', '.join(repo.get('categories', [])[:3])}\n"

        if repo.get('description'):
            md += f"- 📝 **説明**: {repo.get('description')[:100]}\n"

        md += "\n"

    md += "---\n\n"
    md += "## 🔍 リポジトリ検索方法\n\n"
    md += "### カテゴリで探す\n\n"
    md += "[カテゴリ別推奨リポジトリ](RECOMMENDED_REPOS_BY_CATEGORY.md)から以下のカテゴリを参照：\n\n"

    for category, count in sorted_categories[:5]:
        md += f"- **{category}** ({count}件)\n"

    md += "\n### ユースケースで探す\n\n"
    md += "[ユースケース別推奨リポジトリ](RECOMMENDED_REPOS_BY_USECASE.md)から以下のユースケースを参照：\n\n"

    for usecase, count in sorted_usecases[:5]:
        md += f"- **{usecase}** ({count}件のトップ推奨)\n"

    md += "\n---\n\n"
    md += "## 📖 このガイドについて\n\n"
    md += f"このガイドは、Tech Auto-Adopterシステム（Phase 5-13）により自動生成されています。\n\n"
    md += "**データ収集方法**:\n"
    md += "1. GitHub Search APIによる直接検索\n"
    md += "2. topic tag・スター数によるフィルタリング\n"
    md += "3. Popularity・Relevance・Noveltyの3軸評価\n"
    md += "4. 自動カテゴリ分類とユースケース決定\n\n"
    md += "**更新頻度**: 月次更新予定\n\n"
    md += "---\n\n"
    md += f"**生成日**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    md += "**Tech Auto-Adopter**: Phase 5-13完了\n"

    return md


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 13: 推奨リストMarkdown生成")
    print("=" * 80)

    # 1. データ読み込み
    print("\n📂 データファイルを読み込み中...")

    with open(CATEGORY_MAPPING, 'r', encoding='utf-8') as f:
        category_data = json.load(f)
    print(f"  ✅ カテゴリマッピング読み込み完了")

    with open(USECASE_RECOMMENDATIONS, 'r', encoding='utf-8') as f:
        usecase_data = json.load(f)
    print(f"  ✅ ユースケース推奨読み込み完了")

    with open(HIGH_QUALITY_ANALYSIS, 'r', encoding='utf-8') as f:
        analysis_data = json.load(f)
    print(f"  ✅ 高品質分析データ読み込み完了")

    # 2. Markdown生成
    print("\n📝 Markdownドキュメントを生成中...")

    # カテゴリ別README
    print("\n  🔨 カテゴリ別推奨リスト生成中...")
    category_md = generate_category_readme(category_data)
    with open(CATEGORY_README, 'w', encoding='utf-8') as f:
        f.write(category_md)
    print(f"  ✅ {CATEGORY_README}")

    # ユースケース別README
    print("\n  🔨 ユースケース別推奨リスト生成中...")
    usecase_md = generate_usecase_readme(usecase_data)
    with open(USECASE_README, 'w', encoding='utf-8') as f:
        f.write(usecase_md)
    print(f"  ✅ {USECASE_README}")

    # 統合README
    print("\n  🔨 統合READMEを生成中...")
    master_md = generate_master_readme(analysis_data, category_data, usecase_data)
    with open(MASTER_README, 'w', encoding='utf-8') as f:
        f.write(master_md)
    print(f"  ✅ {MASTER_README}")

    # 3. レポート表示
    print("\n" + "=" * 80)
    print("📊 Phase 13 Markdown生成結果")
    print("=" * 80)

    print(f"\n【生成ファイル】")
    print(f"  1. {CATEGORY_README.name} - カテゴリ別推奨リスト")
    print(f"  2. {USECASE_README.name} - ユースケース別推奨リスト")
    print(f"  3. {MASTER_README.name} - 統合README")

    print(f"\n【統計】")
    print(f"  総リポジトリ数: {len(analysis_data.get('repositories', []))}件")
    print(f"  総カテゴリ数: {len(category_data.get('categories', {}))}カテゴリ")
    print(f"  総ユースケース数: {len(usecase_data.get('usecases', {}))}ユースケース")

    print("\n" + "=" * 80)
    print("✅ Phase 13 - Markdown生成完了")
    print("=" * 80)
    print(f"\n次のステップ: Phase 13完了レポート作成")


if __name__ == "__main__":
    main()
