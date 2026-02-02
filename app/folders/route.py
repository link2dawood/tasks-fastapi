from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id, get_current_workspace_id
from app.folders.schema import FolderCreate, FolderUpdate, FolderRead
from app.folders.service import (
    get_folder_by_id,
    get_workspace_folders,
    create_folder,
    update_folder,
    delete_folder
)

router = APIRouter(prefix="/folders", tags=["folders"])


@router.get("/", response_model=List[FolderRead])
async def list_folders(
    include_deleted: bool = Query(False, description="Include soft-deleted folders"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    List all task folders in the current workspace.
    Returns folders like Personal, Work, Leads, etc.
    """
    try:
        folders = await get_workspace_folders(
            session=session,
            workspace_id=current_workspace_id,
            user_id=current_user_id,
            include_deleted=include_deleted
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return [FolderRead.model_validate(folder) for folder in folders]


@router.post("/", response_model=FolderRead, status_code=status.HTTP_201_CREATED)
async def create_folder_endpoint(
    folder_data: FolderCreate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new folder (with color/icon metadata).
    Automatically uses workspace_id from JWT token.
    """
    try:
        new_folder = await create_folder(
            session=session,
            workspace_id=current_workspace_id,
            name=folder_data.name,
            created_by=current_user_id,
            color=folder_data.color,
            icon=folder_data.icon
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return FolderRead.model_validate(new_folder)


@router.get("/{folder_id}", response_model=FolderRead)
async def get_folder(
    folder_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get specific folder details.
    """
    try:
        folder_uuid = uuid.UUID(folder_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid folder ID format"
        )
    
    try:
        folder = await get_folder_by_id(session, folder_uuid, current_user_id)
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )
    
    return FolderRead.model_validate(folder)


@router.patch("/{folder_id}", response_model=FolderRead)
async def update_folder_endpoint(
    folder_id: str,
    folder_update: FolderUpdate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Rename or change folder settings (name, color, icon).
    """
    try:
        folder_uuid = uuid.UUID(folder_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid folder ID format"
        )
    
    try:
        updated_folder = await update_folder(
            session=session,
            folder_id=folder_uuid,
            user_id=current_user_id,
            name=folder_update.name,
            color=folder_update.color,
            icon=folder_update.icon
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return FolderRead.model_validate(updated_folder)


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder_endpoint(
    folder_id: str,
    cascade_delete_tasks: bool = Query(False, description="Also delete all tasks in the folder"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Delete folder (soft delete by default).
    If cascade_delete_tasks=true, also soft-deletes all tasks in the folder.
    """
    try:
        folder_uuid = uuid.UUID(folder_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid folder ID format"
        )
    
    try:
        await delete_folder(
            session=session,
            folder_id=folder_uuid,
            user_id=current_user_id,
            cascade_delete_tasks=cascade_delete_tasks
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return None

