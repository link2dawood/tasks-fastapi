from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
import uuid
from app.workspaces.models import Workspace
from app.users.models import User

if TYPE_CHECKING:
    from app.tasks.models import Task


class Folder(SQLModel, table=True):
    __tablename__ = "folders"
    __table_args__ = (
        # Composite primary key: (workspace_id, id) for tenant-safe uniqueness
        # This ensures folder IDs are unique within a workspace, not globally
        {"comment": "Tenant-safe folders: composite PK ensures (workspace_id, id) uniqueness"}
    )

    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", primary_key=True)  # Part of composite PK
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)  # Part of composite PK
    name: str = Field(nullable=False, description="Folder name (e.g., Personal, Work, Leads)")
    color: Optional[str] = Field(default=None, description="Folder color (hex code, e.g., #FF5733)")
    icon: Optional[str] = Field(default=None, description="Folder icon identifier")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    # Relationships
    workspace: Optional[Workspace] = Relationship(back_populates="folders")
    creator: Optional[User] = Relationship()
    tasks: List["Task"] = Relationship(back_populates="folder")

