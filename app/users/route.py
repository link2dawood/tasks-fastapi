# Users module - Keep for backward compatibility
# Note: Profile endpoints moved to /profile
# Note: Admin user management endpoints moved to /operations

from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["users"])

# This module is kept for backward compatibility
# All endpoints have been moved to:
# - /profile - Profile management (GET /profile/me, PATCH /profile/me)
# - /operations - Admin operations (GET /operations/users, GET /operations/users/{id})
