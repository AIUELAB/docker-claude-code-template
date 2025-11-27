"""add_tips_tables

Revision ID: fe263714694d
Revises: 8b8a48aaf135
Create Date: 2025-11-16 22:55:49.854133

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fe263714694d'
down_revision: Union[str, None] = '8b8a48aaf135'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Tipsテーブル作成
    op.create_table(
        'tips',
        sa.Column('id', sa.String(255), primary_key=True, index=True),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('content_ja', sa.Text, nullable=True),  # 日本語訳
        sa.Column('category', sa.String(50), nullable=False, index=True),  # setting, prompt, shortcut, workflow, command, config
        sa.Column('tip_type', sa.String(50), nullable=False, index=True),  # quick_win, optimization, troubleshooting, best_practice
        sa.Column('practicality_score', sa.Float, nullable=False, default=0.0),
        sa.Column('reproducibility_score', sa.Float, nullable=False, default=0.0),
        sa.Column('extracted_by', sa.String(20), nullable=False),  # pattern, ai, hybrid
        sa.Column('source_url', sa.Text, nullable=True),
        sa.Column('source_title', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Discovery-Tipsリレーションテーブル
    op.create_table(
        'discovery_tips',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('discovery_id', sa.String(255), sa.ForeignKey('discoveries.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('tip_id', sa.String(255), sa.ForeignKey('tips.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('discovery_id', 'tip_id', name='uq_discovery_tip'),
    )

    # Tipsテーブルのインデックス
    op.create_index('idx_tips_category_type', 'tips', ['category', 'tip_type'])
    op.create_index('idx_tips_practicality', 'tips', ['practicality_score'])
    op.create_index('idx_tips_reproducibility', 'tips', ['reproducibility_score'])


def downgrade() -> None:
    op.drop_index('idx_tips_reproducibility', table_name='tips')
    op.drop_index('idx_tips_practicality', table_name='tips')
    op.drop_index('idx_tips_category_type', table_name='tips')
    op.drop_table('discovery_tips')
    op.drop_table('tips')
