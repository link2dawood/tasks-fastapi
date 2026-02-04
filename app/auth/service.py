from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from sqlalchemy import select as sa_select
from typing import Optional
from datetime import datetime, timedelta
import secrets
from app.users.models import User
from app.workspaces.models import Workspace, WorkspaceMember
from app.core.enums import WorkspaceRole, MemberStatus
from app.core.security import get_password_hash, create_access_token
from app.core.email import email_service
from app.core.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)


async def create_user_with_workspace(
    session: AsyncSession,
    email: str,
    password: str,
    full_name: Optional[str] = None
) -> tuple[User, Workspace, WorkspaceMember]:
    """
    CPM Logic - Atomic Signup Service (Async)
    
    Business logic for user signup in ONE ATOMIC TRANSACTION:
    1. Validate: Check if email exists
    2. Hash: Secure the password
    3. Atomic Creation:
       - Create User
       - Create Workspace (named "{Name}'s Team" or "My Workspace")
       - Create WorkspaceMember with role owner
    4. Return all created entities
    
    Why atomic matters:
    - If any step fails, the entire transaction rolls back
    - Prevents partial user creation (user without workspace)
    - Ensures data consistency
    """
    # 1. Validate: Check if user already exists
    statement = select(User).where(User.email == email)
    result = await session.execute(statement)
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise ValueError("Email already registered")

    # 2. Hash: Secure the password
    hashed_password = get_password_hash(password)
    
    # 3. Atomic Creation: All in one transaction
    # Generate workspace name (default: "My Workspace")
    workspace_name = "My Workspace"
    
    # Create User
    new_user = User(
        email=email,
        full_name=full_name,
        password=hashed_password,
        is_active=True
    )
    session.add(new_user)
    # Flush to get the user ID without committing
    await session.flush()
    
    # Create Workspace
    new_workspace = Workspace(
        name=workspace_name,
        created_by=new_user.id
    )
    session.add(new_workspace)
    # Flush to get the workspace ID without committing
    await session.flush()
    
    # Create WorkspaceMember (Role: Owner)
    workspace_member = WorkspaceMember(
        workspace_id=new_workspace.id,
        user_id=new_user.id,
        role=WorkspaceRole.OWNER,
        status=MemberStatus.ACTIVE
    )
    session.add(workspace_member)
    
    # Flush to ensure all objects have IDs, but don't commit
    # The dependency (get_session) will handle the commit automatically
    # This ensures atomic transaction - if any step fails, everything rolls back
    await session.flush()
    
    # Objects already have their IDs from flush(), ready to return
    # The dependency will commit the entire transaction after the route handler completes

    return new_user, new_workspace, workspace_member


async def authenticate_user(
    session: AsyncSession,
    email: str,
    password: str
) -> Optional[User]:
    """
    Authenticate a user by email and password.
    Returns User if authentication succeeds, None otherwise.
    """
    statement = select(User).where(User.email == email, User.is_active == True)
    result = await session.execute(statement)
    user = result.scalar_one_or_none()
    
    if not user:
        return None
    
    # Verify password
    from app.core.security import verify_password
    if not verify_password(password, user.password):
        return None
    
    return user


async def get_user_workspace(
    session: AsyncSession,
    user_id: uuid.UUID
) -> Optional[Workspace]:
    """
    Get the user's primary workspace.
    """
    statement = select(WorkspaceMember).where(
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(statement)
    member = result.scalar_one_or_none()
    
    if not member:
        return None
    
    statement = select(Workspace).where(Workspace.id == member.workspace_id)
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def generate_password_reset_token(
    session: AsyncSession,
    email: str
) -> Optional[str]:
    """
    Generate a password reset token for the user.
    Returns the token if user exists, None otherwise.
    In production, this token would be sent via email.
    """
    from app.users.service import get_user_by_email
    from app.core.security import create_access_token
    from datetime import timedelta
    
    user = await get_user_by_email(session, email)
    if not user or not user.is_active:
        # Don't reveal if user exists or not (security best practice)
        return None
    
    # Create a short-lived token (15 minutes) for password reset
    token_data = {
        "sub": str(user.id),
        "user_id": str(user.id),
        "email": user.email,
        "type": "password_reset"  # Token type identifier
    }
    reset_token = create_access_token(
        data=token_data,
        expires_delta=timedelta(minutes=15)
    )
    
    return reset_token


async def reset_password_with_token(
    session: AsyncSession,
    token: str,
    new_password: str
) -> User:
    """
    Reset user password using a reset token.
    Verifies the token and updates the password.
    """
    from app.core.security import decode_token, get_password_hash
    from app.users.service import get_user_by_id
    
    # Decode and verify token
    try:
        payload = decode_token(token)
    except Exception:
        raise ValueError("Invalid or expired reset token")
    
    # Verify token type
    if payload.get("type") != "password_reset":
        raise ValueError("Invalid token type")
    
    # Get user ID from token
    user_id_str = payload.get("sub") or payload.get("user_id")
    if not user_id_str:
        raise ValueError("Token missing user_id")
    
    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise ValueError("Invalid user_id in token")
    
    # Get user
    user = await get_user_by_id(session, user_id)
    if not user:
        raise ValueError("User not found")
    
    # Update password
    user.password = get_password_hash(new_password)
    
    session.add(user)
    await session.flush()
    await session.refresh(user)
    
    return user


logger = logging.getLogger(__name__)


async def generate_and_send_otp(
    session: AsyncSession,
    email: str
) -> bool:
    """
    Generate OTP code and send it via email.
    
    Args:
        session: Database session
        email: User email address
    
    Returns:
        True if OTP generated and sent successfully, False otherwise
    """
    from app.users.service import get_user_by_email
    
    # Get user
    user = await get_user_by_email(session, email)
    if not user:
        # Don't reveal if user exists (security best practice)
        return False
    
    # Generate 6-digit OTP
    otp_code = f"{secrets.randbelow(1000000):06d}"
    
    # Set expiration time
    otp_expires_at = datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)
    
    # Save OTP to user
    user.otp_code = otp_code
    user.otp_expires_at = otp_expires_at
    
    session.add(user)
    await session.flush()
    
    # Send OTP via email
    email_sent = await email_service.send_otp_email(
        to_email=user.email,
        otp_code=otp_code,
        user_name=user.full_name
    )
    
    if not email_sent:
        logger.warning(f"Failed to send OTP email to {email}, but OTP was generated")
        # In development, log the OTP for testing
        if settings.DEBUG:
            logger.info(f"DEBUG MODE: OTP for {email} is {otp_code}")
    
    return True


async def verify_otp(
    session: AsyncSession,
    email: str,
    otp_code: str
) -> bool:
    """
    Verify OTP code for email verification.
    
    Args:
        session: Database session
        email: User email address
        otp_code: OTP code to verify
    
    Returns:
        True if OTP is valid and verified, False otherwise
    """
    from app.users.service import get_user_by_email
    
    # Get user
    user = await get_user_by_email(session, email)
    if not user:
        return False
    
    # Check if OTP exists
    if not user.otp_code or not user.otp_expires_at:
        return False
    
    # Check if OTP is expired
    if datetime.utcnow() > user.otp_expires_at:
        return False
    
    # Verify OTP code
    if user.otp_code != otp_code:
        return False
    
    # Mark email as verified and clear OTP
    user.email_verified = True
    user.otp_code = None
    user.otp_expires_at = None
    
    session.add(user)
    await session.flush()
    
    return True


async def resend_otp(
    session: AsyncSession,
    email: str
) -> bool:
    """
    Resend OTP code for email verification.
    
    Args:
        session: Database session
        email: User email address
    
    Returns:
        True if OTP resent successfully, False otherwise
    """
    # Check if user exists
    from app.users.service import get_user_by_email
    user = await get_user_by_email(session, email)
    if not user:
        # Don't reveal if user exists (security best practice)
        return False
    
    # Check if email is already verified
    if user.email_verified:
        return False
    
    # Generate and send new OTP
    return await generate_and_send_otp(session, email)

