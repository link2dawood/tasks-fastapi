from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
import uuid
from app.core.enums import TaskStatus, TaskPriority
from app.workspaces.models import Workspace
from app.users.models import User
from app.contacts.models import Contact

if TYPE_CHECKING:
    from app.folders.models import Folder


class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", nullable=False)  # CRITICAL: Used in every query (indexed via composite idx_tasks_folder_active)
    folder_id: Optional[uuid.UUID] = Field(default=None, foreign_key="folders.id", description="Folder this task belongs to")  # Indexed via composite idx_tasks_folder_active
    parent_task_id: Optional[uuid.UUID] = Field(default=None, foreign_key="tasks.id", description="Parent task for sub-tasks")
    title: str = Field(nullable=False)
    description: Optional[str] = None
    status: TaskStatus = Field(nullable=False, default=TaskStatus.TODO)
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="Task priority level")
    due_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    snooze_until: Optional[datetime] = Field(default=None, description="When to automatically change SNOOZED status back to TODO")
    assigned_to_user_id: Optional[uuid.UUID] = Field(default=None, foreign_key="users.id")
    contact_id: Optional[uuid.UUID] = Field(default=None, foreign_key="contacts.id", description="Link task to a contact", index=True)  # For activity feed queries
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    position: Optional[float] = Field(default=None, description="Position for drag-and-drop ordering (Float)")
    deleted_at: Optional[datetime] = Field(default=None, description="Soft delete timestamp (NULL if not deleted)")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    # Additional composite partial indexes (with WHERE clauses) are created via app.core.indexes.create_indexes()
    # - idx_tasks_folder_active: (workspace_id, folder_id) WHERE deleted_at IS NULL (serves both workspace-only and folder queries)
    # - idx_tasks_subtasks: (parent_task_id) WHERE deleted_at IS NULL
    # See app/core/indexes.py for index creation logic
    # Note: PostgreSQL does NOT auto-index foreign keys - all indexes are explicitly created

    # Relationships
    workspace: Optional[Workspace] = Relationship(back_populates="tasks")
    # Note: Relationships to User are commented out due to ambiguous foreign keys
    # (both assigned_to_user_id and created_by reference users.id)
    # If needed, these can be accessed via queries instead of relationships
    # assigned_to: Optional[User] = Relationship()
    # creator: Optional[User] = Relationship()
    contact: Optional[Contact] = Relationship()
    folder: Optional["Folder"] = Relationship()

