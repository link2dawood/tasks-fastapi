from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import Optional, List
from app.workspaces.models import Workspace, WorkspaceMember
from app.users.models import User
from app.core.enums import WorkspaceRole, MemberStatus
import uuid


async def get_workspace_by_id(
    session: AsyncSession,
    workspace_id: uuid.UUID
) -> Optional[Workspace]:
    """Get a workspace by ID"""
    statement = select(Workspace).where(Workspace.id == workspace_id)
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def get_user_workspaces(
    session: AsyncSession,
    user_id: uuid.UUID
) -> List[Workspace]:
    """Get all workspaces that a user is a member of"""
    statement = select(WorkspaceMember).where(
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(statement)
    members = list(result.scalars().all())
    
    if not members:
        return []
    
    workspace_ids = [member.workspace_id for member in members]
    statement = select(Workspace).where(Workspace.id.in_(workspace_ids))
    result = await session.execute(statement)
    return list(result.scalars().all())


async def create_workspace(
    session: AsyncSession,
    name: str,
    created_by: uuid.UUID
) -> Workspace:
    """Create a new workspace"""
    new_workspace = Workspace(
        name=name,
        created_by=created_by
    )
    session.add(new_workspace)
    await session.flush()
    
    # Create workspace member (owner)
    workspace_member = WorkspaceMember(
        workspace_id=new_workspace.id,
        user_id=created_by,
        role=WorkspaceRole.OWNER,
        status=MemberStatus.ACTIVE
    )
    session.add(workspace_member)
    await session.flush()
    await session.refresh(new_workspace)
    
    return new_workspace


async def update_workspace(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    name: Optional[str] = None
) -> Workspace:
    """Update workspace information"""
    statement = select(Workspace).where(Workspace.id == workspace_id)
    result = await session.execute(statement)
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise ValueError("Workspace not found")
    
    if name is not None:
        workspace.name = name
    
    session.add(workspace)
    await session.flush()
    await session.refresh(workspace)
    
    return workspace


async def get_workspace_members(
    session: AsyncSession,
    workspace_id: uuid.UUID
) -> List[WorkspaceMember]:
    """Get all members of a workspace"""
    statement = select(WorkspaceMember).where(WorkspaceMember.workspace_id == workspace_id)
    result = await session.execute(statement)
    return list(result.scalars().all())


async def get_workspace_member(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> Optional[WorkspaceMember]:
    """Get a specific workspace member"""
    statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id
    )
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def ensure_workspace_permission(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    required_roles: List[WorkspaceRole] = [WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
) -> bool:
    """
    Ensure user has required permission (owner or admin) in workspace.
    Raises PermissionError if user doesn't have required role.
    """
    member = await get_workspace_member(session, workspace_id, user_id)
    
    if not member or member.status != MemberStatus.ACTIVE:
        raise PermissionError("User is not an active member of this workspace")
    
    if member.role not in required_roles:
        raise PermissionError(f"User must be {', '.join([r.value for r in required_roles])} to perform this action")
    
    return True


async def add_workspace_member(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    role: WorkspaceRole = WorkspaceRole.MEMBER,
    status: MemberStatus = MemberStatus.INVITED
) -> WorkspaceMember:
    """
    Add a member to a workspace.
    Note: Caller must verify permission (owner/admin) before calling this.
    """
    # Check if member already exists
    statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id
    )
    result = await session.execute(statement)
    existing_member = result.scalar_one_or_none()
    
    if existing_member:
        raise ValueError("User is already a member of this workspace")
    
    workspace_member = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=user_id,
        role=role,
        status=status
    )
    session.add(workspace_member)
    await session.flush()
    await session.refresh(workspace_member)
    
    return workspace_member


async def update_workspace_member(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    role: Optional[WorkspaceRole] = None,
    status: Optional[MemberStatus] = None
) -> WorkspaceMember:
    """
    Update a workspace member's role or status.
    Note: Caller must verify permission (owner/admin) before calling this.
    """
    member = await get_workspace_member(session, workspace_id, user_id)
    
    if not member:
        raise ValueError("User is not a member of this workspace")
    
    if role is not None:
        member.role = role
    if status is not None:
        member.status = status
    
    session.add(member)
    await session.flush()
    await session.refresh(member)
    
    return member


async def delete_workspace_member(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> None:
    """
    Remove a member from a workspace.
    Note: Caller must verify permission (owner/admin) before calling this.
    """
    member = await get_workspace_member(session, workspace_id, user_id)
    
    if not member:
        raise ValueError("User is not a member of this workspace")
    
    await session.delete(member)
    await session.flush()


async def delete_workspace(
    session: AsyncSession,
    workspace_id: uuid.UUID
) -> None:
    """
    Delete a workspace and all its members.
    Note: This will cascade delete all related data (tasks, contacts, etc.)
    Caller must verify permission (owner) before calling this.
    """
    workspace = await get_workspace_by_id(session, workspace_id)
    
    if not workspace:
        raise ValueError("Workspace not found")
    
    # Delete all workspace members first
    members = await get_workspace_members(session, workspace_id)
    for member in members:
        await session.delete(member)
    
    # Delete the workspace
    await session.delete(workspace)
    await session.flush()
