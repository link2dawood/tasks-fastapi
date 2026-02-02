from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id, get_current_workspace_id
from app.planner.schema import PlannerTodayResponse, PlannerAddTask
from app.planner.service import (
    get_today_tasks,
    add_task_to_today,
    remove_task_from_today
)
from app.tasks.schema import TaskRead

router = APIRouter(prefix="/planner", tags=["planner"])


@router.get("/today", response_model=PlannerTodayResponse)
async def get_today_planner(
    timezone: Optional[str] = Header(None, alias="X-Timezone", description="User's timezone (e.g., 'America/New_York')"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    The Any.do "Focus" view. Returns tasks assigned to the current date.
    Uses timezone-aware date calculation.
    """
    from datetime import date
    
    tz = timezone or "UTC"
    
    try:
        tasks = await get_today_tasks(
            session=session,
            workspace_id=current_workspace_id,
            user_id=current_user_id,
            timezone=tz
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    today = date.today()
    
    return PlannerTodayResponse(
        date=today.strftime("%Y-%m-%d"),
        tasks=[TaskRead.model_validate(task) for task in tasks],
        total=len(tasks)
    )


@router.post("/add", response_model=TaskRead)
async def add_task_to_today_endpoint(
    task_data: PlannerAddTask,
    timezone: Optional[str] = Header(None, alias="X-Timezone", description="User's timezone"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Add an existing task to the "Today" view by setting due_at to today.
    """
    tz = timezone or "UTC"
    
    try:
        updated_task = await add_task_to_today(
            session=session,
            task_id=task_data.task_id,
            user_id=current_user_id,
            timezone=tz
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
    
    return TaskRead.model_validate(updated_task)


@router.delete("/{task_id}", response_model=TaskRead)
async def remove_task_from_today_endpoint(
    task_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Remove a task from "Today" view without deleting the task itself.
    Clears the due_at field.
    """
    try:
        task_uuid = uuid.UUID(task_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task ID format"
        )
    
    try:
        updated_task = await remove_task_from_today(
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
    
    return TaskRead.model_validate(updated_task)

