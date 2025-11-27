#!/usr/bin/env python3
"""
Adoption Workflow テストスクリプト

使用方法:
    python scripts/test-adoption-workflow.py       # 採用ワークフローテスト
"""

import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをPATHに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.news_crawler.adoption_workflow import AdoptionWorkflowEngine
from src.tech_auto_adopter.news_crawler.models import NewsArticle
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_adoption_workflow():
    """採用ワークフローテスト"""
    print("\n" + "="*70)
    print("🧪 Testing Adoption Workflow Engine")
    print("="*70 + "\n")

    # ワークフローエンジン初期化
    workflow = AdoptionWorkflowEngine(
        db_path=".tech_cache/news_articles.db",
        project_root=".",
        enable_github=False,  # テストなのでGitHub連携は無効
        enable_notifications=False  # 通知も無効
    )

    print("✅ Workflow engine initialized\n")

    # テスト用の記事と評価を作成
    print("📝 Creating test article and evaluation...\n")

    test_article = NewsArticle(
        canonical_url="https://test.example.com/article-1",
        url="https://test.example.com/article-1",
        site="test",
        lang="en",
        title="Test Article: Advanced AI Development Techniques",
        summary="This is a test article about advanced AI development techniques and best practices.",
        content_text="Full article content would go here...",
        tags=["ai", "development", "best-practices"],
        published_at=datetime.now(),
        fetched_at=datetime.now(),
    )

    # TechArticle作成（評価用）
    tech_article = TechArticle(
        title=test_article.title,
        url=test_article.canonical_url,
        source=TechSource.GITHUB,
        category=TechCategory.DEV_TOOL,
        description=test_article.summary or "",
        content=test_article.content_text or "",
        tags=test_article.tags or [],
        published_at=test_article.published_at,
        discovered_at=test_article.fetched_at,
    )

    # TechEvaluation作成（高スコア）
    test_evaluation = TechEvaluation(
        article=tech_article,
        popularity_score=85.0,
        quality_score=90.0,
        security_score=80.0,
        compatibility_score=88.0,
        ai_evaluation={
            'summary': 'Excellent article covering advanced AI development techniques.',
            'pros': [
                'Well-structured content',
                'Practical examples',
                'Up-to-date information'
            ],
            'cons': [
                'Could include more code examples'
            ]
        },
        ai_recommendation='Highly recommended for adoption.'
    )

    print(f"Test Article: {test_article.title}")
    print(f"Total Score: {test_evaluation.total_score:.1f}/100")
    print(f"Should Adopt: {test_evaluation.should_adopt}\n")

    # 採用処理実行
    print("="*70)
    print("🚀 Processing adoption candidate...")
    print("="*70 + "\n")

    success = await workflow.process_candidate(
        article=test_article,
        evaluation=test_evaluation
    )

    if success:
        print("\n✅ Adoption workflow succeeded!\n")
    else:
        print("\n❌ Adoption workflow failed!\n")

    # 統計表示
    print("="*70)
    print("📊 Workflow Statistics")
    print("="*70 + "\n")

    stats = workflow.get_workflow_stats()

    print(f"Processed:           {stats['processed']}")
    print(f"Succeeded:           {stats['succeeded']}")
    print(f"Failed:              {stats['failed']}")
    print(f"Documents Generated: {stats['documents_generated']}")
    print(f"Issues Created:      {stats['issues_created']}")
    print(f"PRs Created:         {stats['prs_created']}")

    # 採用候補統計
    print("\n📈 Candidate Stats:")
    candidate_stats = stats['candidate_stats']
    print(f"  Total Candidates: {candidate_stats.get('total', 0)}")
    print(f"  Success Rate:     {candidate_stats.get('success_rate', 0):.1f}%")
    print(f"  Avg Score:        {candidate_stats.get('avg_score_adopted', 0):.1f}")

    print("\n  By Status:")
    for status, count in candidate_stats.get('by_status', {}).items():
        print(f"    - {status}: {count}")

    # ドキュメント統計
    print("\n📝 Documentation Stats:")
    doc_stats = stats['documentation_stats']
    print(f"  Total Documents: {doc_stats.get('total_documents', 0)}")
    print(f"  Output Dir:      {doc_stats.get('output_dir', 'N/A')}")

    if doc_stats.get('by_site'):
        print("\n  By Site:")
        for site, count in doc_stats['by_site'].items():
            print(f"    - {site}: {count}")

    # GitHub統計
    print("\n🔗 GitHub Integration:")
    github_stats = stats.get('github_stats', {})
    print(f"  Configured:  {github_stats.get('configured', False)}")
    print(f"  Repository:  {github_stats.get('repository', 'N/A')}")
    print(f"  PR Enabled:  {github_stats.get('pr_enabled', False)}")
    print(f"  Issue Enabled: {github_stats.get('issue_enabled', False)}")

    # 生成されたファイルを確認
    print("\n" + "="*70)
    print("📁 Generated Files")
    print("="*70 + "\n")

    doc_dir = Path(".claude/resources/tech_articles")
    if doc_dir.exists():
        md_files = list(doc_dir.glob("*.md"))
        print(f"Found {len(md_files)} Markdown files:")
        for md_file in sorted(md_files)[-5:]:  # 最新5件
            print(f"  - {md_file.name}")
    else:
        print("No documentation directory found")

    print("\n✅ Test completed!")


async def main():
    """メイン関数"""
    await test_adoption_workflow()


if __name__ == '__main__':
    asyncio.run(main())
