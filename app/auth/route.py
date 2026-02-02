from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.core.dependencies import get_current_user_id
from app.auth.schema import (
    UserSignup, 
    UserLogin, 
    TokenResponse,
    ChangePassword,
    ForgotPassword,
    ResetPassword,
    MessageResponse
)
from app.auth.service import (
    create_user_with_workspace,
    authenticate_user,
    get_user_workspace,
    generate_password_reset_token,
    reset_password_with_token
)
from app.users.service import change_user_password
from app.core.security import create_access_token
import uuid

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    user_data: UserSignup,
    session: AsyncSession = Depends(get_session)
):
    """
    CPM Logic - Atomic Signup Flow
    
    User signup endpoint with atomic transaction:
    1. Validate: Check if email exists
    2. Hash: Secure the password
    3. Atomic Creation (single transaction):
       - Create User
       - Create Workspace (named "{Name}'s Team" or "My Workspace")
       - Create WorkspaceMember with role owner
    4. JWT: Return access token with user_id and workspace_id
    
    All operations are atomic - if any step fails, entire transaction rolls back.
    """
    try:
        new_user, new_workspace, workspace_member = await create_user_with_workspace(
            session=session,
            email=user_data.email,
            password=user_data.password,
            full_name=user_data.full_name
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Create JWT token with user_id and workspace_id
    token_data = {
        "sub": str(new_user.id),  # Standard JWT claim for subject (user_id)
        "user_id": str(new_user.id),
        "workspace_id": str(new_workspace.id),
        "email": new_user.email
    }
    access_token = create_access_token(data=token_data)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=str(new_user.id),
        workspace_id=str(new_workspace.id)
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: UserLogin,
    session: AsyncSession = Depends(get_session)
):
    """
    User login endpoint.
    Authenticates user and returns JWT token with user_id and workspace_id.
    """
    user = await authenticate_user(
        session=session,
        email=login_data.email,
        password=login_data.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user's workspace
    workspace = await get_user_workspace(session, user.id)
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No workspace found for user"
        )
    
    # Create JWT token with user_id and workspace_id
    token_data = {
        "sub": str(user.id),  # Standard JWT claim for subject (user_id)
        "user_id": str(user.id),
        "workspace_id": str(workspace.id),
        "email": user.email
    }
    access_token = create_access_token(data=token_data)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=str(user.id),
        workspace_id=str(workspace.id)
    )


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    password_data: ChangePassword,
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Change user password.
    Requires current password for verification.
    """
    try:
        await change_user_password(
            session=session,
            user_id=current_user_id,
            current_password=password_data.current_password,
            new_password=password_data.new_password
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return MessageResponse(message="Password changed successfully")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    forgot_data: ForgotPassword,
    session: AsyncSession = Depends(get_session)
):
    """
    Request password reset.
    Generates a reset token and returns it (in production, this would be sent via email).
    
    Note: For security, this endpoint always returns success even if email doesn't exist.
    In production, you would send the reset token via email.
    """
    reset_token = await generate_password_reset_token(
        session=session,
        email=forgot_data.email
    )
    
    # Always return success message (don't reveal if email exists)
    # In production, send the token via email instead of returning it
    if reset_token:
        # TODO: Send email with reset token in production
        # For now, return token in response (remove in production!)
        return MessageResponse(
            message=f"Password reset token generated. Token: {reset_token} "
                   f"(In production, this would be sent via email)"
        )
    else:
        # Still return success to prevent email enumeration
        return MessageResponse(
            message="If the email exists, a password reset link has been sent."
        )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    reset_data: ResetPassword,
    session: AsyncSession = Depends(get_session)
):
    """
    Reset password using a reset token.
    The token is obtained from the /auth/forgot-password endpoint.
    """
    try:
        await reset_password_with_token(
            session=session,
            token=reset_data.token,
            new_password=reset_data.new_password
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return MessageResponse(message="Password reset successfully")


# NOTE: Workspace switching is disabled for now.
# We only create one workspace automatically when user signs up for the first time.
# This endpoint can be uncommented when multi-workspace support is needed.

# @router.post("/switch-workspace/{workspace_id}", response_model=TokenResponse)
# async def switch_workspace(
#     workspace_id: str,
#     current_user_id: uuid.UUID = Depends(get_current_user_id),
#     session: AsyncSession = Depends(get_session)
# ):
#     """
#     Switch workspace context and get new JWT token.
#     
#     CPM Recommendation: Allows users to switch between multiple workspaces.
#     Returns a new JWT token with updated workspace_id so backend can filter tasks automatically.
#     """
#     from app.core.dependencies import ensure_workspace_access
#     from app.workspaces.service import get_workspace_by_id
#     from app.users.service import get_user_by_id
#     
#     workspace_uuid = uuid.UUID(workspace_id)
#     
#     # Ensure user has access to the workspace
#     await ensure_workspace_access(workspace_uuid, current_user_id, session)
#     
#     # Get user and workspace for token
#     user = await get_user_by_id(session, current_user_id)
#     workspace = await get_workspace_by_id(session, workspace_uuid)
#     
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="User not found"
#         )
#     
#     if not workspace:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Workspace not found"
#         )
#     
#     # Create new JWT token with updated workspace_id
#     token_data = {
#         "sub": str(user.id),
#         "user_id": str(user.id),
#         "workspace_id": str(workspace.id),
#         "email": user.email
#     }
#     access_token = create_access_token(data=token_data)
# 
#     return TokenResponse(
#         access_token=access_token,
#         token_type="bearer",
#         user_id=str(user.id),
#         workspace_id=str(workspace.id)
#     )

