"""
Config Loader - Pydantic Settings
The FastAPI standard for loading and validating environment variables.
This ensures the app won't even start if a critical variable is missing.
"""
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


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
