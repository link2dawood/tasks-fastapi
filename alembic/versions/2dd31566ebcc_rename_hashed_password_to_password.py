"""rename_hashed_password_to_password

Revision ID: 2dd31566ebcc
Revises: 5097807db06c
Create Date: 2026-01-31 15:48:48.879054

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2dd31566ebcc'
down_revision: Union[str, None] = '5097807db06c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop indexes managed by app/core/indexes.py to avoid conflicts
    op.drop_index('idx_contacts_deleted_at', table_name='contacts', postgresql_where='(deleted_at IS NULL)')
    op.drop_index('idx_tasks_contact_id', table_name='tasks', postgresql_where='(contact_id IS NOT NULL)')
    op.drop_index('idx_tasks_deleted_at', table_name='tasks', postgresql_where='(deleted_at IS NULL)')
    op.drop_index('idx_workspace_members_user_id', table_name='workspace_members')
    
    # Rename column instead of drop/add to preserve data
    op.alter_column('users', 'hashed_password', new_column_name='password')
    
    # Indexes will be recreated by app/core/indexes.py on next startup


def downgrade() -> None:
    # Rename column back
    op.alter_column('users', 'password', new_column_name='hashed_password')
    
    # Recreate indexes that were dropped in upgrade
    op.create_index('idx_workspace_members_user_id', 'workspace_members', ['user_id'], unique=False)
    op.create_index('idx_tasks_deleted_at', 'tasks', ['deleted_at'], unique=False, postgresql_where='(deleted_at IS NULL)')
    op.create_index('idx_tasks_contact_id', 'tasks', ['contact_id'], unique=False, postgresql_where='(contact_id IS NOT NULL)')
    op.create_index('idx_contacts_deleted_at', 'contacts', ['deleted_at'], unique=False, postgresql_where='(deleted_at IS NULL)')
