from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id
from app.subtasks.schema import SubTaskCreate, SubTaskUpdate, SubTaskRead
from app.subtasks.service import (
    get_subtasks,
    create_subtask,
    toggle_subtask,
    delete_subtask
)
from app.tasks.schema import TaskRead

router = APIRouter(prefix="/tasks", tags=["subtasks"])


@router.get("/{task_id}/subtasks", response_model=List[TaskRead])
async def list_subtasks(
    task_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get all sub-tasks (checklist items) for a parent task.
    """
    try:
        task_uuid = uuid.UUID(task_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task ID format"
        )
    
    try:
        subtasks = await get_subtasks(session, task_uuid, current_user_id)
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
    
    return [TaskRead.model_validate(subtask) for subtask in subtasks]


@router.post("/{task_id}/subtasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_subtask_endpoint(
    task_id: str,
    subtask_data: SubTaskCreate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Add a checklist item to a parent task.
    """
    try:
        task_uuid = uuid.UUID(task_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task ID format"
        )
    
    try:
        new_subtask = await create_subtask(
            session=session,
            parent_task_id=task_uuid,
            title=subtask_data.title,
            user_id=current_user_id,
            description=subtask_data.description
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
    
    return TaskRead.model_validate(new_subtask)


@router.patch("/subtasks/{subtask_id}", response_model=TaskRead)
async def toggle_subtask_endpoint(
    subtask_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Toggle completion of a sub-task.
    If the sub-task is DONE, it becomes TODO. If TODO, it becomes DONE.
    """
    try:
        subtask_uuid = uuid.UUID(subtask_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sub-task ID format"
        )
    
    try:
        updated_subtask = await toggle_subtask(session, subtask_uuid, current_user_id)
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
    
    return TaskRead.model_validate(updated_subtask)


@router.delete("/subtasks/{subtask_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subtask_endpoint(
    subtask_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Remove a checklist item (soft delete).
    """
    try:
        subtask_uuid = uuid.UUID(subtask_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sub-task ID format"
        )
    
    try:
        await delete_subtask(session, subtask_uuid, current_user_id)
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
    
    return None

