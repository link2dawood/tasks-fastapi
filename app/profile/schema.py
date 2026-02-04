from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class WorkspaceInfo(BaseModel):
    """Workspace information included in profile response"""
    id: str
    name: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProfileResponse(BaseModel):
    """Extended profile response with additional fields including workspace"""
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    workspace: WorkspaceInfo  # Workspace automatically created during signup

    class Config:
        from_attributes = True


class ProfileUpdate(BaseModel):
    """Profile update schema"""
    full_name: Optional[str] = Field(None, description="User's full name")
    is_active: Optional[bool] = Field(None, description="User active status")

