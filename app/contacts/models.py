from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional
import uuid
from app.workspaces.models import Workspace
from app.users.models import User


class Contact(SQLModel, table=True):
    __tablename__ = "contacts"
    __table_args__ = (
        # Composite primary key: (workspace_id, id) for tenant-safe uniqueness
        # This ensures contact IDs are unique within a workspace, not globally
        {"comment": "Tenant-safe contacts: composite PK ensures (workspace_id, id) uniqueness"}
    )

    workspace_id: uuid.UUID = Field(foreign_key="workspaces.id", primary_key=True)  # Part of composite PK
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)  # Part of composite PK
    name: str = Field(nullable=False, description="Contact full name")
    email: Optional[str] = Field(default=None, description="Contact email address")
    phone: Optional[str] = Field(default=None, description="Contact phone number")
    company: Optional[str] = Field(default=None, description="Company name")
    created_by: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    # Composite indexes are created via app.core.indexes.create_indexes()
    # - idx_contacts_workspace: (workspace_id)
    # See app/core/indexes.py for index creation logic
    # Note: PostgreSQL does NOT auto-index foreign keys - all indexes are explicitly created

    # Relationships
    workspace: Optional[Workspace] = Relationship(back_populates="contacts")
    creator: Optional[User] = Relationship()

