from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List, Optional
from datetime import datetime, timedelta
import uuid
from app.reminders.models import Reminder
from app.tasks.models import Task
from app.workspaces.models import WorkspaceMember
from app.core.enums import MemberStatus


async def create_reminder(
    session: AsyncSession,
    task_id: uuid.UUID,
    reminder_at: datetime,
    user_id: uuid.UUID
) -> Reminder:
    """
    Set a specific timestamp for a task notification.
    CRITICAL: Validates user has access to task's workspace.
    """
    # Get task to validate access
    task_statement = select(Task).where(Task.id == task_id)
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
    
    # Create reminder with denormalized workspace_id (for scheduler performance)
    reminder = Reminder(
        workspace_id=task.workspace_id,  # Denormalized for scheduler performance
        task_id=task_id,
        reminder_at=reminder_at,
        created_by=user_id
    )
    
    session.add(reminder)
    await session.flush()
    await session.refresh(reminder)
    
    return reminder


async def get_upcoming_reminders(
    session: AsyncSession,
    user_id: uuid.UUID,
    hours_ahead: int = 24
) -> List[Reminder]:
    """
    Get all reminders triggered in the next N hours (default 24).
    CRITICAL: Only returns reminders for tasks in user's workspaces.
    """
    now = datetime.utcnow()
    future = now + timedelta(hours=hours_ahead)
    
    # Get user's workspace IDs
    workspace_member_statement = select(WorkspaceMember.workspace_id).where(
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    workspace_ids = [row[0] for row in result.all()]
    
    if not workspace_ids:
        return []
    
    # Get upcoming reminders using denormalized workspace_id (no join needed)
    reminder_statement = select(Reminder).where(
        Reminder.workspace_id.in_(workspace_ids),  # Use denormalized workspace_id for performance
        Reminder.reminder_at >= now,
        Reminder.reminder_at <= future,
        Reminder.notified == False
    ).order_by(Reminder.reminder_at.asc())
    
    result = await session.execute(reminder_statement)
    return list(result.scalars().all())


async def delete_reminder(
    session: AsyncSession,
    reminder_id: uuid.UUID,
    user_id: uuid.UUID
) -> None:
    """
    Cancel a reminder (hard delete - permanently removes from database).
    CRITICAL: Validates user has access to reminder's task workspace.
    """
    # Get reminder
    reminder_statement = select(Reminder).where(Reminder.id == reminder_id)
    result = await session.execute(reminder_statement)
    reminder = result.scalar_one_or_none()
    
    if not reminder:
        raise ValueError("Reminder not found")
    
    # Get task to validate access
    task_statement = select(Task).where(Task.id == reminder.task_id)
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
        raise PermissionError("Access denied to this reminder")
    
    # Hard delete
    await session.delete(reminder)
    await session.flush()

