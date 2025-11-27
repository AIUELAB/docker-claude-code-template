#!/usr/bin/env python3
"""
GitHub PR作成機能のテストスクリプト
"""

import asyncio
import os
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.github_integration import GitHubConfig, GitHubPRManager


async def test_github_config():
    """GitHub設定のテスト"""
    print("=" * 60)
    print("GitHub設定のテスト")
    print("=" * 60)

    try:
        config = GitHubConfig.from_env()
        print(f"✅ GitHub設定を読み込みました")
        print(f"   Owner: {config.owner}")
        print(f"   Repo: {config.repo}")
        print(f"   Token: {config.token[:10]}...")
        return config
    except ValueError as e:
        print(f"❌ エラー: {e}")
        print("\n.envファイルに以下を設定してください:")
        print("  GITHUB_OWNER=your-username")
        print("  GITHUB_REPO=your-repo")
        print("  GITHUB_TOKEN=your-token")
        return None


async def test_list_branches(manager: GitHubPRManager):
    """ブランチ一覧取得のテスト"""
    print("\n" + "=" * 60)
    print("ブランチ一覧取得のテスト")
    print("=" * 60)

    try:
        # Note: ブランチ一覧を取得するには別のAPIエンドポイントを使用
        # ここではmainブランチの存在確認として実装
        import aiohttp

        async with aiohttp.ClientSession() as session:
            url = f"{manager.config.base_url}/repos/{manager.config.owner}/{manager.config.repo}/branches"
            async with session.get(url, headers=manager.headers) as response:
                if response.status == 200:
                    branches = await response.json()
                    print(f"✅ ブランチ一覧を取得しました ({len(branches)}件)")
                    for branch in branches[:5]:  # 最初の5件のみ表示
                        print(f"   - {branch['name']}")
                    return True
                else:
                    error_text = await response.text()
                    print(f"❌ エラー (status: {response.status}): {error_text}")
                    return False
    except Exception as e:
        print(f"❌ エラー: {e}")
        return False


async def test_create_test_pr(manager: GitHubPRManager):
    """テストPR作成（DRY RUN）"""
    print("\n" + "=" * 60)
    print("テストPR作成（シミュレーション）")
    print("=" * 60)

    test_article = {
        "canonical_url": "https://openai.com/index/test-article",
        "site": "openai",
        "title": "Test Article for GitHub PR Integration",
        "summary": "This is a test article to verify GitHub PR creation functionality.",
        "published_at": "2025-11-03T00:00:00",
        "total_score": 85.0,
        "quality_score": 80.0,
        "security_score": 85.0,
        "compatibility_score": 90.0,
    }

    print("📝 テスト記事情報:")
    print(f"   タイトル: {test_article['title']}")
    print(f"   URL: {test_article['canonical_url']}")
    print(f"   スコア: {test_article['total_score']:.1f}/100")

    print("\n⚠️  実際のPR作成はスキップします（DRY RUN）")
    print("   以下の内容でPRが作成されます:")

    from src.tech_auto_adopter.github_integration import generate_pr_template

    title, body = generate_pr_template(test_article)
    print(f"\nPRタイトル: {title}")
    print(f"\nPR本文 (抜粋):")
    print("-" * 60)
    print(body[:500] + "...")
    print("-" * 60)

    print("\n✅ PR作成のシミュレーションが完了しました")
    return True


async def main():
    """メインテスト"""
    print("🚀 GitHub PR作成機能のテスト開始\n")

    # 設定テスト
    config = await test_github_config()
    if not config:
        return

    # マネージャー作成
    manager = GitHubPRManager(config)

    # ブランチ一覧テスト
    if not await test_list_branches(manager):
        print("\n⚠️  GitHub APIへのアクセスに問題があります")
        print("   トークンとリポジトリの権限を確認してください")
        return

    # PRテスト（DRY RUN）
    await test_create_test_pr(manager)

    print("\n" + "=" * 60)
    print("✅ すべてのテストが完了しました")
    print("=" * 60)
    print("\n次のステップ:")
    print("1. .envファイルのGITHUB_OWNERとGITHUB_REPOを実際の値に変更")
    print("2. ダッシュボードからPR作成を実行してテスト")
    print("3. 作成されたPRをGitHub上で確認")


if __name__ == "__main__":
    asyncio.run(main())
