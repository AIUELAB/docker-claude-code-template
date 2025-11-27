#!/usr/bin/env python3
"""
Database Utilities Module

統一されたデータベース接続管理
- 30秒タイムアウト
- WALモード有効化
- 自動リトライロジック
"""

import sqlite3
import time
from pathlib import Path

# デフォルト設定
DB_TIMEOUT = 30.0  # 30秒
MAX_RETRIES = 5
RETRY_DELAY = 0.5  # 500ms


def get_connection(
    db_path: str | Path, read_only: bool = False, timeout: float | None = None
) -> sqlite3.Connection:
    """
    統一されたデータベース接続取得

    Args:
        db_path: データベースファイルパス
        read_only: 読み取り専用モード
        timeout: タイムアウト（秒）デフォルトは30秒

    Returns:
        sqlite3.Connection: データベース接続
    """
    if timeout is None:
        timeout = DB_TIMEOUT

    db_path_str = str(db_path)

    # リトライロジック
    for attempt in range(MAX_RETRIES):
        try:
            if read_only:
                conn = sqlite3.connect(f"file:{db_path_str}?mode=ro", uri=True, timeout=timeout)
            else:
                conn = sqlite3.connect(db_path_str, timeout=timeout)

            # WALモード有効化（読み取り専用以外）
            if not read_only:
                cursor = conn.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.close()

            return conn

        except sqlite3.OperationalError as e:
            if "database is locked" in str(e) and attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))
                continue
            else:
                raise

    raise sqlite3.OperationalError(f"データベース接続失敗（最大リトライ到達）: {db_path}")
