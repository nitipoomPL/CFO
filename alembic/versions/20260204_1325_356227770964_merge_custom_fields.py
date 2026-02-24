"""merge_custom_fields

Revision ID: 356227770964
Revises: 20260203_add_product_name, 20260204_custom_fields
Create Date: 2026-02-04 13:25:43.179829+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '356227770964'
down_revision: Union[str, None] = ('20260203_add_product_name', '20260204_custom_fields')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
