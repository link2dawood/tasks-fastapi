from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List
from datetime import datetime, date, timedelta
import pytz
import uuid
from app.tasks.models import Task
from app.workspaces.models import WorkspaceMember
from app.core.enums import MemberStatus


async def get_today_tasks(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    timezone: str = "UTC"
) -> List[Task]:
    """
    Get tasks assigned to the current date (Any.do "Focus" view).
    Uses timezone-aware date calculation.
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
    
    # Get timezone-aware start and end of day
    try:
        tz = pytz.timezone(timezone)
    except pytz.UnknownTimeZoneError:
        tz = pytz.UTC
    
    now = datetime.now(tz)
    start_of_day = tz.localize(datetime.combine(now.date(), datetime.min.time()))
    end_of_day = start_of_day + timedelta(days=1)
    
    # Convert to UTC for database query
    start_of_day_utc = start_of_day.astimezone(pytz.UTC).replace(tzinfo=None)
    end_of_day_utc = end_of_day.astimezone(pytz.UTC).replace(tzinfo=None)
    
    # Get tasks due today
    statement = select(Task).where(
        Task.workspace_id == workspace_id,
        Task.deleted_at.is_(None),
        Task.due_at >= start_of_day_utc,
        Task.due_at < end_of_day_utc
    ).order_by(Task.priority.desc(), Task.position.asc().nulls_last(), Task.created_at.asc())
    
    result = await session.execute(statement)
    return list(result.scalars().all())


async def add_task_to_today(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: uuid.UUID,
    timezone: str = "UTC"
) -> Task:
    """
    Add an existing task to the "Today" view by setting due_at to today.
    CRITICAL: Validates user has access to task's workspace.
    """
    # Get task
    task_statement = select(Task).where(Task.id == task_id, Task.deleted_at.is_(None))
    result = await session.execute(task_statement)
    task = result.scalar_one_or_none()
    
    if not task:
        raise ValueError("Task not found")
    
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == task.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this task")
    
    # Get timezone-aware end of today
    try:
        tz = pytz.timezone(timezone)
    except pytz.UnknownTimeZoneError:
        tz = pytz.UTC
    
    now = datetime.now(tz)
    end_of_day = tz.localize(datetime.combine(now.date(), datetime.max.time()))
    
    # Set due_at to end of today (so it appears in "Today" view)
    task.due_at = end_of_day.astimezone(pytz.UTC).replace(tzinfo=None)
    
    session.add(task)
    await session.flush()
    await session.refresh(task)
    
    return task


async def remove_task_from_today(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: uuid.UUID
) -> Task:
    """
    Remove a task from "Today" view by clearing due_at (without deleting the task).
    CRITICAL: Validates user has access to task's workspace.
    """
    # Get task
    task_statement = select(Task).where(Task.id == task_id, Task.deleted_at.is_(None))
    result = await session.execute(task_statement)
    task = result.scalar_one_or_none()
    
    if not task:
        raise ValueError("Task not found")
    
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == task.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this task")
    
    # Clear due_at (removes from "Today" view)
    task.due_at = None
    
    session.add(task)
    await session.flush()
    await session.refresh(task)
    
    return task

