"""
Dependencies for FastAPI routes.
These act as gatekeepers, extracting user_id and workspace_id from JWT tokens.
"""
from fastapi import Depends, HTTPException, status, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from app.core.database import get_session
from app.core.security import (
    extract_user_id_from_token,
    extract_workspace_id_from_token,
    extract_user_and_workspace_from_token
)
from app.workspaces.models import WorkspaceMember
from app.core.enums import MemberStatus
from typing import Optional
import uuid

# HTTPBearer security scheme for Swagger UI
security_scheme = HTTPBearer(
    bearerFormat="JWT",
    description="Enter your JWT token. Get it from /auth/signup or /auth/login endpoints."
)


def get_token_from_credentials(
    credentials: HTTPAuthorizationCredentials = Security(security_scheme)
) -> str:
    """
    Extract JWT token from HTTPBearer credentials.
    This works with Swagger UI's "Authorize" button.
    """
    return credentials.credentials


def get_token_from_header(
    authorization: Optional[str] = None
) -> str:
    """
    Extract JWT token from Authorization header (fallback for direct API calls).
    Format: "Bearer <token>"
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication scheme",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return token
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user_id(
    token: str = Security(get_token_from_credentials)
) -> uuid.UUID:
    """
    Gatekeeper: Extract user_id from JWT token.
    This is used by API routes to get the authenticated user's ID.
    Works with Swagger UI's "Authorize" button.
    """
    return extract_user_id_from_token(token)


def get_current_workspace_id(
    token: str = Security(get_token_from_credentials)
) -> uuid.UUID:
    """
    Gatekeeper: Extract workspace_id from JWT token.
    This is used by API routes to get the user's workspace ID.
    Works with Swagger UI's "Authorize" button.
    """
    return extract_workspace_id_from_token(token)


def get_current_user_and_workspace(
    token: str = Security(get_token_from_credentials)
) -> tuple[uuid.UUID, uuid.UUID]:
    """
    Gatekeeper: Extract both user_id and workspace_id from JWT token.
    This is the main dependency used by API routes.
    Returns: (user_id, workspace_id)
    Works with Swagger UI's "Authorize" button.
    """
    return extract_user_and_workspace_from_token(token)


async def get_user_workspace_ids(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session)
) -> list[uuid.UUID]:
    """Get all workspace IDs that the user is a member of (active status)"""
    statement = select(WorkspaceMember.workspace_id).where(
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(statement)
    return [row[0] for row in result.all()]


async def ensure_workspace_access(
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session)
) -> bool:
    """Ensure user has access to the workspace. Raises 403 if not."""
    statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == MemberStatus.ACTIVE
    )
    result = await session.execute(statement)
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this workspace"
        )
    return True


async def get_user_workspace_id(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session)
) -> uuid.UUID:
    """
    Get the user's primary workspace ID (first active workspace).
    For now, we assume one workspace per user, but this can be extended.
    """
    workspace_ids = await get_user_workspace_ids(user_id, session)
    if not workspace_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No workspace found for user"
        )
    return workspace_ids[0]
