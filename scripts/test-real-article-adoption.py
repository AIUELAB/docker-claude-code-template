#!/usr/bin/env python3
"""
実記事自動採用テストスクリプト

クローラーで取得した実際の記事を評価し、
スコア70以上の記事をGitHub Issueとして自動作成します。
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
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory
from src.tech_auto_adopter.news_crawler.github_integration import GitHubIntegration


def get_latest_articles(limit: int = 10) -> list[dict]:
    """最新記事を取得"""
    conn = sqlite3.connect('.tech_cache/news_articles.db')
    conn.row_factory = sqlite3.Row

    cursor = conn.execute('''
        SELECT *
        FROM articles
        WHERE hash_content IS NOT NULL
        ORDER BY fetched_at DESC
        LIMIT ?
    ''', (limit,))

    articles = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return articles


def dict_to_newsarticle(article_dict: dict) -> NewsArticle:
    """辞書をNewsArticleオブジェクトに変換"""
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
        content_html=article_dict.get('content_html'),
        author=article_dict.get('author'),
        tags=json.loads(article_dict.get('tags', '[]')),
        hero_image_url=article_dict.get('hero_image_url'),
        og_meta=json.loads(article_dict.get('og_meta', '{}')),
        twitter_meta=json.loads(article_dict.get('twitter_meta', '{}')),
        reading_time=article_dict.get('reading_time'),
        hash_content=article_dict.get('hash_content'),
        hash_main=article_dict.get('hash_main'),
        etag=article_dict.get('etag'),
        last_modified=article_dict.get('last_modified'),
        source_type=article_dict.get('source_type', 'rss'),
        extraction_confidence=article_dict.get('extraction_confidence', 1.0)
    )

    # 日付パース
    if article_dict.get('published_at'):
        try:
            article.published_at = date_parser.parse(article_dict['published_at'])
        except:
            pass

    if article_dict.get('fetched_at'):
        try:
            article.fetched_at = date_parser.parse(article_dict['fetched_at'])
        except:
            article.fetched_at = datetime.now()

    return article


def simple_evaluate_article(article: NewsArticle) -> TechEvaluation:
    """
    シンプルな記事評価（デモ用）

    実際の本番環境では、Phase 4で実装した
    NewsEvaluatorIntegrationを使用します。
    """
    # ソースマッピング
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
        description=article.summary or "",
        content=article.content_text or "",
        tags=article.tags or [],
        published_at=article.published_at,
        discovered_at=article.fetched_at,
    )

    # シンプルなスコアリング（デモ用）
    popularity_score = 75.0
    quality_score = 80.0
    security_score = 85.0
    compatibility_score = 78.0

    # タイトルに特定キーワードがあればボーナス
    keywords = ['claude', 'mcp', 'ai', 'gpt', 'openai', 'anthropic']
    title_lower = article.title.lower()
    if any(keyword in title_lower for keyword in keywords):
        popularity_score += 10
        quality_score += 5

    # 要約があれば品質スコアアップ
    if article.summary and len(article.summary) > 100:
        quality_score += 5

    # コンテンツがあれば品質スコアアップ
    if article.content_text and len(article.content_text) > 500:
        quality_score += 5

    evaluation = TechEvaluation(
        article=tech_article,
        popularity_score=min(popularity_score, 100.0),
        quality_score=min(quality_score, 100.0),
        security_score=security_score,
        compatibility_score=compatibility_score,
        ai_evaluation={
            'summary': f'Article about {article.title[:50]}...',
            'pros': ['Relevant topic', 'Good source'],
            'cons': []
        },
        ai_recommendation='Recommended for review'
    )

    return evaluation


def main():
    """メイン関数"""
    print("\n" + "="*70)
    print("実記事自動採用テスト - Phase 6.1拡張")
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

    # GitHub統合初期化
    github = GitHubIntegration(enable_pr=False, enable_issue=True)

    # 最新記事を取得
    print("📰 最新記事を取得中...")
    articles_dict = get_latest_articles(limit=5)
    print(f"   取得件数: {len(articles_dict)}件")
    print()

    # 各記事を評価
    candidates = []

    for i, article_dict in enumerate(articles_dict, 1):
        print(f"{'='*70}")
        print(f"📝 記事 {i}: {article_dict['title'][:60]}...")
        print(f"{'='*70}")
        print(f"   URL: {article_dict['canonical_url']}")
        print(f"   サイト: {article_dict['site']}")
        print()

        # NewsArticleオブジェクトに変換
        article = dict_to_newsarticle(article_dict)

        # 評価
        evaluation = simple_evaluate_article(article)

        print(f"📊 評価スコア:")
        print(f"   総合スコア: {evaluation.total_score:.1f}/100")
        print(f"   人気度: {evaluation.popularity_score:.1f}/100")
        print(f"   品質: {evaluation.quality_score:.1f}/100")
        print(f"   セキュリティ: {evaluation.security_score:.1f}/100")
        print(f"   互換性: {evaluation.compatibility_score:.1f}/100")
        print()

        # スコア70以上なら候補に追加
        if evaluation.should_adopt:
            print(f"✅ 採用推奨（スコア {evaluation.total_score:.1f} >= 70.0）")
            candidates.append((article, evaluation))

            # Issue本文プレビュー
            print()
            print("📄 Issue本文プレビュー:")
            print("-" * 70)
            issue_body = github._generate_issue_body(article, evaluation)
            # 最初の5行のみ表示
            preview_lines = issue_body.split('\n')[:8]
            print('\n'.join(preview_lines))
            print("...")
            print("-" * 70)
        else:
            print(f"⏭️  スキップ（スコア {evaluation.total_score:.1f} < 70.0）")

        print()

    # 採用候補まとめ
    print("="*70)
    print(f"📋 採用候補: {len(candidates)}件")
    print("="*70)
    print()

    if not candidates:
        print("❌ スコア70以上の記事がありませんでした。")
        return

    # 各候補のIssue作成情報を表示
    for i, (article, evaluation) in enumerate(candidates, 1):
        print(f"{i}. {article.title[:60]}...")
        print(f"   スコア: {evaluation.total_score:.1f}/100")
        print(f"   URL: {article.canonical_url}")
        print()

    print("="*70)
    print("⚠️  次のステップ（Claude Codeが実行）")
    print("="*70)
    print()
    print("これらの記事のGitHub Issueを作成するには、")
    print("Claude Codeに以下のように依頼してください：")
    print()
    print(f'  "{len(candidates)}件の採用候補記事のGitHub Issueを作成して"')
    print()
    print("または、個別に作成：")
    print()
    for i, (article, evaluation) in enumerate(candidates, 1):
        print(f"  記事{i}: \"{article.title[:40]}... のIssueを作成\"")
    print()


if __name__ == '__main__':
    main()
