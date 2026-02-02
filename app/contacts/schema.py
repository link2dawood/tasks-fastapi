from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime
from typing import Optional, List
from app.tasks.schema import TaskRead


class ContactBase(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    company: Optional[str] = None


class ContactCreate(ContactBase):
    """Data needed to create a contact"""
    pass


class ContactUpdate(BaseModel):
    """PATCH model - all fields optional for updates"""
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    company: Optional[str] = None


class ContactRead(ContactBase):
    """Contact response model with all fields"""
    id: UUID
    workspace_id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ContactWithActivities(ContactRead):
    """Contact with associated tasks (Activity Feed)"""
    tasks: List[TaskRead] = []

    class Config:
        from_attributes = True

