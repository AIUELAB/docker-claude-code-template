"""
Adoption Workflow Engine - 自動採用ワークフローエンジン

採用プロセス全体を統合管理します。
"""

import asyncio
import logging
from typing import Optional

from ..models import TechEvaluation
from .adoption_manager import AdoptionCandidateManager, AdoptionStatus
from .documentation_generator import DocumentationGenerator
from .github_integration import GitHubIntegration
from .models import NewsArticle
from .notifier import get_notifier

logger = logging.getLogger(__name__)


class AdoptionWorkflowEngine:
    """採用ワークフローエンジン"""

    def __init__(
        self,
        db_path: str = ".tech_cache/news_articles.db",
        project_root: str = ".",
        enable_github: bool = True,
        enable_notifications: bool = True
    ):
        """
        初期化

        Args:
            db_path: データベースパス
            project_root: プロジェクトルート
            enable_github: GitHub連携を有効化
            enable_notifications: 通知を有効化
        """
        # コンポーネント初期化
        self.candidate_manager = AdoptionCandidateManager(db_path=db_path)
        self.doc_generator = DocumentationGenerator(project_root=project_root)
        self.github = GitHubIntegration() if enable_github else None
        self.notifier = get_notifier() if enable_notifications else None

        # 統計
        self.stats = {
            'processed': 0,
            'succeeded': 0,
            'failed': 0,
            'documents_generated': 0,
            'issues_created': 0,
            'prs_created': 0,
        }

        logger.info("✅ Adoption workflow engine initialized")

    async def process_candidate(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation
    ) -> bool:
        """
        単一の採用候補を処理

        Args:
            article: ニュース記事
            evaluation: 評価結果

        Returns:
            成功した場合True
        """
        # 採用候補に追加
        candidate_id = self.candidate_manager.add_candidate(
            article=article,
            evaluation=evaluation,
            priority=int(evaluation.total_score)  # スコアを優先度に使用
        )

        # 処理開始
        self.candidate_manager.update_status(
            candidate_id=candidate_id,
            status=AdoptionStatus.PROCESSING
        )

        self.stats['processed'] += 1

        try:
            # Step 1: ドキュメント生成
            logger.info(f"📝 Generating documentation for: {article.title[:50]}...")
            document_path = self.doc_generator.generate(article, evaluation)

            self.candidate_manager.update_status(
                candidate_id=candidate_id,
                status=AdoptionStatus.DOCUMENT_GENERATED,
                document_path=document_path
            )
            self.stats['documents_generated'] += 1

            # Step 2: GitHub連携
            if self.github and self.github.is_configured():
                # Issue作成
                if self.github.enable_issue:
                    logger.info(f"📝 Creating GitHub Issue...")
                    issue_url = self.github.create_issue(article, evaluation)

                    if issue_url:
                        self.candidate_manager.update_status(
                            candidate_id=candidate_id,
                            status=AdoptionStatus.ISSUE_CREATED,
                            issue_url=issue_url
                        )
                        self.stats['issues_created'] += 1

                # PR作成
                if self.github.enable_pr:
                    logger.info(f"📝 Creating GitHub PR...")
                    pr_url = self.github.create_pr(
                        article=article,
                        evaluation=evaluation,
                        document_path=document_path
                    )

                    if pr_url:
                        self.candidate_manager.update_status(
                            candidate_id=candidate_id,
                            status=AdoptionStatus.PR_CREATED,
                            pr_url=pr_url
                        )
                        self.stats['prs_created'] += 1
            else:
                logger.info("ℹ️  GitHub integration not configured or disabled")

            # Step 3: 完了
            self.candidate_manager.update_status(
                candidate_id=candidate_id,
                status=AdoptionStatus.COMPLETED
            )

            self.stats['succeeded'] += 1

            # 通知
            if self.notifier:
                self._notify_adoption_success(article, evaluation, document_path)

            logger.info(f"✅ Adoption workflow completed: {article.title[:50]}...")
            return True

        except Exception as e:
            logger.error(f"❌ Adoption workflow failed: {e}", exc_info=True)

            # エラー記録
            self.candidate_manager.record_error(
                candidate_id=candidate_id,
                error_message=str(e)
            )

            self.stats['failed'] += 1

            # エラー通知
            if self.notifier:
                self.notifier.notify_error(
                    component="adoption_workflow",
                    error_message=str(e)
                )

            return False

    async def process_pending_candidates(self, max_candidates: int = 10) -> dict:
        """
        ペンディング中の採用候補を処理

        Args:
            max_candidates: 最大処理数

        Returns:
            処理結果統計
        """
        logger.info(f"🔄 Processing pending adoption candidates (max: {max_candidates})...")

        processed_count = 0

        while processed_count < max_candidates:
            # 次の候補を取得
            candidate = self.candidate_manager.get_next_candidate()

            if not candidate:
                logger.info("ℹ️  No more pending candidates")
                break

            logger.info(f"📋 Processing candidate {processed_count + 1}/{max_candidates}: {candidate['article_title'][:50]}...")

            # TODO: candidateからarticleとevaluationを復元
            # 現在はプレースホルダー（Phase 5完了後に統合）
            # await self.process_candidate(article, evaluation)

            processed_count += 1

        logger.info(f"✅ Processed {processed_count} adoption candidates")

        return {
            'processed': processed_count,
            'succeeded': self.stats['succeeded'],
            'failed': self.stats['failed'],
        }

    def _notify_adoption_success(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation,
        document_path: str
    ):
        """
        採用成功通知を送信

        Args:
            article: ニュース記事
            evaluation: 評価結果
            document_path: ドキュメントパス
        """
        message = f"""
🎉 Tech Article Auto-Adopted!

**Title**: {article.title}
**Source**: {article.site}
**Score**: {evaluation.total_score:.1f}/100
**Document**: {document_path}

The article has been successfully adopted and processed.
        """.strip()

        logger.info(message)

        # Slack通知（実装済みの場合）
        # self.notifier.notify_success(message)

    def get_workflow_stats(self) -> dict:
        """
        ワークフロー統計を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            'candidate_stats': self.candidate_manager.get_stats(),
            'documentation_stats': self.doc_generator.get_stats(),
            'github_stats': self.github.get_stats() if self.github else {},
            'pending_count': self.candidate_manager.get_pending_count(),
        }

    async def run_adoption_cycle(self, max_candidates: int = 10) -> dict:
        """
        採用サイクルを実行（ペンディング候補を処理）

        Args:
            max_candidates: 最大処理数

        Returns:
            処理結果統計
        """
        logger.info("="*60)
        logger.info("🚀 Starting adoption cycle...")
        logger.info("="*60)

        # ペンディング候補を処理
        result = await self.process_pending_candidates(max_candidates=max_candidates)

        # インデックス生成
        if self.stats['documents_generated'] > 0:
            logger.info("📝 Generating documentation index...")
            self.doc_generator.generate_index()

        # 統計表示
        stats = self.get_workflow_stats()

        logger.info("\n" + "="*60)
        logger.info("📊 Adoption Cycle Summary")
        logger.info("="*60)
        logger.info(f"Processed:           {result['processed']}")
        logger.info(f"Succeeded:           {result['succeeded']}")
        logger.info(f"Failed:              {result['failed']}")
        logger.info(f"Documents Generated: {self.stats['documents_generated']}")
        logger.info(f"Issues Created:      {self.stats['issues_created']}")
        logger.info(f"PRs Created:         {self.stats['prs_created']}")
        logger.info(f"Pending Remaining:   {stats['pending_count']}")
        logger.info("="*60)

        return stats
