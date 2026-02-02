from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class ReminderCreate(BaseModel):
    """Create a reminder for a task"""
    task_id: UUID
    reminder_at: datetime


class ReminderRead(BaseModel):
    """Reminder response model"""
    id: UUID
    task_id: UUID
    reminder_at: datetime
    notified: bool
    created_by: UUID
    created_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True

