from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import Optional, List
from datetime import datetime
import uuid
from app.contacts.models import Contact
from app.workspaces.models import WorkspaceMember
from app.tasks.models import Task
from app.core.enums import MemberStatus


async def get_contact_by_id(
    session: AsyncSession,
    contact_id: uuid.UUID,
    user_id: uuid.UUID
) -> Optional[Contact]:
    """
    Get a contact by ID.
    CRITICAL: Validates user has access to contact's workspace.
    """
    statement = select(Contact).where(Contact.id == contact_id)
    result = await session.execute(statement)
    contact = result.scalar_one_or_none()
    
    if not contact:
        return None
    
    # CRITICAL: Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == contact.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this contact")
    
    return contact


async def get_workspace_contacts(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID
) -> List[Contact]:
    """
    Get all contacts in a workspace.
    CRITICAL: Always filters by workspace_id for multi-tenant isolation.
    """
    # Verify workspace access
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
    statement = select(Contact).where(Contact.workspace_id == workspace_id)
    
    # Order by name
    statement = statement.order_by(Contact.name.asc())
    
    result = await session.execute(statement)
    return list(result.scalars().all())


async def create_contact(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    name: str,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    company: Optional[str] = None
) -> Contact:
    """
    Create a new contact.
    CRITICAL: Validates user has access to workspace.
    """
    # Verify workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this workspace")
    
    # Create contact
    new_contact = Contact(
        workspace_id=workspace_id,
        name=name,
        email=email,
        phone=phone,
        company=company,
        created_by=user_id
    )
    
    session.add(new_contact)
    await session.commit()
    await session.refresh(new_contact)
    
    return new_contact


async def update_contact(
    session: AsyncSession,
    contact_id: uuid.UUID,
    user_id: uuid.UUID,
    name: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    company: Optional[str] = None
) -> Contact:
    """
    Update a contact.
    CRITICAL: Validates user has access to contact's workspace.
    """
    # Get contact
    statement = select(Contact).where(Contact.id == contact_id)
    result = await session.execute(statement)
    contact = result.scalar_one_or_none()
    
    if not contact:
        raise ValueError("Contact not found")
    
    # CRITICAL: Validate workspace access
    workspace_member_statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == contact.workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(workspace_member_statement)
    member = result.scalar_one_or_none()
    
    if not member:
        raise PermissionError("Access denied to this contact")
    
    # Update fields (PATCH - only update provided fields)
    if name is not None:
        contact.name = name
    if email is not None:
        contact.email = email
    if phone is not None:
        contact.phone = phone
    if company is not None:
        contact.company = company
    
    contact.updated_at = datetime.utcnow()
    
    session.add(contact)
    await session.flush()
    await session.refresh(contact)
    
    return contact


async def delete_contact(
    session: AsyncSession,
    contact_id: uuid.UUID,
    user_id: uuid.UUID
) -> None:
    """
    Delete a contact (hard delete - permanently removes from database).
    """
    # Get contact
    contact = await get_contact_by_id(session, contact_id, user_id)
    if not contact:
        raise ValueError("Contact not found")
    
    # Hard delete: Permanently remove from database
    await session.delete(contact)
    await session.flush()


async def get_contact_activities(
    session: AsyncSession,
    contact_id: uuid.UUID,
    user_id: uuid.UUID
) -> List[Task]:
    """
    Get all tasks (activities) associated with a contact.
    
    The "Activity Feed" View: When opening a Contact, show all Tasks
    (Completed or Pending) associated with them.
    """
    # Get contact and verify access
    contact = await get_contact_by_id(session, contact_id, user_id)
    if not contact:
        raise ValueError("Contact not found")
    
    # Get all tasks for this contact
    statement = select(Task).where(
        Task.contact_id == contact_id
    ).order_by(Task.created_at.desc())  # Most recent first
    
    result = await session.execute(statement)
    return list(result.scalars().all())

