"""
Auth Utility - The Gatekeeper
This is the most important piece of code you will write.
It acts as a gatekeeper for every single API route.
It extracts the user_id and the workspace_id from the token.
"""
import jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import HTTPException, status
from app.core.config import settings
import uuid

# Use Argon2 for password hashing (2026 recommended standard)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against an Argon2 hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password using Argon2"""
    return pwd_context.hash(password)


def create_access_token(
    data: Dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create a JWT access token.
    The token should contain user_id and workspace_id.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
    
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Dict:
    """
    Decode and verify a JWT token.
    Raises HTTPException if token is invalid or expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


def extract_user_id_from_token(token: str) -> uuid.UUID:
    """
    Extract user_id from JWT token.
    This is the gatekeeper function that extracts user_id from the token.
    """
    payload = decode_token(token)
    user_id_str = payload.get("sub") or payload.get("user_id")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user_id",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user_id format in token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def extract_workspace_id_from_token(token: str) -> uuid.UUID:
    """
    Extract workspace_id from JWT token.
    This is the gatekeeper function that extracts workspace_id from the token.
    """
    payload = decode_token(token)
    workspace_id_str = payload.get("workspace_id")
    if not workspace_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing workspace_id",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return uuid.UUID(workspace_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid workspace_id format in token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def extract_user_and_workspace_from_token(token: str) -> tuple[uuid.UUID, uuid.UUID]:
    """
    Extract both user_id and workspace_id from JWT token.
    This is the main gatekeeper function used by API routes.
    Returns: (user_id, workspace_id)
    """
    payload = decode_token(token)
    
    # Extract user_id
    user_id_str = payload.get("sub") or payload.get("user_id")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user_id",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract workspace_id
    workspace_id_str = payload.get("workspace_id")
    if not workspace_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing workspace_id",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        user_id = uuid.UUID(user_id_str)
        workspace_id = uuid.UUID(workspace_id_str)
        return user_id, workspace_id
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid UUID format in token",
            headers={"WWW-Authenticate": "Bearer"},
        )
