from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List
import uuid
from app.core.enums import WorkspaceRole, MemberStatus
from app.users.models import User


class Workspace(SQLModel, table=True):
    __tablename__ = "workspaces"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(nullable=False)
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    # Relationships
    creator: Optional["User"] = Relationship()
    members: List["WorkspaceMember"] = Relationship(back_populates="workspace")
    tasks: List["Task"] = Relationship(back_populates="workspace")
    contacts: List["Contact"] = Relationship(back_populates="workspace")
    folders: List["Folder"] = Relationship(back_populates="workspace")
    tags: List["Tag"] = Relationship(back_populates="workspace")


class WorkspaceMember(SQLModel, table=True):
    __tablename__ = "workspace_members"

    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", primary_key=True)  # Composite PK automatically indexed
    user_id: uuid.UUID = Field(foreign_key="users.id", primary_key=True)  # CRITICAL: Additional index created via idx_workspace_members_user_id for login lookups
    role: WorkspaceRole = Field(nullable=False)
    status: MemberStatus = Field(nullable=False, default=MemberStatus.ACTIVE)
    joined_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    workspace: Optional[Workspace] = Relationship(back_populates="members")
    user: Optional[User] = Relationship()

