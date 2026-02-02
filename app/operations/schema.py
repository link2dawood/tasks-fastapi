from pydantic import BaseModel
from typing import Optional, List


class UserResponse(BaseModel):
    """User response for admin operations"""
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """List of users response"""
    users: List[UserResponse]
    total: int
    skip: int
    limit: int

