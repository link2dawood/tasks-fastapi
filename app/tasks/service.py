from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from sqlalchemy import func, and_
from typing import Optional, List
from datetime import datetime, date, timedelta
import uuid
import pytz
from app.tasks.models import Task
from app.workspaces.models import WorkspaceMember
from app.core.enums import TaskStatus, MemberStatus


async def get_user_tasks(
    session: AsyncSession,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,  # REQUIRED: Always filter by current workspace
    status_filter: Optional[TaskStatus] = None,
    folder_id: Optional[uuid.UUID] = None,
    priority: Optional[str] = None,  # TaskPriority enum value as string
    due_today: Optional[bool] = None,
    include_deleted: bool = False,
    timezone: Optional[str] = None
) -> List[Task]:
    """
    Business logic: Get tasks scoped to CURRENT WORKSPACE.
    
    CPM Critique Implementation:
    - ALWAYS filters by workspace_id (never rely on just user_id)
    - Prevents users from accidentally seeing tasks from another team
    - Ensures proper multi-tenant isolation
    
    Phase 3 "Any.do" Polish:
    - Soft delete: Only returns non-deleted tasks (deleted_at IS NULL) by default
    - "My Day" Logic: Supports due_today filter for daily planner
    - Position sorting: Orders by position (ascending) for drag-and-drop UI
    
    Args:
        status_filter: Filter by status (useful for hiding done tasks)
        due_today: If True, only return tasks due today (between start and end of day)
        include_deleted: If True, include soft-deleted tasks (default: False)
    """
    # CRITICAL: Verify user has access to this workspace
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    # Build query - ALWAYS filter by workspace_id
    statement = select(Task).where(Task.workspace_id == workspace_id)
    
    # Soft delete filter: Exclude deleted tasks by default
    if not include_deleted:
        statement = statement.where(Task.deleted_at.is_(None))
    
    # "My Day" Logic: Filter tasks due today (with timezone support)
    if due_today:
        # CPM Critique: Handle timezone to prevent "My Day" resetting at wrong time
        # If timezone provided, use it; otherwise default to UTC
        if timezone:
            try:
                tz = pytz.timezone(timezone)
                now = datetime.now(tz)
                today_start = tz.localize(datetime.combine(now.date(), datetime.min.time()))
                today_end = tz.localize(datetime.combine(now.date(), datetime.max.time()))
                # Convert to UTC for database comparison (assuming due_at is stored in UTC)
                today_start_utc = today_start.astimezone(pytz.UTC).replace(tzinfo=None)
                today_end_utc = today_end.astimezone(pytz.UTC).replace(tzinfo=None)
            except pytz.exceptions.UnknownTimeZoneError:
                # Invalid timezone, fallback to UTC
                today_start_utc = datetime.combine(date.today(), datetime.min.time())
                today_end_utc = datetime.combine(date.today(), datetime.max.time())
        else:
            # Default to UTC if no timezone provided
            today_start_utc = datetime.combine(date.today(), datetime.min.time())
            today_end_utc = datetime.combine(date.today(), datetime.max.time())
        
        statement = statement.where(
            and_(
                Task.due_at >= today_start_utc,
                Task.due_at <= today_end_utc
            )
        )
    
    # Filter by status if provided
    if status_filter:
        statement = statement.where(Task.status == status_filter)
    
    # Filter by folder_id if provided
    if folder_id:
        statement = statement.where(Task.folder_id == folder_id)
    
    # Filter by priority if provided
    if priority:
        from app.core.enums import TaskPriority
        try:
            priority_enum = TaskPriority(priority)
            statement = statement.where(Task.priority == priority_enum)
        except ValueError:
            pass  # Invalid priority, ignore filter
    
    # Exclude sub-tasks by default (only show parent tasks)
    statement = statement.where(Task.parent_task_id.is_(None))
    
    # Position sorting: Order by position (ascending) for drag-and-drop UI
    # Tasks without position come last
    # Note: If ORDER BY position becomes slow with many tasks, consider adding index:
    # idx_tasks_ordering: (workspace_id, folder_id, position) WHERE deleted_at IS NULL
    # This matches the exact list view query pattern and replaces needing separate position index.
    statement = statement.order_by(
        Task.position.asc().nulls_last(),
        Task.created_at.desc()  # Fallback to creation date
    )
    
    result = await session.execute(statement)
    tasks = result.scalars().all()
    return list(tasks)


async def create_task(
    session: AsyncSession,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    title: str,
    description: Optional[str] = None,
    status: TaskStatus = TaskStatus.TODO,
    priority: Optional[str] = None,  # TaskPriority enum value as string
    folder_id: Optional[uuid.UUID] = None,
    due_at: Optional[datetime] = None,
    snooze_until: Optional[datetime] = None,
    assigned_to_user_id: Optional[uuid.UUID] = None,
    contact_id: Optional[uuid.UUID] = None,
    position: Optional[float] = None,
    parent_task_id: Optional[uuid.UUID] = None
) -> Task:
    """
    Business logic: Create a task.
    - Automatically uses workspace_id from user's session/token
    - Validates that assigned_to_user_id (if provided) belongs to that workspace
    - CRITICAL: Validates folder_id and contact_id belong to the same workspace (data integrity)
      This prevents tasks from pointing to folders/contacts from another workspace.
      For MVP, enforced in service layer. Later can be hardened with composite keys/FKs.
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
    
    # Validate assigned_to_user_id belongs to workspace (if provided)
    if assigned_to_user_id:
        assigned_member_statement = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == assigned_to_user_id,
            WorkspaceMember.status == MemberStatus.ACTIVE
        )
        result = await session.execute(assigned_member_statement)
        assigned_member = result.first()
        if not assigned_member:
            raise ValueError("assigned_to_user_id must be a member of the workspace")
    
    # CRITICAL: Validate contact_id belongs to workspace (if provided)
    # This enforces workspace consistency - prevents tasks from pointing to contacts from another workspace
    # For MVP: enforced in service layer. Later can be hardened with composite keys/FKs.
    if contact_id:
        from app.contacts.models import Contact
        contact_statement = select(Contact).where(
            Contact.id == contact_id,
            Contact.workspace_id == workspace_id,
            Contact.deleted_at.is_(None)
        )
        result = await session.execute(contact_statement)
        contact = result.first()
        if not contact:
            raise ValueError("contact_id must belong to the workspace")
    
    # CRITICAL: Validate folder_id belongs to workspace (if provided)
    # This enforces workspace consistency - prevents tasks from pointing to folders from another workspace
    # For MVP: enforced in service layer. Later can be hardened with composite keys/FKs.
    if folder_id:
        from app.folders.models import Folder
        folder_statement = select(Folder).where(
            Folder.id == folder_id,
            Folder.workspace_id == workspace_id,
            Folder.deleted_at.is_(None)
        )
        result = await session.execute(folder_statement)
        folder = result.first()
        if not folder:
            raise ValueError("folder_id must belong to the workspace")
    
    # CRITICAL: Validate parent_task_id belongs to the same workspace (if provided)
    if parent_task_id:
        parent_task_statement = select(Task).where(
            Task.id == parent_task_id,
            Task.workspace_id == workspace_id,
            Task.deleted_at.is_(None)
        )
        result = await session.execute(parent_task_statement)
        parent_task = result.scalar_one_or_none()
        if not parent_task:
            raise ValueError("Parent task not found or does not belong to this workspace")
    
    # Parse priority
    from app.core.enums import TaskPriority
    priority_enum = TaskPriority.MEDIUM
    if priority:
        try:
            priority_enum = TaskPriority(priority)
        except ValueError:
            pass  # Invalid priority, use default
    
    # Auto-assign position if not provided (for drag-and-drop ordering)
    if position is None:
        max_position_statement = select(func.max(Task.position)).where(
            Task.workspace_id == workspace_id,
            Task.deleted_at.is_(None)
        )
        result = await session.execute(max_position_statement)
        max_position = result.first() or 0.0
        position = max_position + 1.0
    
    # Validate: If status is SNOOZED, snooze_until must be provided
    if status == TaskStatus.SNOOZED and not snooze_until:
        raise ValueError("snooze_until is required when status is SNOOZED")
    
    # Create task
    new_task = Task(
        workspace_id=workspace_id,
        folder_id=folder_id,
        parent_task_id=parent_task_id,
        title=title,
        description=description,
        status=status,
        priority=priority_enum,
        due_at=due_at,
        snooze_until=snooze_until,
        assigned_to_user_id=assigned_to_user_id,
        contact_id=contact_id,  # Link to contact
        created_by=user_id,
        position=position  # Position for drag-and-drop ordering
    )
    
    session.add(new_task)
    await session.flush()
    await session.refresh(new_task)
    
    return new_task


async def update_task(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: uuid.UUID,
    title: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[str] = None,  # TaskPriority enum value as string
    folder_id: Optional[uuid.UUID] = None,
    due_at: Optional[datetime] = None,
    snooze_until: Optional[datetime] = None,
    assigned_to_user_id: Optional[uuid.UUID] = None,
    contact_id: Optional[uuid.UUID] = None,
    position: Optional[float] = None
) -> Task:
    """
    Business logic: Update a task (PATCH - only update provided fields).
    - CRITICAL: Validates user has access to task's workspace (never rely on just user_id)
    - Validates assigned_to_user_id belongs to workspace (if provided)
    - CRITICAL: Validates folder_id and contact_id belong to the same workspace (data integrity)
      This prevents tasks from pointing to folders/contacts from another workspace.
      For MVP, enforced in service layer. Later can be hardened with composite keys/FKs.
    - Automatically sets completed_at when status changes to DONE
    """
    # Get task
    statement = select(Task).where(Task.id == task_id)
    result = await session.execute(statement)
    task = result.scalar_one_or_none()
    if not task:
        raise ValueError("Task not found")
    
    # CRITICAL: Validate workspace access - always check workspace_id, not just user_id
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == task.workspace_id,  # Task's workspace
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    if not member:
        raise PermissionError("Access denied to this task")
    
    # Validate assigned_to_user_id belongs to workspace (if provided)
    if assigned_to_user_id:
        assigned_member_statement = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == task.workspace_id,
            WorkspaceMember.user_id == assigned_to_user_id,
            WorkspaceMember.status == MemberStatus.ACTIVE
        )
        result = await session.execute(assigned_member_statement)
        assigned_member = result.first()
        if not assigned_member:
            raise ValueError("assigned_to_user_id must be a member of the workspace")
    
    # CRITICAL: Validate folder_id belongs to workspace (if provided)
    # This enforces workspace consistency - prevents tasks from pointing to folders from another workspace
    # For MVP: enforced in service layer. Later can be hardened with composite keys/FKs.
    if folder_id:
        from app.folders.models import Folder
        folder_statement = select(Folder).where(
            Folder.id == folder_id,
            Folder.workspace_id == task.workspace_id,
            Folder.deleted_at.is_(None)
        )
        result = await session.execute(folder_statement)
        folder = result.first()
        if not folder:
            raise ValueError("folder_id must belong to the workspace")
    
    # CRITICAL: Validate contact_id belongs to workspace (if provided)
    # This enforces workspace consistency - prevents tasks from pointing to contacts from another workspace
    # For MVP: enforced in service layer. Later can be hardened with composite keys/FKs.
    if contact_id is not None:
        from app.contacts.models import Contact
        contact_statement = select(Contact).where(
            Contact.id == contact_id,
            Contact.workspace_id == task.workspace_id,
            Contact.deleted_at.is_(None)
        )
        result = await session.execute(contact_statement)
        contact = result.first()
        if not contact:
            raise ValueError("contact_id must belong to the workspace")
    
    # Update fields (PATCH - only update provided fields)
    if title is not None:
        task.title = title
    if description is not None:
        task.description = description
    if priority is not None:
        from app.core.enums import TaskPriority
        try:
            task.priority = TaskPriority(priority)
        except ValueError:
            pass  # Invalid priority, ignore
    if folder_id is not None:
        task.folder_id = folder_id
    if status is not None:
        old_status = task.status
        task.status = status
        # Auto-set completed_at when status changes to DONE
        if status == TaskStatus.DONE and task.completed_at is None:
            task.completed_at = datetime.utcnow()
        # Clear completed_at when status changes away from DONE
        elif status != TaskStatus.DONE:
            task.completed_at = None
        
        # Handle SNOOZED status: If status is changed to SNOOZED, snooze_until must be set
        # If status is changed away from SNOOZED, clear snooze_until
        if status == TaskStatus.SNOOZED:
            # If snooze_until is not set, this is an error (should be set by frontend)
            # But we'll allow it and let the scheduler handle it
            pass
        elif old_status == TaskStatus.SNOOZED and status != TaskStatus.SNOOZED:
            # Clear snooze_until when status changes away from SNOOZED
            task.snooze_until = None
        
        # Business logic: When task is marked as "Done", you might want to:
        # - Check if it was a "Sales Call" task
        # - Trigger an email notification
        # - Update a Lead's status
        # Example:
        # if status == TaskStatus.DONE and old_status != TaskStatus.DONE:
        #     if "Sales Call" in task.title:
        #         # Trigger email notification
        #         # send_email_notification(task)
        #         # Update related lead status
        #         # update_lead_status(task.workspace_id, task.assigned_to_user_id)
    if due_at is not None:
        task.due_at = due_at
    if snooze_until is not None:
        task.snooze_until = snooze_until
    if assigned_to_user_id is not None:
        task.assigned_to_user_id = assigned_to_user_id
    if contact_id is not None:
        task.contact_id = contact_id
    if position is not None:
        task.position = position
    
    task.updated_at = datetime.utcnow()
    
    session.add(task)
    await session.flush()
    await session.refresh(task)
    
    return task


async def get_task_by_id(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: uuid.UUID
) -> Task:
    """
    Business logic: Get a single task by ID.
    - CRITICAL: Validates user has access to task's workspace (never rely on just user_id)
    - Ensures proper multi-tenant isolation
    """
    statement = select(Task).where(Task.id == task_id)
    result = await session.execute(statement)
    task = result.scalar_one_or_none()
    if not task:
        raise ValueError("Task not found")
    
    # CRITICAL: Validate workspace access - always check workspace_id
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == task.workspace_id,  # Task's workspace
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    if not member:
        raise PermissionError("Access denied to this task")
    
    return task


async def soft_delete_task(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: uuid.UUID
) -> Task:
    """
    Business logic: Soft delete a task (sets deleted_at timestamp).
    - CRITICAL: Validates user has access to task's workspace
    - Does not permanently delete, allows for recovery
    """
    task = await get_task_by_id(session, task_id, user_id)
    
    # Soft delete: Set deleted_at timestamp
    task.deleted_at = datetime.utcnow()
    
    session.add(task)
    await session.flush()
    await session.refresh(task)
    
    return task


async def restore_task(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: uuid.UUID
) -> Task:
    """
    Business logic: Restore a soft-deleted task (clears deleted_at).
    - CRITICAL: Validates user has access to task's workspace
    """
    # Get task including deleted ones
    statement = select(Task).where(Task.id == task_id)
    result = await session.execute(statement)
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
    
    # Restore: Clear deleted_at
    task.deleted_at = None
    
    session.add(task)
    await session.flush()
    await session.refresh(task)
    
    return task


async def normalize_task_positions(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> int:
    """
    Business logic: Normalize task positions to whole numbers.
    - Prevents position collision from repeated drag-and-drop operations
    - Reassigns positions as 1.0, 2.0, 3.0, etc.
    - Returns number of tasks normalized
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
    
    # Get all non-deleted tasks ordered by current position
    statement = select(Task).where(
        Task.workspace_id == workspace_id,
        Task.deleted_at.is_(None)
    ).order_by(
        Task.position.asc().nulls_last(),
        Task.created_at.asc()
    )
    result = await session.execute(statement)
    tasks = result.scalars().all()
    
    # Normalize positions
    normalized_count = 0
    for index, task in enumerate(tasks, start=1):
        new_position = float(index)
        if task.position != new_position:
            task.position = new_position
            session.add(task)
            normalized_count += 1
    
    if normalized_count > 0:
        await session.flush()
    
    return normalized_count
