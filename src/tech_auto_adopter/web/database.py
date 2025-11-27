#!/usr/bin/env python3
"""
データベース接続とセッション管理

SQLAlchemy 2.0 の非同期エンジンを使用
"""

import importlib.util
import logging
import os
from collections.abc import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

logger = logging.getLogger(__name__)

DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///./tech_auto_adopter.db"


def _resolve_database_url() -> str:
    """
    Resolve the database URL, falling back to SQLite when optional drivers are missing.
    """
    env_url = os.getenv("DATABASE_URL")
    if not env_url:
        return DEFAULT_DATABASE_URL

    if env_url.startswith("mysql+aiomysql"):
        missing_mysql_drivers = any(
            importlib.util.find_spec(driver) is None for driver in ("aiomysql", "pymysql")
        )
        if missing_mysql_drivers:
            logger.warning(
                "aiomysql/pymysql not installed; falling back to SQLite database for tests."
            )
            return DEFAULT_DATABASE_URL

    return env_url


# 環境変数からデータベースURLを取得（必要に応じてSQLiteへフォールバック）
DATABASE_URL = _resolve_database_url()

# 同期エンジン（Alembicマイグレーション用）
SYNC_DATABASE_URL = (
    DATABASE_URL.replace("sqlite+aiosqlite", "sqlite")
    .replace("postgresql+asyncpg", "postgresql")
    .replace("mysql+aiomysql", "mysql+pymysql")
)


class Base(DeclarativeBase):
    """SQLAlchemy Base モデル"""

    pass


# 非同期エンジン作成
async_engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # SQL ログを表示しない（開発時は True に変更可）
    future=True,
)

# 非同期セッションファクトリ
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# 同期エンジン（Alembicマイグレーション用）
sync_engine = create_engine(
    SYNC_DATABASE_URL,
    echo=False,
    future=True,
)

# 同期セッションファクトリ（Alembic用）
SessionLocal = sessionmaker(
    sync_engine,
    class_=Session,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    非同期データベースセッションを取得

    FastAPI の Depends で使用するジェネレータ

    Yields:
        AsyncSession: データベースセッション
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_sync_db() -> Session:
    """
    同期データベースセッションを取得（Alembic用）

    Returns:
        Session: 同期データベースセッション
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def init_db() -> None:
    """
    データベースを初期化

    すべてのテーブルを作成
    """
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """
    データベースを削除

    すべてのテーブルを削除（開発・テスト用）
    """
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def get_database_url() -> str:
    """
    データベースURLを取得

    Returns:
        str: データベースURL
    """
    return DATABASE_URL


def get_sync_database_url() -> str:
    """
    同期データベースURLを取得（Alembic用）

    Returns:
        str: 同期データベースURL
    """
    return SYNC_DATABASE_URL
