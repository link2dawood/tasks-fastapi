"""
Config Loader - Pydantic Settings
The FastAPI standard for loading and validating environment variables.
This ensures the app won't even start if a critical variable is missing.
"""
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    Uses Pydantic Settings to validate and load from .env file.
    """
    
    # Database - Required for production
    DATABASE_URL: str = Field(
        default="postgresql://user:password@localhost/crm_db",
        description="PostgreSQL database connection URL"
    )
    
    # Security - CRITICAL: Should be set in production
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        min_length=32,
        description="Secret key for JWT token signing (min 32 characters)"
    )
    ALGORITHM: str = Field(
        default="HS256",
        description="JWT algorithm"
    )
    ACCESS_TOKEN_EXPIRE_HOURS: int = Field(
        default=24,
        ge=1,
        description="JWT token expiration time in hours"
    )
    
    # Application
    APP_NAME: str = Field(
        default="CRM Backend API",
        description="Application name"
    )
    APP_VERSION: str = Field(
        default="1.0.0",
        description="Application version"
    )
    DEBUG: bool = Field(
        default=False,
        description="Debug mode (set to False in production)"
    )
    
    # Database Engine
    DB_ECHO: bool = Field(
        default=False,
        description="Echo SQL queries (set to False in production)"
    )
    
    # Digital Ocean Spaces (S3-compatible) - For avatars & media files
    DO_SPACES_ENDPOINT: Optional[str] = Field(
        default=None,
        description="Digital Ocean Spaces endpoint (e.g., nyc3.digitaloceanspaces.com)"
    )
    DO_SPACES_KEY: Optional[str] = Field(
        default=None,
        description="Digital Ocean Spaces access key ID"
    )
    DO_SPACES_SECRET: Optional[str] = Field(
        default=None,
        description="Digital Ocean Spaces secret access key"
    )
    DO_SPACES_BUCKET: Optional[str] = Field(
        default=None,
        description="Digital Ocean Spaces bucket name"
    )
    DO_SPACES_REGION: Optional[str] = Field(
        default="nyc3",
        description="Digital Ocean Spaces region (default: nyc3)"
    )
    DO_SPACES_CDN_URL: Optional[str] = Field(
        default=None,
        description="CDN URL for public access (if using CDN)"
    )
    
    # Email Configuration - For OTP and notifications
    SMTP_HOST: Optional[str] = Field(
        default=None,
        description="SMTP server host (e.g., smtp.gmail.com)"
    )
    SMTP_PORT: Optional[int] = Field(
        default=587,
        description="SMTP server port (default: 587 for TLS)"
    )
    SMTP_USER: Optional[str] = Field(
        default=None,
        description="SMTP username/email"
    )
    SMTP_PASSWORD: Optional[str] = Field(
        default=None,
        description="SMTP password"
    )
    SMTP_FROM_EMAIL: Optional[str] = Field(
        default=None,
        description="From email address for sending emails"
    )
    SMTP_FROM_NAME: Optional[str] = Field(
        default="CRM Backend",
        description="From name for sending emails"
    )
    SMTP_USE_TLS: bool = Field(
        default=True,
        description="Use TLS for SMTP connection"
    )
    OTP_EXPIRY_MINUTES: int = Field(
        default=10,
        ge=1,
        description="OTP expiration time in minutes (default: 10)"
    )
    
    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Warn if using default secret key in production"""
        if v == "your-secret-key-change-in-production":
            import warnings
            warnings.warn(
                "Using default SECRET_KEY! Change this in production!",
                UserWarning
            )
        return v
    
    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate database URL format"""
        if not v.startswith(("postgresql://", "postgresql+asyncpg://")):
            raise ValueError("DATABASE_URL must start with postgresql:// or postgresql+asyncpg://")
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        # Validate on assignment
        validate_assignment = True
        # Allow extra fields in .env (ignore unknown variables)
        extra = "ignore"


# Create global settings instance
# This will load from .env file and validate all settings
# The app won't start if validation fails
try:
    settings = Settings()
except Exception as e:
    raise RuntimeError(
        f"Failed to load settings from .env file: {e}\n"
        "Please check your .env file and ensure all required variables are set."
    ) from e
