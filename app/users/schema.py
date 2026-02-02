from pydantic import BaseModel
from typing import Optional


class UserResponse(BaseModel):
    """User response schema (kept for backward compatibility)"""
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """User update schema (kept for backward compatibility)"""
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
