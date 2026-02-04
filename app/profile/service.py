from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import Optional, Tuple
from app.users.models import User
from app.workspaces.models import Workspace, WorkspaceMember
from app.users.service import get_user_by_id, update_user
from app.core.enums import MemberStatus
import uuid


async def get_user_profile(
    session: AsyncSession,
    user_id: uuid.UUID
) -> Tuple[Optional[User], Optional[Workspace]]:
    """
    Get user profile by ID along with their workspace.
    Returns tuple of (User, Workspace) or (None, None) if not found.
    """
    user = await get_user_by_id(session, user_id)
    if not user:
        return None, None
    
    # Get user's workspace (the one they're a member of)
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    ).limit(1)
    result = await session.execute(workspace_member_statement)
    workspace_member = result.scalar_one_or_none()
    
    if not workspace_member:
        return user, None
    
    # Get workspace details
    workspace_statement = select(Workspace).where(Workspace.id == workspace_member.workspace_id)
    result = await session.execute(workspace_statement)
    workspace = result.scalar_one_or_none()
    
    return user, workspace


async def update_user_profile(
    session: AsyncSession,
    user_id: uuid.UUID,
    full_name: Optional[str] = None,
    is_active: Optional[bool] = None
) -> User:
    """Update user profile information"""
    return await update_user(
        session=session,
        user_id=user_id,
        full_name=full_name,
        is_active=is_active
    )

