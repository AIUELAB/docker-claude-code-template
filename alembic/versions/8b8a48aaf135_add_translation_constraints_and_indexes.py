"""add_translation_constraints_and_indexes

Revision ID: 8b8a48aaf135
Revises: 9e8d7c6b5a4f
Create Date: 2025-11-16 05:41:28.614800

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8b8a48aaf135'
down_revision: Union[str, None] = '9e8d7c6b5a4f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Phase 3: 翻訳フィールドの制約とインデックスを追加

    1. title_ja を NOT NULL に変更（100%カバレッジ済み）
    2. title_ja にインデックスを追加（検索性能向上）
    3. description_ja にインデックスを追加（検索性能向上）
    """
    # title_ja を NOT NULL に変更
    # 注: 既に100%のレコードが翻訳済みのため安全に変更可能
    op.alter_column(
        'discoveries',
        'title_ja',
        existing_type=sa.String(500),
        nullable=False,
        existing_nullable=True
    )

    # title_ja にインデックスを追加（日本語タイトルでの検索を高速化）
    op.create_index(
        'ix_discoveries_title_ja',
        'discoveries',
        ['title_ja'],
        unique=False
    )

    # description_ja にインデックスを追加（日本語説明文での検索を高速化）
    # 注: TEXT型のため、プレフィックスインデックスを使用（最初の255文字）
    op.execute(
        'CREATE INDEX ix_discoveries_description_ja ON discoveries (description_ja(255))'
    )


def downgrade() -> None:
    """
    Phase 3の変更をロールバック

    1. description_ja のインデックスを削除
    2. title_ja のインデックスを削除
    3. title_ja を nullable に戻す
    """
    # description_ja のインデックスを削除
    op.drop_index('ix_discoveries_description_ja', table_name='discoveries')

    # title_ja のインデックスを削除
    op.drop_index('ix_discoveries_title_ja', table_name='discoveries')

    # title_ja を nullable に戻す
    op.alter_column(
        'discoveries',
        'title_ja',
        existing_type=sa.String(500),
        nullable=True,
        existing_nullable=False
    )
