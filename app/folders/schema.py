from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FolderBase(BaseModel):
    name: str = Field(..., description="Folder name (e.g., Personal, Work, Leads)")
    color: Optional[str] = Field(None, description="Folder color (hex code, e.g., #FF5733)")
    icon: Optional[str] = Field(None, description="Folder icon identifier")


class FolderCreate(FolderBase):
    pass


class FolderUpdate(BaseModel):
    name: Optional[str] = Field(None, description="Folder name")
    color: Optional[str] = Field(None, description="Folder color")
    icon: Optional[str] = Field(None, description="Folder icon")


class FolderRead(FolderBase):
    id: str
    workspace_id: str
    created_by: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True

