from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id, get_current_workspace_id
from app.contacts.schema import ContactCreate, ContactUpdate, ContactRead, ContactWithActivities
from app.contacts.service import (
    get_contact_by_id,
    get_workspace_contacts,
    create_contact,
    update_contact,
    soft_delete_contact,
    get_contact_activities
)
from app.tasks.schema import TaskRead

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("/", response_model=List[ContactRead])
async def list_contacts(
    include_deleted: bool = Query(False, description="Include soft-deleted contacts"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    List all contacts in the current workspace.
    CRITICAL: Always scoped to current_workspace_id from JWT token.
    """
    try:
        contacts = await get_workspace_contacts(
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
    
    return [ContactRead.model_validate(contact) for contact in contacts]


@router.post("/", response_model=ContactRead, status_code=status.HTTP_201_CREATED)
async def create_contact_endpoint(
    contact_data: ContactCreate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    current_workspace_id: uuid.UUID = Depends(get_current_workspace_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new contact.
    CRITICAL: Automatically uses workspace_id from JWT token.
    """
    try:
        new_contact = await create_contact(
            session=session,
            workspace_id=current_workspace_id,
            user_id=current_user_id,
            name=contact_data.name,
            email=contact_data.email,
            phone=contact_data.phone,
            company=contact_data.company
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return ContactRead.model_validate(new_contact)


@router.get("/{contact_id}", response_model=ContactRead)
async def get_contact(
    contact_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """Get a single contact by ID"""
    contact_uuid = uuid.UUID(contact_id)
    
    try:
        contact = await get_contact_by_id(
            session=session,
            contact_id=contact_uuid,
            user_id=current_user_id
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found"
        )
    
    return ContactRead.model_validate(contact)


@router.patch("/{contact_id}", response_model=ContactRead)
async def update_contact_endpoint(
    contact_id: str,
    contact_update: ContactUpdate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """Update a contact (PATCH - only update provided fields)"""
    contact_uuid = uuid.UUID(contact_id)
    
    try:
        updated_contact = await update_contact(
            session=session,
            contact_id=contact_uuid,
            user_id=current_user_id,
            name=contact_update.name,
            email=contact_update.email,
            phone=contact_update.phone,
            company=contact_update.company
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if "not found" in str(e).lower() else status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    
    return ContactRead.model_validate(updated_contact)


@router.delete("/{contact_id}", response_model=ContactRead)
async def delete_contact(
    contact_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Soft delete a contact (sets deleted_at timestamp).
    """
    contact_uuid = uuid.UUID(contact_id)
    
    try:
        deleted_contact = await soft_delete_contact(
            session=session,
            contact_id=contact_uuid,
            user_id=current_user_id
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
    
    return ContactRead.model_validate(deleted_contact)


@router.get("/{contact_id}/activities", response_model=ContactWithActivities)
async def get_contact_activities_endpoint(
    contact_id: str,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    The "Activity Feed" View: Get all tasks (activities) associated with a contact.
    
    When opening a Contact, show all Tasks (Completed or Pending) associated with them.
    This provides a complete activity history for the contact.
    """
    contact_uuid = uuid.UUID(contact_id)
    
    try:
        contact = await get_contact_by_id(
            session=session,
            contact_id=contact_uuid,
            user_id=current_user_id
        )
        if not contact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contact not found"
            )
        
        tasks = await get_contact_activities(
            session=session,
            contact_id=contact_uuid,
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
    
    # Build response with contact and tasks
    contact_data = ContactRead.model_validate(contact)
    tasks_data = [TaskRead.model_validate(task) for task in tasks]
    
    return ContactWithActivities(
        **contact_data.model_dump(),
        tasks=tasks_data
    )

