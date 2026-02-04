from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
import uuid
from app.workspaces.models import Workspace
from app.users.models import User

if TYPE_CHECKING:
    from app.tasks.models import Task


class Tag(SQLModel, table=True):
    __tablename__ = "tags"
    __table_args__ = (
        # Composite primary key: (workspace_id, id) for tenant-safe uniqueness
        # This ensures tag IDs are unique within a workspace, not globally
        {"comment": "Tenant-safe tags: composite PK ensures (workspace_id, id) uniqueness"}
    )

    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", primary_key=True)  # Part of composite PK
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)  # Part of composite PK
    name: str = Field(nullable=False, description="Tag name (e.g., 'urgent', 'client', 'follow-up')")
    color: Optional[str] = Field(default=None, description="Tag color (hex code, e.g., #FF5733)")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    # Relationships
    workspace: Optional[Workspace] = Relationship(back_populates="tags")
    creator: Optional[User] = Relationship()
    # Many-to-many relationship with tasks
    # Note: link_model is set dynamically to avoid circular imports
    tasks: List["Task"] = Relationship(back_populates="tags")


class TaskTag(SQLModel, table=True):
    """
    Junction table for many-to-many relationship between tasks and tags.
    Composite primary key ensures one tag can only be assigned once per task.
    """
    __tablename__ = "task_tags"
    __table_args__ = (
        {"comment": "Junction table for tasks and tags many-to-many relationship"}
    )

    task_id: uuid.UUID = Field(foreign_key="tasks.id", primary_key=True)
    tag_workspace_id: uuid.UUID = Field(primary_key=True)  # Part of composite FK to tags
    tag_id: uuid.UUID = Field(primary_key=True)  # Part of composite FK to tags
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Note: Composite foreign key (tag_workspace_id, tag_id) -> tags.(workspace_id, id)
    # Enforced at application level for tenant safety

