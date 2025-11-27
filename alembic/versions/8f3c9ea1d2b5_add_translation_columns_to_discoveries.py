"""Add translation columns to discoveries

Revision ID: 8f3c9ea1d2b5
Revises: 5a89dabb37d7
Create Date: 2025-11-09 01:35:00.000000

Phase 1: 翻訳DB永続化によるMCPコスト削減
- title_ja: 日本語タイトル
- description_ja: 日本語説明
- translated_at: 翻訳日時
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8f3c9ea1d2b5'
down_revision: Union[str, None] = '5a89dabb37d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """翻訳キャッシュカラムを追加"""
    # discoveries テーブルに翻訳関連カラムを追加
    op.add_column('discoveries', sa.Column('title_ja', sa.String(length=500), nullable=True))
    op.add_column('discoveries', sa.Column('description_ja', sa.Text(), nullable=True))
    op.add_column('discoveries', sa.Column('translated_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    """翻訳キャッシュカラムを削除（ロールバック用）"""
    op.drop_column('discoveries', 'translated_at')
    op.drop_column('discoveries', 'description_ja')
    op.drop_column('discoveries', 'title_ja')
