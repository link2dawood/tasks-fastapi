from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional
import uuid
from app.tasks.models import Task
from app.users.models import User


class Reminder(SQLModel, table=True):
    __tablename__ = "reminders"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    task_id: uuid.UUID = Field(foreign_key="tasks.id", nullable=False)  # Indexed via idx_reminders_task
    reminder_at: datetime = Field(nullable=False, description="When to trigger the reminder")
    notified: bool = Field(default=False, description="Whether the reminder has been sent/notified")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None, description="Soft delete timestamp")

    # Relationships
    task: Optional[Task] = Relationship()
    creator: Optional[User] = Relationship()

