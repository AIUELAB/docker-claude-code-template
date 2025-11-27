#!/usr/bin/env python3
"""
GitHub MCP Integration テストスクリプト

このスクリプトは、GitHub Issue作成機能のテストデータを生成します。
Claude Codeが実行時に、MCP toolsを使ってIssueを作成します。
"""

import os
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# .env.mcpファイルを読み込み
env_mcp_path = project_root / '.env.mcp'
if env_mcp_path.exists():
    with open(env_mcp_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value

from src.tech_auto_adopter.news_crawler.models import NewsArticle
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory
from src.tech_auto_adopter.news_crawler.github_integration import GitHubIntegration


def create_test_article() -> NewsArticle:
    """テスト用記事を作成"""
    test_article = NewsArticle(
        canonical_url="https://www.anthropic.com/news/claude-code-mcp-integration",
        url="https://www.anthropic.com/news/claude-code-mcp-integration",
        site="anthropic",
        lang="en",
        title="Introducing Claude Code MCP Integration",
        summary="Anthropic announces new MCP integration for Claude Code, enabling seamless tool usage and enhanced development workflows.",
        content_text="Full article content about MCP integration...",
        tags=["mcp", "claude", "integration", "development"],
        published_at=datetime(2025, 11, 2, 10, 0, 0),
        fetched_at=datetime.now(),
    )

    # ハッシュ生成
    test_article.generate_hashes()
    test_article.estimate_reading_time()

    return test_article


def create_test_evaluation(article: NewsArticle) -> TechEvaluation:
    """テスト用評価を作成"""
    tech_article = TechArticle(
        title=article.title,
        url=article.canonical_url,
        source=TechSource.GITHUB,
        category=TechCategory.DEV_TOOL,
        description=article.summary or "",
        content=article.content_text or "",
        tags=article.tags or [],
        published_at=article.published_at,
        discovered_at=article.fetched_at,
    )

    test_evaluation = TechEvaluation(
        article=tech_article,
        popularity_score=90.0,
        quality_score=95.0,
        security_score=85.0,
        compatibility_score=92.0,
        ai_evaluation={
            'summary': 'Excellent MCP integration announcement with clear benefits',
            'pros': [
                'Seamless tool integration',
                'Enhanced developer experience',
                'Well-documented API'
            ],
            'cons': [
                'Requires MCP server setup'
            ]
        },
        ai_recommendation='Strongly recommended for adoption'
    )

    return test_evaluation


def main():
    """メイン関数"""
    print("\n" + "="*60)
    print("GitHub MCP Integration テスト")
    print("="*60 + "\n")

    # 環境変数確認
    github_owner = os.getenv('GITHUB_OWNER')
    github_repo = os.getenv('GITHUB_REPO')
    github_token = os.getenv('GITHUB_TOKEN')

    print("📋 環境変数確認:")
    print(f"   GITHUB_OWNER: {github_owner or '❌ 未設定'}")
    print(f"   GITHUB_REPO: {github_repo or '❌ 未設定'}")
    print(f"   GITHUB_TOKEN: {'✅ 設定済み' if github_token else '❌ 未設定'}")
    print()

    if not all([github_owner, github_repo, github_token]):
        print("❌ 環境変数が不足しています。.env.mcpファイルを確認してください。")
        sys.exit(1)

    # テストデータ作成
    print("📝 テストデータ作成中...")
    test_article = create_test_article()
    test_evaluation = create_test_evaluation(test_article)
    print(f"   記事タイトル: {test_article.title}")
    print(f"   総合スコア: {test_evaluation.total_score:.1f}/100")
    print(f"   採用推奨: {'✅ Yes' if test_evaluation.should_adopt else '❌ No'}")
    print()

    # GitHub統合初期化
    print("🔧 GitHub統合システム初期化中...")
    github = GitHubIntegration(
        enable_pr=False,  # テスト時はPRを無効化
        enable_issue=True
    )

    if not github.is_configured():
        print("❌ GitHub統合が正しく設定されていません。")
        sys.exit(1)

    print(f"   リポジトリ: {github.repo_owner}/{github.repo_name}")
    print(f"   Issue作成: {'✅ 有効' if github.enable_issue else '❌ 無効'}")
    print(f"   PR作成: {'✅ 有効' if github.enable_pr else '❌ 無効'}")
    print()

    # Issue本文プレビュー
    print("📄 Issue本文プレビュー:")
    print("-" * 60)
    issue_body = github._generate_issue_body(test_article, test_evaluation)
    print(issue_body)
    print("-" * 60)
    print()

    # ラベル確認
    labels = github._determine_labels(test_article, test_evaluation)
    print(f"🏷️  ラベル: {', '.join(labels)}")
    print()

    # 📋 重要: 次のステップ
    print("=" * 60)
    print("⚠️  次のステップ（Claude Codeが実行）")
    print("=" * 60)
    print()
    print("このスクリプトはテストデータの準備のみを行います。")
    print("実際のIssue作成は、Claude Codeが以下のMCPツールを使用します：")
    print()
    print("  mcp__github__issue_write(")
    print("      method='create',")
    print(f"      owner='{github_owner}',")
    print(f"      repo='{github_repo}',")
    print(f"      title='[Tech Article] {test_article.title}',")
    print("      body='<上記のIssue本文>',")
    print(f"      labels={labels}")
    print("  )")
    print()
    print("="*60)
    print("✅ テストデータ準備完了")
    print("="*60)
    print()
    print("次のコマンドで、Claude CodeにIssue作成を依頼してください：")
    print()
    print('  "このテスト記事のGitHub Issueを作成して"')
    print()


if __name__ == '__main__':
    main()
