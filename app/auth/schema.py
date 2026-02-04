from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class UserSignup(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    workspace_id: str


class ChangePassword(BaseModel):
    current_password: str = Field(..., description="Current password for verification")
    new_password: str = Field(..., min_length=8, description="New password (minimum 8 characters)")


class ForgotPassword(BaseModel):
    email: EmailStr = Field(..., description="Email address to send password reset link")


class ResetPassword(BaseModel):
    token: str = Field(..., description="Password reset token from email")
    new_password: str = Field(..., min_length=8, description="New password (minimum 8 characters)")


class MessageResponse(BaseModel):
    message: str


class SendOTPRequest(BaseModel):
    """Request to send OTP for email verification"""
    email: EmailStr = Field(..., description="Email address to send OTP")


class VerifyOTPRequest(BaseModel):
    """Request to verify OTP code"""
    email: EmailStr = Field(..., description="Email address")
    otp_code: str = Field(..., min_length=6, max_length=6, description="6-digit OTP code")


class ResendOTPRequest(BaseModel):
    """Request to resend OTP code"""
    email: EmailStr = Field(..., description="Email address to resend OTP")

