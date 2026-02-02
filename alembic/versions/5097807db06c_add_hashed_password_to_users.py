"""add_hashed_password_to_users

Revision ID: 5097807db06c
Revises: 
Create Date: 2026-01-31 15:45:13.452287

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5097807db06c'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add hashed_password column to users table
    # Note: Indexes are managed separately via app/core/indexes.py, so we don't drop them here
    # For existing users, we'll set a temporary default, then remove it
    op.add_column('users', sa.Column('hashed_password', sa.String(), nullable=False, server_default=''))
    # Remove server default after adding column
    op.alter_column('users', 'hashed_password', server_default=None)


def downgrade() -> None:
    # Remove hashed_password column
    op.drop_column('users', 'hashed_password')
