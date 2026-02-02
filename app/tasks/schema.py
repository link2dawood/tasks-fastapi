from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional, List
from app.core.enums import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    folder_id: Optional[UUID] = None
    due_at: Optional[datetime] = None
    snooze_until: Optional[datetime] = Field(None, description="When to automatically change SNOOZED status back to TODO")
    assigned_to_user_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None
    position: Optional[float] = None


class TaskCreate(TaskBase):
    """Data needed to create a task"""
    pass


class TaskUpdate(BaseModel):
    """PATCH model - all fields optional for quick updates"""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    folder_id: Optional[UUID] = None
    due_at: Optional[datetime] = None
    snooze_until: Optional[datetime] = Field(None, description="When to automatically change SNOOZED status back to TODO. Required when status is SNOOZED.")
    assigned_to_user_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None
    position: Optional[float] = None


class TaskRead(TaskBase):
    """Task response model with all fields"""
    id: UUID
    workspace_id: UUID
    parent_task_id: Optional[UUID] = None
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    snooze_until: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    sub_tasks: Optional[List["TaskRead"]] = None  # For nested sub-tasks

    class Config:
        from_attributes = True


class TaskDetailRead(TaskRead):
    """Full task details including sub-tasks and reminders"""
    sub_tasks: List[TaskRead] = []
    reminders: List["ReminderRead"] = []  # Will be defined in reminders module

