from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id
from app.reminders.schema import ReminderCreate, ReminderRead
from app.reminders.service import (
    create_reminder,
    get_upcoming_reminders,
    delete_reminder
)

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.post("/", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
async def create_reminder_endpoint(
    reminder_data: ReminderCreate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Set a specific timestamp for a task notification.
    """
    try:
        new_reminder = await create_reminder(
            session=session,
            task_id=reminder_data.task_id,
            reminder_at=reminder_data.reminder_at,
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
    
    return ReminderRead.model_validate(new_reminder)


@router.get("/upcoming", response_model=List[ReminderRead])
async def get_upcoming_reminders_endpoint(
    hours_ahead: int = Query(24, ge=1, le=168, description="Hours ahead to look for reminders (default: 24, max: 168)"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get all reminders triggered in the next N hours (default: 24).
    Returns reminders for tasks in the user's workspaces.
    """
    reminders = await get_upcoming_reminders(session, current_user_id, hours_ahead)
    return [ReminderRead.model_validate(reminder) for reminder in reminders]


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder_endpoint(
    reminder_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Cancel a reminder.
    """
    try:
        reminder_uuid = uuid.UUID(reminder_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reminder ID format"
        )
    
    try:
        await delete_reminder(session, reminder_uuid, current_user_id)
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

