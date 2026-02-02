from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional
from app.core.enums import TaskStatus


class SubTaskCreate(BaseModel):
    """Create a sub-task (checklist item)"""
    title: str
    description: Optional[str] = None


class SubTaskUpdate(BaseModel):
    """Update a sub-task"""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None


class SubTaskRead(BaseModel):
    """Sub-task response model"""
    id: UUID
    parent_task_id: UUID
    title: str
    description: Optional[str] = None
    status: TaskStatus
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

