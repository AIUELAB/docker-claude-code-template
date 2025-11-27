"""Add description_summary_ja column to discoveries

Revision ID: 9e8d7c6b5a4f
Revises: 73aa72bcc362
Create Date: 2025-11-15 08:00:00.000000

Phase 2: 説明文の日本語要約追加
- description_summary_ja: 日本語要約（200文字前後）
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9e8d7c6b5a4f'
down_revision: Union[str, None] = '73aa72bcc362'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """説明文要約カラムを追加"""
    # discoveries テーブルに要約カラムを追加
    op.add_column('discoveries', sa.Column('description_summary_ja', sa.Text(), nullable=True))


def downgrade() -> None:
    """説明文要約カラムを削除（ロールバック用）"""
    op.drop_column('discoveries', 'description_summary_ja')
