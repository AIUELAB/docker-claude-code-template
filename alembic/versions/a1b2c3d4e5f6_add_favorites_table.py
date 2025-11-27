"""add_favorites_table

Revision ID: a1b2c3d4e5f6
Revises: fe263714694d
Create Date: 2025-11-17 12:00:00.000000

Phase 8.1: お気に入り機能
- favoritesテーブルの作成
- ユーザーがDiscoveries/Tips/Repositories/Extensionsをお気に入り登録可能
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'fe263714694d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    favoritesテーブルを作成

    ユーザーのお気に入り情報を保存
    """
    # favoritesテーブル作成
    op.create_table(
        'favorites',
        sa.Column('id', sa.String(255), nullable=False, comment='お気に入りID（SHA256ハッシュ）'),
        sa.Column('user_id', sa.String(255), nullable=False, comment='ユーザーID（セッションID or IPアドレス）'),
        sa.Column('item_type', sa.String(50), nullable=False, comment='アイテムタイプ（discovery/tip/repository/extension）'),
        sa.Column('item_id', sa.String(255), nullable=False, comment='アイテムID'),
        sa.Column('note', sa.Text, nullable=True, comment='ユーザーメモ'),
        sa.Column('tags', sa.Text, nullable=True, comment='カンマ区切りタグ'),
        sa.Column('created_at', sa.DateTime, nullable=False, comment='作成日時'),
        sa.Column('updated_at', sa.DateTime, nullable=False, comment='更新日時'),
        sa.PrimaryKeyConstraint('id'),
        comment='お気に入りテーブル'
    )

    # インデックス作成
    op.create_index('ix_favorites_id', 'favorites', ['id'])
    op.create_index('ix_favorites_user_id', 'favorites', ['user_id'])
    op.create_index('ix_favorites_item_type', 'favorites', ['item_type'])
    op.create_index('ix_favorites_item_id', 'favorites', ['item_id'])
    op.create_index('ix_favorites_created_at', 'favorites', ['created_at'])

    # 複合ユニークインデックス（同じユーザーが同じアイテムを重複登録できない）
    op.create_index(
        'ix_favorites_user_item',
        'favorites',
        ['user_id', 'item_type', 'item_id'],
        unique=True
    )


def downgrade() -> None:
    """
    favoritesテーブルを削除
    """
    # インデックス削除
    op.drop_index('ix_favorites_user_item', 'favorites')
    op.drop_index('ix_favorites_created_at', 'favorites')
    op.drop_index('ix_favorites_item_id', 'favorites')
    op.drop_index('ix_favorites_item_type', 'favorites')
    op.drop_index('ix_favorites_user_id', 'favorites')
    op.drop_index('ix_favorites_id', 'favorites')

    # テーブル削除
    op.drop_table('favorites')
