"""
Evaluator Integration - ニュースクローラーと評価システムの統合

クロールした記事を自動的に評価し、高スコア記事を
自動採用フローに送ります。
"""

import asyncio
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from ..evaluator import TechEvaluator
from ..models import TechEvaluation
from .article_converter import ArticleConverter
from .adoption_workflow import AdoptionWorkflowEngine
from .models import NewsArticle

logger = logging.getLogger(__name__)


class NewsEvaluatorIntegration:
    """ニュースクローラー評価統合システム"""

    def __init__(
        self,
        db_path: str = ".tech_cache/news_articles.db",
        project_root: str = ".",
        evaluation_threshold: float = 70.0,
        enable_auto_adoption: bool = True
    ):
        """
        初期化

        Args:
            db_path: ニュース記事データベースパス
            project_root: プロジェクトルート
            evaluation_threshold: 評価閾値（この値以上で高スコア扱い）
            enable_auto_adoption: 自動採用を有効化
        """
        self.db_path = db_path
        self.project_root = Path(project_root)
        self.evaluation_threshold = evaluation_threshold
        self.enable_auto_adoption = enable_auto_adoption

        # コンポーネント初期化
        self.converter = ArticleConverter()
        self.evaluator = TechEvaluator(
            project_root=str(project_root),
            enable_notifications=True
        )
        self.adoption_workflow = AdoptionWorkflowEngine(
            db_path=db_path,
            project_root=str(project_root),
            enable_github=True,
            enable_notifications=True
        )

        # 評価履歴DB初期化
        self._init_evaluation_db()

        # 統計
        self.stats = {
            'articles_evaluated': 0,
            'high_score_count': 0,
            'adopted_count': 0,
            'evaluation_errors': 0,
        }

    def _init_evaluation_db(self):
        """評価履歴データベースを初期化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS article_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id TEXT NOT NULL,
                article_url TEXT NOT NULL,
                article_title TEXT NOT NULL,
                site TEXT NOT NULL,

                -- スコア
                popularity_score REAL DEFAULT 0.0,
                quality_score REAL DEFAULT 0.0,
                security_score REAL DEFAULT 0.0,
                compatibility_score REAL DEFAULT 0.0,
                total_score REAL DEFAULT 0.0,

                -- AI評価
                ai_evaluation TEXT,
                ai_recommendation TEXT,

                -- 判定結果
                should_adopt BOOLEAN DEFAULT 0,
                is_adopted BOOLEAN DEFAULT 0,

                -- タイムスタンプ
                evaluated_at TEXT NOT NULL,
                adopted_at TEXT,

                -- 外部キー
                FOREIGN KEY (article_id) REFERENCES articles(id)
            )
        """)

        # インデックス
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_evaluations_article_id
            ON article_evaluations(article_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_evaluations_total_score
            ON article_evaluations(total_score DESC)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_evaluations_should_adopt
            ON article_evaluations(should_adopt)
        """)

        conn.commit()
        conn.close()

        logger.info("✅ Evaluation database initialized")

    async def evaluate_new_articles(self, site: Optional[str] = None) -> List[TechEvaluation]:
        """
        未評価の新規記事を評価

        Args:
            site: 特定サイトのみ評価（Noneの場合は全サイト）

        Returns:
            評価結果リスト
        """
        # 未評価記事を取得
        unevaluated_articles = self._get_unevaluated_articles(site)

        if not unevaluated_articles:
            logger.info("ℹ️  No unevaluated articles found")
            return []

        logger.info(f"📊 Evaluating {len(unevaluated_articles)} articles...")

        evaluations = []

        for article in unevaluated_articles:
            try:
                # NewsArticle → TechArticle 変換
                tech_article = self.converter.convert(article)

                # 評価実行
                evaluation = await self.evaluator.evaluate(tech_article)

                # 評価結果を保存
                self._save_evaluation(article, evaluation)

                evaluations.append(evaluation)
                self.stats['articles_evaluated'] += 1

                # 高スコア記事カウント
                if evaluation.total_score >= self.evaluation_threshold:
                    self.stats['high_score_count'] += 1
                    logger.info(
                        f"🌟 High score article: {article.title[:50]}... "
                        f"(score: {evaluation.total_score:.1f})"
                    )

                    # 自動採用フロー
                    if self.enable_auto_adoption and evaluation.should_adopt:
                        await self._auto_adopt(article, evaluation)

            except Exception as e:
                logger.error(f"❌ Evaluation failed for {article.url}: {e}")
                self.stats['evaluation_errors'] += 1

        logger.info(
            f"✅ Evaluation completed: {len(evaluations)} articles processed, "
            f"{self.stats['high_score_count']} high-score candidates"
        )

        return evaluations

    def _get_unevaluated_articles(self, site: Optional[str] = None) -> List[NewsArticle]:
        """
        未評価の記事を取得

        Args:
            site: サイトフィルター

        Returns:
            NewsArticleリスト
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 未評価記事を抽出（evaluation履歴が無い記事）
        query = """
            SELECT a.* FROM articles a
            LEFT JOIN article_evaluations e ON a.id = e.article_id
            WHERE e.id IS NULL
        """

        params = []
        if site:
            query += " AND a.site = ?"
            params.append(site)

        query += " ORDER BY a.published_at DESC LIMIT 100"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        # カラム名取得
        columns = [desc[0] for desc in cursor.description]

        conn.close()

        # NewsArticleオブジェクトに変換
        articles = []
        for row in rows:
            data = dict(zip(columns, row))
            article_id, article = self._row_to_news_article(data)
            # article_idも一緒に保持（評価保存時に使用）
            article._db_id = article_id  # 一時的に保存
            articles.append(article)

        return articles

    def _row_to_news_article(self, data: dict) -> tuple[str, NewsArticle]:
        """
        DBレコードからNewsArticleオブジェクトを作成

        Args:
            data: DBレコード

        Returns:
            (article_id, NewsArticle)のタプル
        """
        import json

        article = NewsArticle(
            canonical_url=data['canonical_url'],
            url=data['url'],
            site=data['site'],
            lang=data['lang'],
            title=data['title'],
            author=data.get('author'),
            tags=json.loads(data.get('tags', '[]')),
            published_at=datetime.fromisoformat(data['published_at']) if data.get('published_at') else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None,
            fetched_at=datetime.fromisoformat(data['fetched_at']),
            summary=data.get('summary'),
            content_text=data.get('content_text'),
            content_html=data.get('content_html'),
            hero_image_url=data.get('hero_image_url'),
            og_meta=json.loads(data.get('og_meta', '{}')),
            twitter_meta=json.loads(data.get('twitter_meta', '{}')),
            reading_time=data.get('reading_time', 0),
            hash_content=data.get('hash_content'),
            hash_main=data.get('hash_main'),
            etag=data.get('etag'),
            last_modified=data.get('last_modified'),
            source_type=data.get('source_type', 'rss'),
            extraction_confidence=data.get('extraction_confidence', 0.0),
        )

        # DBのIDを返す（NewsArticleはIDフィールドを持たないため）
        return (data['id'], article)

    def _save_evaluation(self, article: NewsArticle, evaluation: TechEvaluation):
        """
        評価結果をDBに保存

        Args:
            article: ニュース記事
            evaluation: 評価結果
        """
        import json

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # article._db_idを使用（_get_unevaluated_articlesで設定）
        article_id = getattr(article, '_db_id', article.generate_id())

        cursor.execute("""
            INSERT INTO article_evaluations (
                article_id, article_url, article_title, site,
                popularity_score, quality_score, security_score, compatibility_score,
                total_score, ai_evaluation, ai_recommendation,
                should_adopt, is_adopted, evaluated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            article_id,
            article.canonical_url,
            article.title,
            article.site,
            evaluation.popularity_score,
            evaluation.quality_score,
            evaluation.security_score,
            evaluation.compatibility_score,
            evaluation.total_score,
            json.dumps(evaluation.ai_evaluation),
            evaluation.ai_recommendation,
            evaluation.should_adopt,
            False,  # is_adopted (自動採用が実行されたらTrue)
            evaluation.evaluated_at.isoformat()
        ))

        conn.commit()
        conn.close()

        logger.debug(f"💾 Evaluation saved for: {article.title[:50]}...")

    async def _auto_adopt(self, article: NewsArticle, evaluation: TechEvaluation):
        """
        自動採用フロー（高スコア記事を自動的に採用）

        Args:
            article: ニュース記事
            evaluation: 評価結果
        """
        logger.info(f"🚀 Auto-adoption triggered for: {article.title[:50]}...")

        # 採用ワークフローエンジンで処理
        success = await self.adoption_workflow.process_candidate(
            article=article,
            evaluation=evaluation
        )

        if success:
            # 採用済みフラグを更新
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # article._db_idを使用
            article_id = getattr(article, '_db_id', article.generate_id())

            cursor.execute("""
                UPDATE article_evaluations
                SET is_adopted = 1, adopted_at = ?
                WHERE article_id = ?
            """, (datetime.now().isoformat(), article_id))

            conn.commit()
            conn.close()

            self.stats['adopted_count'] += 1
            logger.info(f"✅ Article adopted: {article.title[:50]}...")
        else:
            logger.error(f"❌ Adoption workflow failed for: {article.title[:50]}...")

    def get_stats(self) -> dict:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            'converter_stats': self.converter.get_stats(),
            'evaluator_stats': self.evaluator.stats,
        }

    def get_high_score_articles(self, limit: int = 10) -> List[dict]:
        """
        高スコア記事を取得

        Args:
            limit: 取得件数

        Returns:
            高スコア記事リスト
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                article_title,
                article_url,
                site,
                total_score,
                should_adopt,
                is_adopted,
                evaluated_at
            FROM article_evaluations
            WHERE total_score >= ?
            ORDER BY total_score DESC
            LIMIT ?
        """, (self.evaluation_threshold, limit))

        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

        conn.close()

        return [dict(zip(columns, row)) for row in rows]
