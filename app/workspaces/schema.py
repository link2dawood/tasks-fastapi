from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.enums import WorkspaceRole, MemberStatus


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    created_by: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WorkspaceCreate(BaseModel):
    name: str


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None


class WorkspaceMemberResponse(BaseModel):
    workspace_id: str
    user_id: str
    role: WorkspaceRole
    status: MemberStatus
    joined_at: datetime

    class Config:
        from_attributes = True


class WorkspaceMemberCreate(BaseModel):
    user_id: str
    role: WorkspaceRole = WorkspaceRole.MEMBER
    status: MemberStatus = MemberStatus.INVITED


class WorkspaceMemberUpdate(BaseModel):
    role: Optional[WorkspaceRole] = None
    status: Optional[MemberStatus] = None


class WorkspaceWithMembersResponse(WorkspaceResponse):
    members: List[WorkspaceMemberResponse] = []

