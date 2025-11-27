"""
Crawl History - クロール履歴管理
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, asdict


@dataclass
class CrawlHistoryEntry:
    """クロール履歴エントリ"""

    id: Optional[int] = None
    site: str = ""
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0

    # 結果統計
    articles_found: int = 0
    articles_new: int = 0
    articles_updated: int = 0
    articles_skipped: int = 0

    # ステータス
    success: bool = True
    error_count: int = 0
    errors: str = ""  # JSON array of error messages

    # メタデータ
    crawler_version: str = "2.0"
    discovery_method: str = "rss"  # rss, atom, sitemap, html

    def to_dict(self) -> dict:
        """辞書に変換"""
        d = asdict(self)
        # datetime を文字列に変換
        if self.started_at:
            d['started_at'] = self.started_at.isoformat()
        if self.completed_at:
            d['completed_at'] = self.completed_at.isoformat()
        return d


class CrawlHistory:
    """クロール履歴管理"""

    def __init__(self, db_path: str = ".tech_cache/news_articles.db"):
        """
        初期化

        Args:
            db_path: SQLiteデータベースパス
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True, parents=True)
        self._init_db()

    def _init_db(self):
        """データベース初期化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crawl_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site TEXT NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                duration_seconds REAL,

                articles_found INTEGER DEFAULT 0,
                articles_new INTEGER DEFAULT 0,
                articles_updated INTEGER DEFAULT 0,
                articles_skipped INTEGER DEFAULT 0,

                success BOOLEAN DEFAULT 1,
                error_count INTEGER DEFAULT 0,
                errors TEXT,

                crawler_version TEXT DEFAULT '2.0',
                discovery_method TEXT DEFAULT 'rss'
            )
        """)

        # インデックス作成
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_crawl_history_site
            ON crawl_history(site, started_at DESC)
        """)

        conn.commit()
        conn.close()

    def start_crawl(self, site: str, discovery_method: str = "rss") -> int:
        """
        クロール開始を記録

        Args:
            site: サイトID
            discovery_method: 発見方法（rss/atom/sitemap/html）

        Returns:
            履歴エントリID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO crawl_history (site, started_at, discovery_method)
            VALUES (?, ?, ?)
        """, (site, datetime.now().isoformat(), discovery_method))

        entry_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return entry_id

    def complete_crawl(
        self,
        entry_id: int,
        success: bool,
        articles_found: int,
        articles_new: int,
        articles_updated: int,
        articles_skipped: int,
        duration_seconds: float,
        errors: List[str] = None
    ):
        """
        クロール完了を記録

        Args:
            entry_id: 履歴エントリID
            success: 成功フラグ
            articles_found: 発見記事数
            articles_new: 新規記事数
            articles_updated: 更新記事数
            articles_skipped: スキップ記事数
            duration_seconds: 所要時間（秒）
            errors: エラーリスト
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        errors_json = json.dumps(errors or [])
        error_count = len(errors or [])

        cursor.execute("""
            UPDATE crawl_history SET
                completed_at = ?,
                duration_seconds = ?,
                articles_found = ?,
                articles_new = ?,
                articles_updated = ?,
                articles_skipped = ?,
                success = ?,
                error_count = ?,
                errors = ?
            WHERE id = ?
        """, (
            datetime.now().isoformat(),
            duration_seconds,
            articles_found,
            articles_new,
            articles_updated,
            articles_skipped,
            success,
            error_count,
            errors_json,
            entry_id
        ))

        conn.commit()
        conn.close()

    def get_recent_crawls(self, site: Optional[str] = None, limit: int = 10) -> List[dict]:
        """
        最近のクロール履歴を取得

        Args:
            site: サイトID（Noneなら全サイト）
            limit: 取得件数

        Returns:
            クロール履歴リスト
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        if site:
            cursor = conn.execute("""
                SELECT * FROM crawl_history
                WHERE site = ?
                ORDER BY started_at DESC
                LIMIT ?
            """, (site, limit))
        else:
            cursor = conn.execute("""
                SELECT * FROM crawl_history
                ORDER BY started_at DESC
                LIMIT ?
            """, (limit,))

        crawls = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return crawls

    def get_stats(self, site: Optional[str] = None, days: int = 7) -> dict:
        """
        クロール統計を取得

        Args:
            site: サイトID（Noneなら全サイト）
            days: 過去N日間

        Returns:
            統計情報
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        # 基本統計
        if site:
            cursor = conn.execute("""
                SELECT
                    COUNT(*) as total_crawls,
                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_crawls,
                    SUM(articles_new) as total_new_articles,
                    SUM(articles_updated) as total_updated_articles,
                    AVG(duration_seconds) as avg_duration,
                    SUM(error_count) as total_errors
                FROM crawl_history
                WHERE site = ?
                AND datetime(started_at) >= datetime('now', '-' || ? || ' days')
            """, (site, days))
        else:
            cursor = conn.execute("""
                SELECT
                    COUNT(*) as total_crawls,
                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_crawls,
                    SUM(articles_new) as total_new_articles,
                    SUM(articles_updated) as total_updated_articles,
                    AVG(duration_seconds) as avg_duration,
                    SUM(error_count) as total_errors
                FROM crawl_history
                WHERE datetime(started_at) >= datetime('now', '-' || ? || ' days')
            """, (days,))

        stats = dict(cursor.fetchone())

        # 成功率計算
        if stats['total_crawls'] > 0:
            stats['success_rate'] = (stats['successful_crawls'] / stats['total_crawls']) * 100
        else:
            stats['success_rate'] = 0.0

        conn.close()

        return stats

    def get_latest_crawl(self, site: str) -> Optional[dict]:
        """
        最新のクロール履歴を取得

        Args:
            site: サイトID

        Returns:
            クロール履歴（なければNone）
        """
        crawls = self.get_recent_crawls(site=site, limit=1)
        return crawls[0] if crawls else None
