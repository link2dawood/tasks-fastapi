from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional
import uuid


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: str = Field(unique=True, index=True, nullable=False)
    full_name: Optional[str] = None
    password: str = Field(nullable=False, description="Argon2 hashed password")
    is_active: bool = Field(default=True)
    email_verified: bool = Field(default=False, description="Whether email has been verified via OTP")
    otp_code: Optional[str] = Field(default=None, description="OTP code for email verification")
    otp_expires_at: Optional[datetime] = Field(default=None, description="OTP expiration timestamp")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})
