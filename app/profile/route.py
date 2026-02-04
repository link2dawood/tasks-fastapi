from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id
from app.profile.schema import ProfileResponse, ProfileUpdate
from app.profile.service import get_user_profile, update_user_profile

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/me", response_model=ProfileResponse)
async def get_current_profile(
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get current authenticated user profile.
    Returns full profile information including workspace (automatically created during signup).
    """
    user, workspace = await get_user_profile(session, current_user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Workspace not found for user. This should not happen - workspace is created during signup."
        )
    
    return ProfileResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
        workspace={
            "id": str(workspace.id),
            "name": workspace.name,
            "created_at": workspace.created_at,
            "updated_at": workspace.updated_at
        }
    )


@router.patch("/me", response_model=ProfileResponse)
async def update_current_profile(
    profile_update: ProfileUpdate,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Update current user's profile information.
    Allows updating full_name and is_active status.
    """
    try:
        updated_user = await update_user_profile(
            session=session,
            user_id=current_user_id,
            full_name=profile_update.full_name,
            is_active=profile_update.is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    
    # Get workspace for updated user
    from app.profile.service import get_user_profile
    _, workspace = await get_user_profile(session, current_user_id)
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Workspace not found for user. This should not happen - workspace is created during signup."
        )
    
    return ProfileResponse(
        id=str(updated_user.id),
        email=updated_user.email,
        full_name=updated_user.full_name,
        is_active=updated_user.is_active,
        created_at=updated_user.created_at,
        updated_at=updated_user.updated_at,
        workspace={
            "id": str(workspace.id),
            "name": workspace.name,
            "created_at": workspace.created_at,
            "updated_at": workspace.updated_at
        }
    )

