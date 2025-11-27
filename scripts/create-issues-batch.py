#!/usr/bin/env python3
"""
複数記事のGitHub Issue一括作成スクリプト
"""

import os
import sys
import sqlite3
import json
from pathlib import Path
from dateutil import parser as date_parser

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
from src.tech_auto_adopter.news_crawler.github_integration import GitHubIntegration
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory

# 残りの記事URLリスト（Issue #2は作成済み）
ARTICLE_URLS = [
    'https://openai.com/index/openai-five-benchmark',
    'https://www.anthropic.com/news/expanding-global-operations-to-india',
    'https://www.anthropic.com/news/introducing-the-anthropic-national-security-and-public-sector-advisory-council',
    'https://www.anthropic.com/news/max-plan',
]

def get_article_from_db(url: str) -> dict:
    """データベースから記事を取得"""
    conn = sqlite3.connect('.tech_cache/news_articles.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.execute('SELECT * FROM articles WHERE canonical_url = ? LIMIT 1', (url,))
    article_dict = dict(cursor.fetchone())
    conn.close()
    return article_dict

def dict_to_newsarticle(article_dict: dict) -> NewsArticle:
    """辞書をNewsArticleに変換"""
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
    tech_article = TechArticle(
        title=article.title,
        url=article.canonical_url,
        source=TechSource.HACKERNEWS,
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
    github = GitHubIntegration(enable_pr=False, enable_issue=True)

    print(f"\n{'='*70}")
    print(f"GitHub Issue 一括作成（残り{len(ARTICLE_URLS)}件）")
    print(f"{'='*70}\n")

    for i, url in enumerate(ARTICLE_URLS, 1):
        print(f"[{i}/{len(ARTICLE_URLS)}] 処理中: {url}")

        # データ準備
        article_dict = get_article_from_db(url)
        article = dict_to_newsarticle(article_dict)
        evaluation = create_evaluation(article)

        # Issue情報生成
        title = f"[Tech Article] {article.title}"
        body = github._generate_issue_body(article, evaluation)
        labels = github._determine_labels(article, evaluation)

        print(f"  タイトル: {article.title}")
        print(f"  スコア: {evaluation.total_score:.1f}/100")
        print(f"  ラベル: {', '.join(labels)}")
        print()

        # Issue作成情報を出力（Claude Codeが使用）
        print("  mcp__github__issue_write(")
        print(f"      method='create',")
        print(f"      owner='{os.getenv('GITHUB_OWNER')}',")
        print(f"      repo='{os.getenv('GITHUB_REPO')}',")
        print(f"      title='{title}',")
        print(f"      body='<Issue本文>',")
        print(f"      labels={labels}")
        print("  )")
        print()
        print("-" * 70)
        print()

    print(f"{'='*70}")
    print("✅ Issue作成準備完了")
    print(f"{'='*70}\n")
    print("Claude Codeが各Issue作成ツールを呼び出します。")

if __name__ == '__main__':
    main()
