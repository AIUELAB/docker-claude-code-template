"""
Adoption Manager - 自動採用フロー管理システム

高スコア記事の採用プロセスを完全自動化します。
"""

import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..models import TechEvaluation
from .models import NewsArticle

logger = logging.getLogger(__name__)


class AdoptionStatus:
    """採用ステータス"""
    PENDING = "pending"  # 採用待ち
    PROCESSING = "processing"  # 処理中
    DOCUMENT_GENERATED = "document_generated"  # ドキュメント生成完了
    ISSUE_CREATED = "issue_created"  # Issue作成完了
    PR_CREATED = "pr_created"  # PR作成完了
    COMPLETED = "completed"  # 採用完了
    FAILED = "failed"  # 失敗


class AdoptionCandidateManager:
    """採用候補管理システム"""

    def __init__(self, db_path: str = ".tech_cache/news_articles.db"):
        """
        初期化

        Args:
            db_path: データベースパス
        """
        self.db_path = db_path
        self._init_adoption_db()

    def _init_adoption_db(self):
        """採用履歴データベースを初期化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS adoption_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id TEXT NOT NULL,
                article_url TEXT NOT NULL,
                article_title TEXT NOT NULL,
                site TEXT NOT NULL,

                -- 評価スコア
                total_score REAL NOT NULL,

                -- 採用ステータス
                status TEXT NOT NULL DEFAULT 'pending',
                priority INTEGER DEFAULT 0,

                -- 生成物
                document_path TEXT,
                issue_url TEXT,
                pr_url TEXT,

                -- エラー情報
                error_message TEXT,
                retry_count INTEGER DEFAULT 0,

                -- タイムスタンプ
                queued_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT,

                -- 外部キー
                FOREIGN KEY (article_id) REFERENCES articles(id)
            )
        """)

        # インデックス
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_adoption_status
            ON adoption_history(status)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_adoption_priority
            ON adoption_history(priority DESC, queued_at ASC)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_adoption_article_id
            ON adoption_history(article_id)
        """)

        conn.commit()
        conn.close()

        logger.info("✅ Adoption history database initialized")

    def add_candidate(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation,
        priority: int = 0
    ) -> int:
        """
        採用候補を追加

        Args:
            article: ニュース記事
            evaluation: 評価結果
            priority: 優先度（高いほど優先）

        Returns:
            採用候補ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # article._db_idを使用
        article_id = getattr(article, '_db_id', article.generate_id())

        # 重複チェック
        cursor.execute("""
            SELECT id FROM adoption_history
            WHERE article_id = ?
        """, (article_id,))

        existing = cursor.fetchone()
        if existing:
            logger.info(f"ℹ️  Article already in adoption queue: {article.title[:50]}...")
            conn.close()
            return existing[0]

        # 新規追加
        cursor.execute("""
            INSERT INTO adoption_history (
                article_id, article_url, article_title, site,
                total_score, status, priority, queued_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            article_id,
            article.canonical_url,
            article.title,
            article.site,
            evaluation.total_score,
            AdoptionStatus.PENDING,
            priority,
            datetime.now().isoformat()
        ))

        candidate_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.info(f"✅ Adoption candidate added: {article.title[:50]}... (ID: {candidate_id})")
        return candidate_id

    def get_next_candidate(self) -> Optional[dict]:
        """
        次の採用候補を取得（優先度順）

        Returns:
            採用候補情報 or None
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM adoption_history
            WHERE status = ?
            ORDER BY priority DESC, queued_at ASC
            LIMIT 1
        """, (AdoptionStatus.PENDING,))

        row = cursor.fetchone()
        if not row:
            conn.close()
            return None

        columns = [desc[0] for desc in cursor.description]
        candidate = dict(zip(columns, row))

        conn.close()
        return candidate

    def update_status(
        self,
        candidate_id: int,
        status: str,
        **kwargs
    ):
        """
        採用候補のステータスを更新

        Args:
            candidate_id: 採用候補ID
            status: 新しいステータス
            **kwargs: 追加フィールド（document_path, issue_url, pr_url等）
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 基本更新
        update_fields = ["status = ?"]
        params = [status]

        # started_at更新（processing状態になった時）
        if status == AdoptionStatus.PROCESSING:
            update_fields.append("started_at = ?")
            params.append(datetime.now().isoformat())

        # completed_at更新（完了/失敗時）
        if status in [AdoptionStatus.COMPLETED, AdoptionStatus.FAILED]:
            update_fields.append("completed_at = ?")
            params.append(datetime.now().isoformat())

        # 追加フィールド
        for key, value in kwargs.items():
            update_fields.append(f"{key} = ?")
            params.append(value)

        params.append(candidate_id)

        cursor.execute(f"""
            UPDATE adoption_history
            SET {', '.join(update_fields)}
            WHERE id = ?
        """, params)

        conn.commit()
        conn.close()

        logger.debug(f"📝 Adoption candidate {candidate_id} status updated: {status}")

    def record_error(
        self,
        candidate_id: int,
        error_message: str,
        max_retries: int = 3
    ):
        """
        エラーを記録し、リトライカウントを増やす

        Args:
            candidate_id: 採用候補ID
            error_message: エラーメッセージ
            max_retries: 最大リトライ回数
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 現在のリトライカウントを取得
        cursor.execute("""
            SELECT retry_count FROM adoption_history
            WHERE id = ?
        """, (candidate_id,))

        row = cursor.fetchone()
        if not row:
            conn.close()
            return

        retry_count = row[0] + 1

        # リトライ上限チェック
        if retry_count >= max_retries:
            # 失敗として記録
            cursor.execute("""
                UPDATE adoption_history
                SET status = ?, error_message = ?, retry_count = ?, completed_at = ?
                WHERE id = ?
            """, (
                AdoptionStatus.FAILED,
                error_message,
                retry_count,
                datetime.now().isoformat(),
                candidate_id
            ))
            logger.error(f"❌ Adoption candidate {candidate_id} failed after {retry_count} retries")
        else:
            # ペンディングに戻してリトライ
            cursor.execute("""
                UPDATE adoption_history
                SET status = ?, error_message = ?, retry_count = ?
                WHERE id = ?
            """, (
                AdoptionStatus.PENDING,
                error_message,
                retry_count,
                candidate_id
            ))
            logger.warning(f"⚠️  Adoption candidate {candidate_id} retry {retry_count}/{max_retries}")

        conn.commit()
        conn.close()

    def get_stats(self) -> dict:
        """
        採用統計を取得

        Returns:
            統計情報
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {}

        # ステータス別カウント
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM adoption_history
            GROUP BY status
        """)

        stats['by_status'] = {row[0]: row[1] for row in cursor.fetchall()}

        # 総数
        cursor.execute("SELECT COUNT(*) FROM adoption_history")
        stats['total'] = cursor.fetchone()[0]

        # 成功率
        completed = stats['by_status'].get(AdoptionStatus.COMPLETED, 0)
        failed = stats['by_status'].get(AdoptionStatus.FAILED, 0)
        total_processed = completed + failed

        if total_processed > 0:
            stats['success_rate'] = (completed / total_processed) * 100
        else:
            stats['success_rate'] = 0.0

        # 平均スコア
        cursor.execute("""
            SELECT AVG(total_score) FROM adoption_history
            WHERE status = ?
        """, (AdoptionStatus.COMPLETED,))

        avg_score = cursor.fetchone()[0]
        stats['avg_score_adopted'] = round(avg_score, 1) if avg_score else 0.0

        conn.close()
        return stats

    def get_pending_count(self) -> int:
        """
        ペンディング中の候補数を取得

        Returns:
            ペンディング数
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM adoption_history
            WHERE status = ?
        """, (AdoptionStatus.PENDING,))

        count = cursor.fetchone()[0]
        conn.close()

        return count
