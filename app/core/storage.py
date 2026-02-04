"""
Digital Ocean Spaces Storage Integration
S3-compatible API for storing avatars and media files.
"""
import boto3
from botocore.exceptions import ClientError, BotoCoreError
from typing import Optional, BinaryIO
import uuid
from pathlib import Path
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Initialize S3 client (compatible with Digital Ocean Spaces)
_s3_client: Optional[boto3.client] = None


def get_s3_client():
    """Get or create S3 client for Digital Ocean Spaces"""
    global _s3_client
    
    if _s3_client is None:
        if not all([
            settings.DO_SPACES_ENDPOINT,
            settings.DO_SPACES_KEY,
            settings.DO_SPACES_SECRET,
            settings.DO_SPACES_BUCKET
        ]):
            logger.warning("Digital Ocean Spaces not configured. File uploads will be disabled.")
            return None
        
        _s3_client = boto3.client(
            's3',
            endpoint_url=f'https://{settings.DO_SPACES_ENDPOINT}',
            aws_access_key_id=settings.DO_SPACES_KEY,
            aws_secret_access_key=settings.DO_SPACES_SECRET,
            region_name=settings.DO_SPACES_REGION
        )
    
    return _s3_client


def upload_file(
    file_content: bytes,
    file_name: str,
    folder: str = "uploads",
    content_type: Optional[str] = None,
    make_public: bool = True
) -> Optional[str]:
    """
    Upload a file to Digital Ocean Spaces
    
    Args:
        file_content: File content as bytes
        file_name: Original file name
        folder: Folder path in bucket (e.g., "avatars", "media")
        content_type: MIME type (e.g., "image/jpeg")
        make_public: Whether to make the file publicly accessible
    
    Returns:
        Public URL of the uploaded file, or None if upload failed
    """
    s3_client = get_s3_client()
    if not s3_client:
        logger.error("S3 client not available. Cannot upload file.")
        return None
    
    try:
        # Generate unique file name
        file_ext = Path(file_name).suffix
        unique_name = f"{uuid.uuid4()}{file_ext}"
        key = f"{folder}/{unique_name}"
        
        # Upload file
        extra_args = {}
        if make_public:
            extra_args['ACL'] = 'public-read'
        
        if content_type:
            extra_args['ContentType'] = content_type
        
        s3_client.put_object(
            Bucket=settings.DO_SPACES_BUCKET,
            Key=key,
            Body=file_content,
            **extra_args
        )
        
        # Return public URL
        if settings.DO_SPACES_CDN_URL:
            # Use CDN URL if configured
            return f"{settings.DO_SPACES_CDN_URL}/{key}"
        else:
            # Use direct Spaces URL
            return f"https://{settings.DO_SPACES_BUCKET}.{settings.DO_SPACES_ENDPOINT}/{key}"
    
    except (ClientError, BotoCoreError) as e:
        logger.error(f"Error uploading file to Spaces: {e}")
        return None


def delete_file(file_url: str) -> bool:
    """
    Delete a file from Digital Ocean Spaces
    
    Args:
        file_url: Public URL of the file
    
    Returns:
        True if deletion successful, False otherwise
    """
    s3_client = get_s3_client()
    if not s3_client:
        logger.error("S3 client not available. Cannot delete file.")
        return False
    
    try:
        # Extract key from URL
        if settings.DO_SPACES_CDN_URL and file_url.startswith(settings.DO_SPACES_CDN_URL):
            key = file_url.replace(f"{settings.DO_SPACES_CDN_URL}/", "")
        elif f"{settings.DO_SPACES_BUCKET}.{settings.DO_SPACES_ENDPOINT}" in file_url:
            key = file_url.split(f"{settings.DO_SPACES_BUCKET}.{settings.DO_SPACES_ENDPOINT}/")[-1]
        else:
            logger.error(f"Invalid file URL format: {file_url}")
            return False
        
        s3_client.delete_object(
            Bucket=settings.DO_SPACES_BUCKET,
            Key=key
        )
        return True
    
    except (ClientError, BotoCoreError) as e:
        logger.error(f"Error deleting file from Spaces: {e}")
        return False


def upload_avatar(user_id: str, avatar_content: bytes, content_type: str = "image/jpeg") -> Optional[str]:
    """
    Upload user avatar to Digital Ocean Spaces
    
    Args:
        user_id: User ID (for organization)
        avatar_content: Avatar image content as bytes
        content_type: Image MIME type
    
    Returns:
        Public URL of the uploaded avatar, or None if upload failed
    """
    return upload_file(
        file_content=avatar_content,
        file_name=f"avatar_{user_id}.jpg",
        folder="avatars",
        content_type=content_type,
        make_public=True
    )

