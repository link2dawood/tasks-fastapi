from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional
import uuid
from app.workspaces.models import Workspace
from app.users.models import User


class Contact(SQLModel, table=True):
    __tablename__ = "contacts"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", nullable=False)  # CRITICAL: Used in every query (indexed via idx_contacts_workspace_active)
    name: str = Field(nullable=False, description="Contact full name")
    email: Optional[str] = Field(default=None, description="Contact email address")
    phone: Optional[str] = Field(default=None, description="Contact phone number")
    company: Optional[str] = Field(default=None, description="Company name")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})
    deleted_at: Optional[datetime] = Field(default=None, description="Soft delete timestamp (NULL if not deleted)")

    # Composite partial indexes are created via app.core.indexes.create_indexes()
    # - idx_contacts_workspace_active: (workspace_id) WHERE deleted_at IS NULL
    # This allows for partial indexes (WHERE clauses) which are more efficient than full indexes
    # See app/core/indexes.py for index creation logic
    # Note: PostgreSQL does NOT auto-index foreign keys - all indexes are explicitly created

    # Relationships
    workspace: Optional[Workspace] = Relationship(back_populates="contacts")
    creator: Optional[User] = Relationship()

