from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID


class TagBase(BaseModel):
    name: str = Field(..., description="Tag name (e.g., 'urgent', 'client', 'follow-up')")
    color: Optional[str] = Field(None, description="Tag color (hex code, e.g., #FF5733)")


class TagCreate(TagBase):
    """Data needed to create a tag"""
    pass


class TagUpdate(BaseModel):
    """PATCH model - all fields optional for updates"""
    name: Optional[str] = Field(None, description="Tag name")
    color: Optional[str] = Field(None, description="Tag color (hex code)")


class TagRead(TagBase):
    """Tag response model"""
    id: UUID
    workspace_id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

