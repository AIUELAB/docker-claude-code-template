"""add_persistent_cache_tables

Revision ID: 73aa72bcc362
Revises: 8f3c9ea1d2b5
Create Date: 2025-11-09 21:29:54.866774

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '73aa72bcc362'
down_revision: Union[str, None] = '8f3c9ea1d2b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 永続キャッシュテーブルを作成
    op.create_table(
        'persistent_cache',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('cache_key', sa.String(length=255), nullable=False),
        sa.Column('cache_type', sa.String(length=50), nullable=False),
        sa.Column('cache_value', sa.JSON(), nullable=False),
        sa.Column('extra_metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('hit_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_accessed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('cache_key', 'persistent_cache', ['cache_key'], unique=True)
    op.create_index('cache_type', 'persistent_cache', ['cache_type'], unique=False)
    op.create_index('idx_cache_type_expires', 'persistent_cache', ['cache_type', 'expires_at'], unique=False)
    op.create_index('idx_expires_at', 'persistent_cache', ['expires_at'], unique=False)
    op.create_index('created_at', 'persistent_cache', ['created_at'], unique=False)

    # 翻訳キャッシュテーブルを作成
    op.create_table(
        'translation_cache',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('source_text_hash', sa.String(length=64), nullable=False),
        sa.Column('source_text', sa.Text(), nullable=False),
        sa.Column('target_lang', sa.String(length=10), nullable=False),
        sa.Column('translated_text', sa.Text(), nullable=False),
        sa.Column('translation_engine', sa.String(length=50), nullable=True),
        sa.Column('extra_metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('hit_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_accessed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('source_text_hash', 'translation_cache', ['source_text_hash'], unique=False)
    op.create_index('target_lang', 'translation_cache', ['target_lang'], unique=False)
    op.create_index('idx_translation_lookup', 'translation_cache', ['source_text_hash', 'target_lang'], unique=False)
    op.create_index('idx_translation_expires', 'translation_cache', ['expires_at'], unique=False)
    op.create_index('created_at', 'translation_cache', ['created_at'], unique=False)


def downgrade() -> None:
    # テーブルを削除（ロールバック用）
    op.drop_table('translation_cache')
    op.drop_table('persistent_cache')
