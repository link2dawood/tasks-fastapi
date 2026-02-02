from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import Optional, List
from app.users.models import User
import uuid


async def get_user_by_id(
    session: AsyncSession,
    user_id: uuid.UUID
) -> Optional[User]:
    """Get a user by ID"""
    statement = select(User).where(User.id == user_id)
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def get_user_by_email(
    session: AsyncSession,
    email: str
) -> Optional[User]:
    """Get a user by email"""
    statement = select(User).where(User.email == email)
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def get_all_users(
    session: AsyncSession,
    skip: int = 0,
    limit: int = 100
) -> List[User]:
    """Get all users with pagination"""
    statement = select(User).offset(skip).limit(limit)
    result = await session.execute(statement)
    return list(result.scalars().all())


async def update_user(
    session: AsyncSession,
    user_id: uuid.UUID,
    full_name: Optional[str] = None,
    is_active: Optional[bool] = None
) -> User:
    """Update user information"""
    statement = select(User).where(User.id == user_id)
    result = await session.execute(statement)
    user = result.scalar_one_or_none()
    
    if not user:
        raise ValueError("User not found")
    
    if full_name is not None:
        user.full_name = full_name
    if is_active is not None:
        user.is_active = is_active
    
    session.add(user)
    await session.flush()  # Use flush instead of commit (dependency handles commit)
    await session.refresh(user)
    
    return user


async def change_user_password(
    session: AsyncSession,
    user_id: uuid.UUID,
    current_password: str,
    new_password: str
) -> User:
    """
    Change user password.
    Verifies current password before updating to new password.
    """
    from app.core.security import verify_password, get_password_hash
    
    statement = select(User).where(User.id == user_id)
    result = await session.execute(statement)
    user = result.scalar_one_or_none()
    
    if not user:
        raise ValueError("User not found")
    
    # Verify current password
    if not verify_password(current_password, user.password):
        raise ValueError("Current password is incorrect")
    
    # Update to new password
    user.password = get_password_hash(new_password)
    
    session.add(user)
    await session.flush()
    await session.refresh(user)
    
    return user
