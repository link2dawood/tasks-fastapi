from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id, get_current_workspace_id, ensure_workspace_access
from app.workspaces.schema import (
    WorkspaceResponse,
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceMemberResponse,
    WorkspaceMemberCreate,
    WorkspaceMemberUpdate,
    WorkspaceWithMembersResponse
)
from app.workspaces.service import (
    get_workspace_by_id,
    get_user_workspaces,
    create_workspace,
    update_workspace,
    delete_workspace,
    get_workspace_members,
    add_workspace_member,
    update_workspace_member,
    delete_workspace_member,
    ensure_workspace_permission
)
from app.core.enums import WorkspaceRole

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

# ============================================
# WORKSPACE CRUD OPERATIONS - DISABLED
# ============================================
# For now, workspaces are not managed via CRUD operations.
# One workspace is automatically created per user during signup.
# These endpoints are commented out but kept for future reference.

# @router.get("/", response_model=List[WorkspaceResponse])
# async def list_workspaces(
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Get all workspaces that the current user is a member of.
#     Returns list of workspaces where the user has active membership.
#     """
#     workspaces = await get_user_workspaces(session, current_user_id)
#     return [
#         WorkspaceResponse(
#             id=str(ws.id),
#             name=ws.name,
#             created_by=str(ws.created_by),
#             created_at=ws.created_at,
#             updated_at=ws.updated_at
#         )
#         for ws in workspaces
#     ]


# @router.get("/{workspace_id}", response_model=WorkspaceWithMembersResponse)
# async def get_workspace(
#     workspace_id: str,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Get a workspace by ID with its members.
#     Requires user to be a member of the workspace.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     
#     # Ensure user has access
#     await ensure_workspace_access(workspace_uuid, current_user_id, session)
#     
#     workspace = await get_workspace_by_id(session, workspace_uuid)
#     if not workspace:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Workspace not found"
#         )
#     
#     members = await get_workspace_members(session, workspace_uuid)
#     
#     return WorkspaceWithMembersResponse(
#         id=str(workspace.id),
#         name=workspace.name,
#         created_by=str(workspace.created_by),
#         created_at=workspace.created_at,
#         updated_at=workspace.updated_at,
#         members=[
#             WorkspaceMemberResponse(
#                 workspace_id=str(m.workspace_id),
#                 user_id=str(m.user_id),
#                 role=m.role,
#                 status=m.status,
#                 joined_at=m.joined_at
#             )
#             for m in members
#         ]
#     )


# @router.post("/", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
# async def create_workspace_endpoint(
#     workspace_data: WorkspaceCreate,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Create a new workspace.
#     The creator is automatically added as the workspace owner.
#     """
#     try:
#         new_workspace = await create_workspace(
#             session=session,
#             name=workspace_data.name,
#             created_by=current_user_id
#         )
#     except Exception as e:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=str(e)
#         )
#     
#     return WorkspaceResponse(
#         id=str(new_workspace.id),
#         name=new_workspace.name,
#         created_by=str(new_workspace.created_by),
#         created_at=new_workspace.created_at,
#         updated_at=new_workspace.updated_at
#     )


# @router.patch("/{workspace_id}", response_model=WorkspaceResponse)
# async def update_workspace_endpoint(
#     workspace_id: str,
#     workspace_update: WorkspaceUpdate,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Update a workspace.
#     Requires user to be owner or admin of the workspace.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     
#     # Ensure user has permission (owner or admin)
#     try:
#         await ensure_workspace_permission(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=current_user_id,
#             required_roles=[WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
#         )
#     except PermissionError as e:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail=str(e)
#         )
#     
#     try:
#         updated_workspace = await update_workspace(
#             session=session,
#             workspace_id=workspace_uuid,
#             name=workspace_update.name
#         )
#     except ValueError as e:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail=str(e)
#         )
#     
#     return WorkspaceResponse(
#         id=str(updated_workspace.id),
#         name=updated_workspace.name,
#         created_by=str(updated_workspace.created_by),
#         created_at=updated_workspace.created_at,
#         updated_at=updated_workspace.updated_at
#     )


# @router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
# async def delete_workspace_endpoint(
#     workspace_id: str,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Delete a workspace.
#     Requires user to be the workspace owner.
#     This will delete the workspace and all associated data.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     
#     # Ensure user is the owner
#     try:
#         await ensure_workspace_permission(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=current_user_id,
#             required_roles=[WorkspaceRole.OWNER]
#         )
#     except PermissionError as e:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail=str(e)
#         )
#     
#     try:
#         await delete_workspace(session, workspace_uuid)
#     except ValueError as e:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail=str(e)
#         )
#     
#     return None


# ============================================
# WORKSPACE MEMBER MANAGEMENT - DISABLED
# ============================================
# For now, workspace member management is disabled.
# One workspace is automatically created per user during signup with the user as owner.
# These endpoints are commented out but kept for future reference.

# @router.post("/{workspace_id}/members", response_model=WorkspaceMemberResponse, status_code=status.HTTP_201_CREATED)
# async def add_member(
#     workspace_id: str,
#     member_data: WorkspaceMemberCreate,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Add a member to a workspace.
#     
#     Validation: Only owner or admin can add members.
#     This prevents unauthorized member additions.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     user_uuid = uuid.UUID(member_data.user_id)
#     
#     # CRITICAL: Ensure user has access AND has required permission (owner/admin)
#     try:
#         await ensure_workspace_permission(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=current_user_id,
#             required_roles=[WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
#         )
#     except PermissionError as e:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail=str(e)
#         )
#     
#     try:
#         workspace_member = await add_workspace_member(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=user_uuid,
#             role=member_data.role,
#             status=member_data.status
#         )
#     except ValueError as e:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=str(e)
#         )
#     
#     return WorkspaceMemberResponse(
#         workspace_id=str(workspace_member.workspace_id),
#         user_id=str(workspace_member.user_id),
#         role=workspace_member.role,
#         status=workspace_member.status,
#         joined_at=workspace_member.joined_at
#     )


# @router.get("/{workspace_id}/members", response_model=List[WorkspaceMemberResponse])
# async def list_members(
#     workspace_id: str,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Get all members of a workspace.
#     Requires user to be a member of the workspace.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     
#     # Ensure user has access
#     await ensure_workspace_access(workspace_uuid, current_user_id, session)
#     
#     members = await get_workspace_members(session, workspace_uuid)
#     return [
#         WorkspaceMemberResponse(
#             workspace_id=str(m.workspace_id),
#             user_id=str(m.user_id),
#             role=m.role,
#             status=m.status,
#             joined_at=m.joined_at
#         )
#         for m in members
#     ]


# @router.patch("/{workspace_id}/members/{user_id}", response_model=WorkspaceMemberResponse)
# async def update_member(
#     workspace_id: str,
#     user_id: str,
#     member_update: WorkspaceMemberUpdate,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Update a workspace member's role or status.
#     Requires user to be owner or admin of the workspace.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     member_user_uuid = uuid.UUID(user_id)
#     
#     # Ensure current user has permission (owner or admin)
#     try:
#         await ensure_workspace_permission(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=current_user_id,
#             required_roles=[WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
#         )
#     except PermissionError as e:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail=str(e)
#         )
#     
#     try:
#         updated_member = await update_workspace_member(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=member_user_uuid,
#             role=member_update.role,
#             status=member_update.status
#         )
#     except ValueError as e:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail=str(e)
#         )
#     
#     return WorkspaceMemberResponse(
#         workspace_id=str(updated_member.workspace_id),
#         user_id=str(updated_member.user_id),
#         role=updated_member.role,
#         status=updated_member.status,
#         joined_at=updated_member.joined_at
#     )


# @router.delete("/{workspace_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
# async def remove_member(
#     workspace_id: str,
#     user_id: str,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Remove a member from a workspace.
#     Requires user to be owner or admin of the workspace.
#     """
#     workspace_uuid = uuid.UUID(workspace_id)
#     member_user_uuid = uuid.UUID(user_id)
#     
#     # Ensure current user has permission (owner or admin)
#     try:
#         await ensure_workspace_permission(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=current_user_id,
#             required_roles=[WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
#         )
#     except PermissionError as e:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail=str(e)
#         )
#     
#     try:
#         await delete_workspace_member(
#             session=session,
#             workspace_id=workspace_uuid,
#             user_id=member_user_uuid
#         )
#     except ValueError as e:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail=str(e)
#         )
#     
#     return None

