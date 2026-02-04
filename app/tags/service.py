from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List, Optional
import uuid
from app.tags.models import Tag
from app.workspaces.models import WorkspaceMember
from app.core.enums import MemberStatus


async def get_workspace_tags(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> List[Tag]:
    """
    Get all tags in a workspace.
    CRITICAL: Validates user has access to workspace.
    """
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    # Build query
    statement = select(Tag).where(Tag.workspace_id == workspace_id)
    
    # Order by name
    statement = statement.order_by(Tag.name.asc())
    
    result = await session.execute(statement)
    return list(result.scalars().all())


async def get_tag_by_id(
    session: AsyncSession,
    tag_id: uuid.UUID,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> Optional[Tag]:
    """
    Get a tag by ID.
    CRITICAL: Validates user has access to workspace and tag belongs to workspace.
    """
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    # Get tag (using composite key)
    statement = select(Tag).where(
        Tag.id == tag_id,
        Tag.workspace_id == workspace_id
    )
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def create_tag(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    name: str,
    color: Optional[str] = None
) -> Tag:
    """
    Create a new tag in a workspace.
    CRITICAL: Validates user has access to workspace.
    """
    # Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    # Check if tag name already exists in workspace (case-insensitive)
    existing_tag_statement = select(Tag).where(
        Tag.workspace_id == workspace_id,
        Tag.name.ilike(name)  # Case-insensitive comparison
    )
    result = await session.execute(existing_tag_statement)
    existing_tag = result.scalar_one_or_none()
    if existing_tag:
        raise ValueError(f"Tag with name '{name}' already exists in this workspace")
    
    # Create tag
    new_tag = Tag(
        workspace_id=workspace_id,
        name=name,
        color=color,
        created_by=user_id
    )
    session.add(new_tag)
    await session.flush()
    await session.refresh(new_tag)
    
    return new_tag


async def update_tag(
    session: AsyncSession,
    tag_id: uuid.UUID,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    name: Optional[str] = None,
    color: Optional[str] = None
) -> Tag:
    """
    Update a tag.
    CRITICAL: Validates user has access to workspace and tag belongs to workspace.
    """
    # Get tag
    tag = await get_tag_by_id(session, tag_id, workspace_id, user_id)
    if not tag:
        raise ValueError("Tag not found")
    
    # Update fields (PATCH - only update provided fields)
    if name is not None:
        # Check if new name conflicts with existing tag (case-insensitive)
        if name.lower() != tag.name.lower():
            existing_tag_statement = select(Tag).where(
                Tag.workspace_id == workspace_id,
                Tag.id != tag_id,  # Exclude current tag
                Tag.name.ilike(name)  # Case-insensitive comparison
            )
            result = await session.execute(existing_tag_statement)
            existing_tag = result.scalar_one_or_none()
            if existing_tag:
                raise ValueError(f"Tag with name '{name}' already exists in this workspace")
        tag.name = name
    
    if color is not None:
        tag.color = color
    
    from datetime import datetime
    tag.updated_at = datetime.utcnow()
    
    session.add(tag)
    await session.flush()
    await session.refresh(tag)
    
    return tag


async def delete_tag(
    session: AsyncSession,
    tag_id: uuid.UUID,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> None:
    """
    Delete a tag (hard delete - permanently removes from database).
    CRITICAL: Validates user has access to workspace and tag belongs to workspace.
    """
    tag = await get_tag_by_id(session, tag_id, workspace_id, user_id)
    if not tag:
        raise ValueError("Tag not found")
    
    # Hard delete: Permanently remove from database
    await session.delete(tag)
    await session.flush()

