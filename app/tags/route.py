from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id, get_current_workspace_id
from app.tags.schema import TagCreate, TagUpdate, TagRead
from app.tags.service import (
    get_workspace_tags,
    get_tag_by_id,
    create_tag,
    update_tag,
    delete_tag
)

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("/", response_model=List[TagRead])
async def list_tags(
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get all tags in the current workspace.
    Tags are optional labels that can be assigned to tasks.
    """
    try:
        tags = await get_workspace_tags(
            session=session,
            workspace_id=current_workspace_id,
            user_id=current_user_id
        )
        return [
            TagRead(
                id=tag.id,
                workspace_id=tag.workspace_id,
                name=tag.name,
                color=tag.color,
                created_by=tag.created_by,
                created_at=tag.created_at,
                updated_at=tag.updated_at
            )
            for tag in tags
        ]
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


@router.post("/", response_model=TagRead, status_code=status.HTTP_201_CREATED)
async def create_tag_endpoint(
    tag_data: TagCreate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new tag in the current workspace.
    Tag names must be unique within a workspace (case-insensitive).
    """
    try:
        new_tag = await create_tag(
            session=session,
            workspace_id=current_workspace_id,
            user_id=current_user_id,
            name=tag_data.name,
            color=tag_data.color
        )
        return TagRead(
            id=new_tag.id,
            workspace_id=new_tag.workspace_id,
            name=new_tag.name,
            color=new_tag.color,
            created_by=new_tag.created_by,
            created_at=new_tag.created_at,
            updated_at=new_tag.updated_at
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{tag_id}", response_model=TagRead)
async def get_tag(
    tag_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get a specific tag by ID.
    """
    try:
        tag_uuid = uuid.UUID(tag_id)
        tag = await get_tag_by_id(
            session=session,
            tag_id=tag_uuid,
            workspace_id=current_workspace_id,
            user_id=current_user_id
        )
        if not tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tag not found"
            )
        
        return TagRead(
            id=tag.id,
            workspace_id=tag.workspace_id,
            name=tag.name,
            color=tag.color,
            created_by=tag.created_by,
            created_at=tag.created_at,
            updated_at=tag.updated_at
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.patch("/{tag_id}", response_model=TagRead)
async def update_tag_endpoint(
    tag_id: str,
    tag_update: TagUpdate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Update a tag.
    Supports PATCH semantics - only provided fields are updated.
    Tag names must be unique within a workspace (case-insensitive).
    """
    try:
        tag_uuid = uuid.UUID(tag_id)
        updated_tag = await update_tag(
            session=session,
            tag_id=tag_uuid,
            workspace_id=current_workspace_id,
            user_id=current_user_id,
            name=tag_update.name,
            color=tag_update.color
        )
        return TagRead(
            id=updated_tag.id,
            workspace_id=updated_tag.workspace_id,
            name=updated_tag.name,
            color=updated_tag.color,
            created_by=updated_tag.created_by,
            created_at=updated_tag.created_at,
            updated_at=updated_tag.updated_at
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag_endpoint(
    tag_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Delete a tag (hard delete - permanently removes from database).
    """
    try:
        tag_uuid = uuid.UUID(tag_id)
        await delete_tag(
            session=session,
            tag_id=tag_uuid,
            workspace_id=current_workspace_id,
            user_id=current_user_id
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    
    return None

