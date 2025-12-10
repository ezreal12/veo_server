"""Add Phase 7 models (User, Credit, Video, Payment, System)

Revision ID: 7a3b1e4953cb
Revises: 
Create Date: 2025-12-10 20:25:19.082255

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a3b1e4953cb'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
