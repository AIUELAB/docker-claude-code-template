#!/usr/bin/env python3
"""
記事自動採用スクリプト

定期実行用のメインスクリプト。
新しい記事をクロール→評価→GitHub Issue/PR作成を自動化します。

スケジューラー（cron/systemd timer）から実行されることを想定。
"""

import os
import sys
import json
import logging
import asyncio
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

# ログ設定
log_dir = project_root / 'logs'
log_dir.mkdir(exist_ok=True)
log_file = log_dir / f'auto_adopt_{datetime.now().strftime("%Y%m%d")}.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from src.tech_auto_adopter.news_crawler.news_crawler import NewsCrawler
from src.tech_auto_adopter.news_crawler.document_generator import DocumentGenerator
from src.tech_auto_adopter.news_crawler.github_integration import GitHubIntegration
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory


class AutoAdoptionSystem:
    """記事自動採用システム"""

    def __init__(
        self,
        score_threshold: float = 70.0,
        create_issues: bool = True,
        create_prs: bool = False,  # デフォルトはIssueのみ
    ):
        """
        初期化

        Args:
            score_threshold: 採用スコア閾値
            create_issues: GitHub Issue作成を有効化
            create_prs: GitHub PR作成を有効化
        """
        self.score_threshold = score_threshold
        self.create_issues = create_issues
        self.create_prs = create_prs

        # コンポーネント初期化
        self.crawler = NewsCrawler()
        self.doc_generator = DocumentGenerator()
        self.github = GitHubIntegration(
            enable_issue=create_issues,
            enable_pr=create_prs
        )

        # 採用履歴ファイル
        self.adoption_history_file = project_root / '.tech_cache' / 'adoption_history.jsonl'
        self.adoption_history_file.parent.mkdir(exist_ok=True, parents=True)

        logger.info("✅ Auto-Adoption System initialized")
        logger.info(f"   Score threshold: {score_threshold}")
        logger.info(f"   Create issues: {create_issues}")
        logger.info(f"   Create PRs: {create_prs}")

    async def run(self, sites: list[str] = None):
        """
        自動採用を実行

        Args:
            sites: クロール対象サイト（未指定時はすべて）
        """
        logger.info("="*70)
        logger.info("🚀 Auto-Adoption System - Starting")
        logger.info("="*70)

        if sites is None:
            sites = ['openai', 'anthropic']

        # Step 1: クロール
        logger.info("\n📰 Step 1: Crawling articles...")
        all_articles = []
        for site in sites:
            logger.info(f"   Crawling: {site}")
            try:
                articles = await self.crawler.crawl_site(site)
                logger.info(f"   Found: {len(articles)} articles from {site}")
                all_articles.extend(articles)
            except Exception as e:
                logger.error(f"   ❌ Error crawling {site}: {e}")
                continue

        logger.info(f"\n✅ Total articles found: {len(all_articles)}")

        if not all_articles:
            logger.info("ℹ️  No new articles to process")
            return

        # Step 2: 評価
        logger.info("\n📊 Step 2: Evaluating articles...")
        candidates = []

        for article in all_articles:
            try:
                evaluation = self._evaluate_article(article)

                if evaluation.should_adopt:
                    logger.info(f"   ✅ Adopted: {article.title[:50]}... (Score: {evaluation.total_score:.1f})")
                    candidates.append((article, evaluation))
                else:
                    logger.info(f"   ⏭️  Skipped: {article.title[:50]}... (Score: {evaluation.total_score:.1f})")

            except Exception as e:
                logger.error(f"   ❌ Error evaluating {article.title[:50]}: {e}")
                continue

        logger.info(f"\n✅ Adoption candidates: {len(candidates)}")

        if not candidates:
            logger.info("ℹ️  No articles meet adoption criteria")
            return

        # Step 3: GitHub統合
        if self.create_issues:
            logger.info("\n📋 Step 3a: Creating GitHub Issues...")
            self._create_issues(candidates)

        if self.create_prs:
            logger.info("\n🔀 Step 3b: Creating GitHub PRs...")
            self._create_prs(candidates)

        # Step 4: 履歴記録
        logger.info("\n💾 Step 4: Saving adoption history...")
        self._save_adoption_history(candidates)

        logger.info("\n" + "="*70)
        logger.info("✅ Auto-Adoption System - Completed")
        logger.info("="*70)

    def _evaluate_article(self, article) -> TechEvaluation:
        """記事を評価"""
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

        # 簡易スコアリング
        popularity = 75.0
        quality = 80.0

        # キーワードボーナス
        keywords = ['claude', 'mcp', 'ai', 'gpt', 'openai', 'anthropic']
        if any(kw in article.title.lower() for kw in keywords):
            popularity += 10
            quality += 5

        # コンテンツ品質
        if article.summary and len(article.summary) > 100:
            quality += 5
        if article.content_text and len(article.content_text) > 500:
            quality += 5

        return TechEvaluation(
            article=tech_article,
            popularity_score=min(popularity, 100.0),
            quality_score=min(quality, 100.0),
            security_score=85.0,
            compatibility_score=78.0,
            ai_evaluation={'summary': f'Article: {article.title[:50]}...'},
            ai_recommendation='Recommended'
        )

    def _create_issues(self, candidates: list):
        """GitHub Issues作成"""
        for article, evaluation in candidates:
            try:
                logger.info(f"   Creating issue for: {article.title[:50]}...")
                # Issue情報をログ出力（Claude Codeが実際に作成）
                title = f"[Tech Article] {article.title}"
                body = self.github._generate_issue_body(article, evaluation)
                labels = self.github._determine_labels(article, evaluation)

                logger.info(f"      Title: {title[:60]}...")
                logger.info(f"      Labels: {', '.join(labels)}")
                logger.info("      ℹ️  Issue creation requires Claude Code MCP tool execution")

            except Exception as e:
                logger.error(f"   ❌ Error creating issue: {e}")

    def _create_prs(self, candidates: list):
        """GitHub PRs作成"""
        for article, evaluation in candidates:
            try:
                logger.info(f"   Creating PR for: {article.title[:50]}...")

                # ドキュメント生成
                doc_path = self.doc_generator.generate_document(article, evaluation)
                logger.info(f"      Document: {doc_path}")

                # PR情報をログ出力（Claude Codeが実際に作成）
                self.github.create_pr(article, evaluation, str(doc_path))
                logger.info("      ℹ️  PR creation requires Claude Code MCP tool execution")

            except Exception as e:
                logger.error(f"   ❌ Error creating PR: {e}")

    def _save_adoption_history(self, candidates: list):
        """採用履歴を保存"""
        with open(self.adoption_history_file, 'a', encoding='utf-8') as f:
            for article, evaluation in candidates:
                record = {
                    'timestamp': datetime.now().isoformat(),
                    'url': article.canonical_url,
                    'title': article.title,
                    'site': article.site,
                    'score': round(evaluation.total_score, 1),
                    'status': 'adopted'
                }
                f.write(json.dumps(record, ensure_ascii=False) + '\n')

        logger.info(f"   Saved {len(candidates)} records to {self.adoption_history_file}")


def main():
    """メイン処理"""
    import argparse

    parser = argparse.ArgumentParser(description='Tech Auto-Adopter - Automatic Article Adoption System')
    parser.add_argument('--sites', nargs='+', default=['openai', 'anthropic'],
                        help='Sites to crawl (default: openai anthropic)')
    parser.add_argument('--threshold', type=float, default=70.0,
                        help='Adoption score threshold (default: 70.0)')
    parser.add_argument('--create-issues', action='store_true', default=True,
                        help='Create GitHub Issues (default: True)')
    parser.add_argument('--create-prs', action='store_true', default=False,
                        help='Create GitHub PRs (default: False)')
    parser.add_argument('--dry-run', action='store_true',
                        help='Dry run mode (no GitHub operations)')

    args = parser.parse_args()

    # Dry runモード
    if args.dry_run:
        logger.info("🧪 DRY RUN MODE - No GitHub operations will be performed")
        args.create_issues = False
        args.create_prs = False

    # システム実行
    system = AutoAdoptionSystem(
        score_threshold=args.threshold,
        create_issues=args.create_issues,
        create_prs=args.create_prs
    )

    asyncio.run(system.run(sites=args.sites))


if __name__ == '__main__':
    main()
