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
    from app.tags.models import Tag


class Task(SQLModel, table=True):
    __tablename__ = "tasks"
    __table_args__ = (
        # Composite foreign keys for tenant-safe references
        # Note: SQLModel doesn't natively support composite FKs, so we enforce at application level
        # Database-level enforcement can be added via raw SQL constraints if needed
        {"comment": "Tasks: tenant-safe references to folders/contacts via composite FK"}
    )

    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", nullable=False)  # CRITICAL: Used in every query
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    
    # Tenant-safe references (composite FKs enforced at application level)
    # Database-level: Ref: (workspace_id, folder_id) > folders.(workspace_id, id)
    folder_id: Optional[uuid.UUID] = Field(default=None, description="Folder this task belongs to (tenant-safe)")
    # Database-level: Ref: (workspace_id, contact_id) > contacts.(workspace_id, id)
    contact_id: Optional[uuid.UUID] = Field(default=None, description="Link task to a contact (tenant-safe)")
    title: str = Field(nullable=False)
    description: Optional[str] = None
    status: TaskStatus = Field(nullable=False, default=TaskStatus.TODO)
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="Task priority level")
    due_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    snooze_until: Optional[datetime] = Field(default=None, description="When to automatically change SNOOZED status back to TODO")
    assigned_to_user_id: Optional[uuid.UUID] = Field(default=None, foreign_key="users.id")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    position: Optional[float] = Field(default=None, description="Position for drag-and-drop ordering (Float)")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    # Additional composite indexes are created via app.core.indexes.create_indexes()
    # - idx_tasks_folder_active: (workspace_id, folder_id)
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
    # Many-to-many relationship with tags
    # Note: link_model is set dynamically to avoid circular imports
    tags: List["Tag"] = Relationship(back_populates="tasks")

