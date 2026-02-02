from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
import uuid

from app.core.database import get_session
from app.core.dependencies import (
    get_current_user_id,
    get_current_workspace_id,
    get_current_user_and_workspace,
    get_user_workspace_id,
    ensure_workspace_access
)
from app.core.enums import TaskStatus
from app.tasks.schema import TaskCreate, TaskUpdate, TaskRead
from app.tasks.service import (
    get_user_tasks,
    create_task,
    update_task,
    get_task_by_id,
    soft_delete_task,
    restore_task,
    normalize_task_positions
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/", response_model=List[TaskRead])
async def list_tasks(
    status: Optional[TaskStatus] = Query(None, description="Filter by status (e.g., hide done tasks)"),
    folder_id: Optional[str] = Query(None, description="Filter by folder ID"),
    priority: Optional[str] = Query(None, description="Filter by priority (low, medium, high, urgent)"),
    due_today: Optional[bool] = Query(None, description="Filter tasks due today (My Day logic)"),
    include_deleted: bool = Query(False, description="Include soft-deleted tasks"),
    timezone: Optional[str] = Header(None, alias="X-Timezone", description="User's timezone (e.g., 'America/New_York') for My Day calculation"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),  # From JWT token
    session: AsyncSession = Depends(get_session)
):
    """
    A. List Tasks (GET /tasks)
    - ALWAYS scoped to current_workspace_id from JWT token (gatekeeper)
    - Never relies on just user_id to prevent cross-workspace data leakage
    - Optional status filter (useful for hiding done tasks to clear clutter)
    
    Phase 3 "Any.do" Polish:
    - due_today: Filter tasks due today (for "My Day" daily planner)
    - include_deleted: Include soft-deleted tasks (default: False)
    - Position sorting: Tasks are automatically sorted by position for drag-and-drop UI
    """
    try:
        folder_uuid = None
        if folder_id:
            try:
                folder_uuid = uuid.UUID(folder_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid folder_id format"
                )
        
        tasks = await get_user_tasks(
            session=session,
            user_id=current_user_id,
            workspace_id=current_workspace_id,  # Always use workspace from token
            status_filter=status,
            folder_id=folder_uuid,
            priority=priority,
            due_today=due_today,
            include_deleted=include_deleted,
            timezone=timezone  # Pass timezone for My Day calculation
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return [TaskRead.model_validate(task) for task in tasks]


@router.post("/", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task_endpoint(
    task_data: TaskCreate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    B. Create Task (POST /tasks)
    - Automatically grabs workspace_id from JWT token (gatekeeper)
    - Validates that assigned_to_user_id (if provided) belongs to that workspace
    """
    # Use workspace_id from token (gatekeeper)
    workspace_id = current_workspace_id
    
    try:
        new_task = await create_task(
            session=session,
            user_id=current_user_id,
            workspace_id=workspace_id,
            title=task_data.title,
            description=task_data.description,
            status=task_data.status,
            priority=str(task_data.priority.value) if task_data.priority else None,
            folder_id=task_data.folder_id,
            due_at=task_data.due_at,
            snooze_until=task_data.snooze_until,
            assigned_to_user_id=task_data.assigned_to_user_id,
            contact_id=task_data.contact_id,
            position=task_data.position
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return TaskRead.model_validate(new_task)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task_endpoint(
    task_id: str,
    task_update: TaskUpdate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    C. The "Any.do" Quick Update (PATCH /tasks/{id})
    - Use PATCH, not PUT, so mobile app can send only the field that changed
    - Example: just {"status": "done"} or {"due_at": "2024-01-01T00:00:00"}
    - Automatically sets completed_at when status changes to DONE
    """
    task_uuid = uuid.UUID(task_id)
    
    try:
        # Validate: If status is SNOOZED, snooze_until must be provided
        if task_update.status == TaskStatus.SNOOZED and not task_update.snooze_until:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="snooze_until is required when status is SNOOZED"
            )
        
        updated_task = await update_task(
            session=session,
            task_id=task_uuid,
            user_id=current_user_id,
            title=task_update.title,
            description=task_update.description,
            status=task_update.status,
            priority=str(task_update.priority.value) if task_update.priority else None,
            folder_id=task_update.folder_id,
            due_at=task_update.due_at,
            snooze_until=task_update.snooze_until,
            assigned_to_user_id=task_update.assigned_to_user_id,
            contact_id=task_update.contact_id,
            position=task_update.position
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if "not found" in str(e).lower() else status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return TaskRead.model_validate(updated_task)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """Get a single task by ID"""
    task_uuid = uuid.UUID(task_id)
    
    try:
        task = await get_task_by_id(
            session=session,
            task_id=task_uuid,
            user_id=current_user_id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return TaskRead.model_validate(task)


@router.delete("/{task_id}", response_model=TaskRead)
async def delete_task(
    task_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Soft delete a task (sets deleted_at timestamp).
    
    CPM Critique: As a CRM, SMEs will panic if they delete a task containing lead info.
    Soft delete allows recovery and maintains data integrity.
    """
    task_uuid = uuid.UUID(task_id)
    
    try:
        deleted_task = await soft_delete_task(
            session=session,
            task_id=task_uuid,
            user_id=current_user_id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return TaskRead.model_validate(deleted_task)


@router.post("/{task_id}/restore", response_model=TaskRead)
async def restore_task_endpoint(
    task_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Restore a soft-deleted task (clears deleted_at timestamp).
    """
    task_uuid = uuid.UUID(task_id)
    
    try:
        restored_task = await restore_task(
            session=session,
            task_id=task_uuid,
            user_id=current_user_id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return TaskRead.model_validate(restored_task)


@router.post("/normalize-positions", status_code=status.HTTP_200_OK)
async def normalize_positions(
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Normalize task positions to whole numbers to prevent float precision issues.
    
    CPM Critique: If users drag items between the same two tasks 100 times,
    float precision can become an issue. This endpoint normalizes positions
    to whole numbers (1.0, 2.0, 3.0, etc.) to keep the math clean.
    
    Can be called periodically (e.g., via background task) or manually.
    """
    try:
        normalized_count = await normalize_task_positions(
            session=session,
            workspace_id=current_workspace_id,
            user_id=current_user_id
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return {
        "message": f"Normalized {normalized_count} task positions",
        "normalized_count": normalized_count
    }
