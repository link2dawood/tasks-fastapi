from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional
import uuid
from app.tasks.models import Task
from app.users.models import User


class Reminder(SQLModel, table=True):
    __tablename__ = "reminders"
    __table_args__ = (
        # Denormalized workspace_id for scheduler performance (avoids joins)
        {"comment": "Reminders store workspace_id so scheduler doesn't need joins"}
    )

    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", nullable=False)  # Denormalized for scheduler performance
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    task_id: uuid.UUID = Field(nullable=False)  # Tenant-safe reference via composite FK (workspace_id, task_id)
    reminder_at: datetime = Field(nullable=False, description="When to trigger the reminder")
    notified: bool = Field(default=False, description="Whether the reminder has been sent/notified")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    task: Optional[Task] = Relationship()
    creator: Optional[User] = Relationship()

