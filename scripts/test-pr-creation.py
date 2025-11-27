#!/usr/bin/env python3
"""
GitHub PR作成テストスクリプト

Phase 6.2の実装をテストし、実際の記事でPRワークフローを検証します。
"""

import os
import sys
import sqlite3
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
from src.tech_auto_adopter.news_crawler.document_generator import DocumentGenerator
from src.tech_auto_adopter.news_crawler.github_integration import GitHubIntegration
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory


def get_article_from_db(url: str) -> dict:
    """データベースから記事を取得"""
    conn = sqlite3.connect('.tech_cache/news_articles.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.execute('SELECT * FROM articles WHERE canonical_url = ? LIMIT 1', (url,))
    article_row = cursor.fetchone()

    if not article_row:
        conn.close()
        raise ValueError(f"記事が見つかりません: {url}")

    article_dict = dict(article_row)
    conn.close()
    return article_dict


def dict_to_newsarticle(article_dict: dict) -> NewsArticle:
    """辞書をNewsArticleに変換"""
    import json
    from dateutil import parser as date_parser

    article = NewsArticle(
        canonical_url=article_dict['canonical_url'],
        url=article_dict['url'],
        site=article_dict['site'],
        lang=article_dict['lang'],
        title=article_dict['title'],
        summary=article_dict.get('summary'),
        content_text=article_dict.get('content_text'),
        tags=json.loads(article_dict.get('tags', '[]')),
        fetched_at=date_parser.parse(article_dict['fetched_at'])
    )

    if article_dict.get('published_at'):
        try:
            article.published_at = date_parser.parse(article_dict['published_at'])
        except:
            pass

    return article


def create_evaluation(article: NewsArticle) -> TechEvaluation:
    """簡易評価作成"""
    source_mapping = {
        'github': TechSource.GITHUB,
        'openai': TechSource.HACKERNEWS,
        'anthropic': TechSource.HACKERNEWS,
        'cursor': TechSource.HACKERNEWS,
    }

    tech_article = TechArticle(
        title=article.title,
        url=article.canonical_url,
        source=source_mapping.get(article.site, TechSource.HACKERNEWS),
        category=TechCategory.DEV_TOOL,
        description=article.summary or '',
        content=article.content_text or '',
        tags=article.tags,
        published_at=article.published_at,
        discovered_at=article.fetched_at,
    )

    # スコア計算
    popularity = 85.0
    quality = 85.0

    # Anthropic記事はボーナス
    if 'anthropic' in article.site.lower():
        quality += 10.0

    evaluation = TechEvaluation(
        article=tech_article,
        popularity_score=popularity,
        quality_score=min(quality, 100.0),
        security_score=85.0,
        compatibility_score=78.0,
        ai_evaluation={'summary': f'Article: {article.title[:50]}...'},
        ai_recommendation='Recommended'
    )

    return evaluation


def main():
    """メイン処理"""
    print("\n" + "="*70)
    print("GitHub PR作成テスト - Phase 6.2")
    print("="*70 + "\n")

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
        print("❌ 環境変数が不足しています。")
        sys.exit(1)

    # テスト記事URL（採用履歴から最初の1件を使用）
    test_url = "https://openai.com/business/fine-tuning-gpt-4o-webinar"

    print(f"📰 テスト記事: {test_url}")
    print()

    # データベースから記事取得
    print("📊 記事データを取得中...")
    article_dict = get_article_from_db(test_url)
    article = dict_to_newsarticle(article_dict)
    print(f"   タイトル: {article.title}")
    print(f"   サイト: {article.site}")
    print()

    # 評価作成
    print("📈 評価スコア計算中...")
    evaluation = create_evaluation(article)
    print(f"   総合スコア: {evaluation.total_score:.1f}/100")
    print(f"   採用推奨: {'✅ Yes' if evaluation.should_adopt else '❌ No'}")
    print()

    # ドキュメント生成
    print("📝 Markdownドキュメント生成中...")
    doc_generator = DocumentGenerator()
    document_path = doc_generator.generate_document(article, evaluation)
    print(f"   ファイル: {document_path}")
    print(f"   サイズ: {document_path.stat().st_size} bytes")
    print()

    # PR作成準備
    print("🔧 GitHub統合システム初期化中...")
    github = GitHubIntegration(enable_pr=True, enable_issue=False)
    print(f"   リポジトリ: {github.repo_owner}/{github.repo_name}")
    print(f"   PR作成: {'✅ 有効' if github.enable_pr else '❌ 無効'}")
    print()

    # PR情報生成
    print("="*70)
    print("📋 PR作成準備")
    print("="*70)
    print()

    # PR作成準備（ログ出力）
    pr_url = github.create_pr(
        article=article,
        evaluation=evaluation,
        document_path=str(document_path)
    )

    print()
    print("="*70)
    print("⚠️  次のステップ（Claude Codeが実行）")
    print("="*70)
    print()
    print("上記のMCP tool呼び出しを実行してPRを作成します。")
    print()
    print(f"ドキュメントパス: {document_path}")
    print(f"ドキュメント確認: cat {document_path}")
    print()


if __name__ == '__main__':
    main()
