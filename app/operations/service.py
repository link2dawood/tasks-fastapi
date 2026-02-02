from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func
from typing import List, Optional
from app.users.models import User
import uuid


async def get_user_by_id_admin(
    session: AsyncSession,
    user_id: uuid.UUID
) -> Optional[User]:
    """Get a user by ID (admin operation)"""
    statement = select(User).where(User.id == user_id)
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def list_all_users_admin(
    session: AsyncSession,
    skip: int = 0,
    limit: int = 100
) -> tuple[List[User], int]:
    """
    List all users with pagination (admin operation).
    Returns (users, total_count)
    """
    # Get total count
    count_statement = select(func.count(User.id))
    count_result = await session.execute(count_statement)
    total = count_result.scalar_one() or 0
    
    # Get users
    statement = select(User).offset(skip).limit(limit)
    result = await session.execute(statement)
    users = list(result.scalars().all())
    
    return users, total

