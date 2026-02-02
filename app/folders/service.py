from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import Optional, List
from app.folders.models import Folder
from app.workspaces.models import WorkspaceMember
from app.core.enums import MemberStatus
import uuid


async def get_folder_by_id(
    session: AsyncSession,
    folder_id: uuid.UUID,
    user_id: uuid.UUID
) -> Optional[Folder]:
    """
    Get a folder by ID.
    CRITICAL: Validates user has access to folder's workspace.
    """
    statement = select(Folder).where(Folder.id == folder_id, Folder.deleted_at.is_(None))
    result = await session.execute(statement)
    folder = result.scalar_one_or_none()
    
    if not folder:
        return None
    
    # CRITICAL: Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == folder.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this folder")
    
    return folder


async def get_workspace_folders(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    include_deleted: bool = False
) -> List[Folder]:
    """
    Get all folders in a workspace.
    CRITICAL: Validates user has access to workspace.
    """
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    # Get folders
    statement = select(Folder).where(Folder.workspace_id == workspace_id)
    
    if not include_deleted:
        statement = statement.where(Folder.deleted_at.is_(None))
    
    result = await session.execute(statement)
    return list(result.scalars().all())


async def create_folder(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    name: str,
    created_by: uuid.UUID,
    color: Optional[str] = None,
    icon: Optional[str] = None
) -> Folder:
    """
    Create a new folder.
    CRITICAL: Validates user has access to workspace.
    """
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == created_by,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    new_folder = Folder(
        workspace_id=workspace_id,
        name=name,
        color=color,
        icon=icon,
        created_by=created_by
    )
    session.add(new_folder)
    await session.flush()
    await session.refresh(new_folder)
    
    return new_folder


async def update_folder(
    session: AsyncSession,
    folder_id: uuid.UUID,
    user_id: uuid.UUID,
    name: Optional[str] = None,
    color: Optional[str] = None,
    icon: Optional[str] = None
) -> Folder:
    """
    Update folder information.
    CRITICAL: Validates user has access to folder's workspace.
    """
    folder = await get_folder_by_id(session, folder_id, user_id)
    
    if not folder:
        raise ValueError("Folder not found")
    
    if name is not None:
        folder.name = name
    if color is not None:
        folder.color = color
    if icon is not None:
        folder.icon = icon
    
    session.add(folder)
    await session.flush()
    await session.refresh(folder)
    
    return folder


async def delete_folder(
    session: AsyncSession,
    folder_id: uuid.UUID,
    user_id: uuid.UUID,
    cascade_delete_tasks: bool = False
) -> None:
    """
    Delete a folder (soft delete by default).
    If cascade_delete_tasks is True, also soft-deletes all tasks in the folder.
    CRITICAL: Validates user has access to folder's workspace.
    """
    from datetime import datetime
    from app.tasks.models import Task
    
    folder = await get_folder_by_id(session, folder_id, user_id)
    
    if not folder:
        raise ValueError("Folder not found")
    
    # If cascade delete, soft-delete all tasks in the folder
    if cascade_delete_tasks:
        tasks_statement = select(Task).where(
            Task.folder_id == folder_id,
            Task.deleted_at.is_(None)
        )
        result = await session.execute(tasks_statement)
        tasks = result.scalars().all()
        
        for task in tasks:
            task.deleted_at = datetime.utcnow()
            session.add(task)
    
    # Soft delete the folder
    folder.deleted_at = datetime.utcnow()
    session.add(folder)
    await session.flush()

