from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List, Optional
from datetime import datetime
import uuid
from app.tasks.models import Task
from app.core.enums import TaskStatus
from app.workspaces.models import WorkspaceMember
from app.core.enums import MemberStatus


async def get_subtasks(
    session: AsyncSession,
    parent_task_id: uuid.UUID,
    user_id: uuid.UUID
) -> List[Task]:
    """
    Get all sub-tasks for a parent task.
    CRITICAL: Validates user has access to parent task's workspace.
    """
    # First, get the parent task to validate access
    parent_statement = select(Task).where(Task.id == parent_task_id, Task.deleted_at.is_(None))
    result = await session.execute(parent_statement)
    parent_task = result.scalar_one_or_none()
    
    if not parent_task:
        raise ValueError("Parent task not found")
    
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == parent_task.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this task")
    
    # Get sub-tasks
    statement = select(Task).where(
        Task.parent_task_id == parent_task_id,
        Task.deleted_at.is_(None)
    ).order_by(Task.position.asc().nulls_last(), Task.created_at.asc())
    
    result = await session.execute(statement)
    return list(result.scalars().all())


async def create_subtask(
    session: AsyncSession,
    parent_task_id: uuid.UUID,
    title: str,
    user_id: uuid.UUID,
    description: Optional[str] = None
) -> Task:
    """
    Add a checklist item (sub-task) to a parent task.
    CRITICAL: Validates user has access to parent task's workspace.
    """
    # Get parent task
    parent_statement = select(Task).where(Task.id == parent_task_id, Task.deleted_at.is_(None))
    result = await session.execute(parent_statement)
    parent_task = result.scalar_one_or_none()
    
    if not parent_task:
        raise ValueError("Parent task not found")
    
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == parent_task.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this task")
    
    # Create sub-task
    subtask = Task(
        workspace_id=parent_task.workspace_id,
        parent_task_id=parent_task_id,
        title=title,
        description=description,
        status=TaskStatus.TODO,
        created_by=user_id,
        folder_id=parent_task.folder_id  # Inherit folder from parent
    )
    
    session.add(subtask)
    await session.flush()
    await session.refresh(subtask)
    
    return subtask


async def toggle_subtask(
    session: AsyncSession,
    subtask_id: uuid.UUID,
    user_id: uuid.UUID
) -> Task:
    """
    Toggle completion of a sub-task.
    CRITICAL: Validates user has access to sub-task's workspace.
    """
    statement = select(Task).where(Task.id == subtask_id, Task.deleted_at.is_(None))
    result = await session.execute(statement)
    subtask = result.scalar_one_or_none()
    
    if not subtask:
        raise ValueError("Sub-task not found")
    
    if subtask.parent_task_id is None:
        raise ValueError("This is not a sub-task")
    
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == subtask.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this sub-task")
    
    # Toggle status
    if subtask.status == TaskStatus.DONE:
        subtask.status = TaskStatus.TODO
        subtask.completed_at = None
    else:
        subtask.status = TaskStatus.DONE
        subtask.completed_at = datetime.utcnow()
    
    session.add(subtask)
    await session.flush()
    await session.refresh(subtask)
    
    return subtask


async def delete_subtask(
    session: AsyncSession,
    subtask_id: uuid.UUID,
    user_id: uuid.UUID
) -> None:
    """
    Remove a checklist item (soft delete).
    CRITICAL: Validates user has access to sub-task's workspace.
    """
    statement = select(Task).where(Task.id == subtask_id, Task.deleted_at.is_(None))
    result = await session.execute(statement)
    subtask = result.scalar_one_or_none()
    
    if not subtask:
        raise ValueError("Sub-task not found")
    
    if subtask.parent_task_id is None:
        raise ValueError("This is not a sub-task")
    
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == subtask.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this sub-task")
    
    # Soft delete
    subtask.deleted_at = datetime.utcnow()
    session.add(subtask)
    await session.flush()

