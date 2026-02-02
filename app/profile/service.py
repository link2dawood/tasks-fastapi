from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import Optional
from app.users.models import User
from app.users.service import get_user_by_id, update_user
import uuid


async def get_user_profile(
    session: AsyncSession,
    user_id: uuid.UUID
) -> Optional[User]:
    """Get user profile by ID"""
    return await get_user_by_id(session, user_id)


async def update_user_profile(
    session: AsyncSession,
    user_id: uuid.UUID,
    full_name: Optional[str] = None,
    is_active: Optional[bool] = None
) -> User:
    """Update user profile information"""
    return await update_user(
        session=session,
        user_id=user_id,
        full_name=full_name,
        is_active=is_active
    )

