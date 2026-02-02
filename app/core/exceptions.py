"""
Global Exception Handlers
Handles common exceptions across the application.
"""
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import SQLAlchemyError


async def integrity_error_handler(request: Request, exc: IntegrityError):
    """
    Handle SQLAlchemy IntegrityErrors (e.g., duplicate email, foreign key violations).
    This prevents orphaned users and ensures data consistency.
    """
    error_message = str(exc.orig) if hasattr(exc, 'orig') else str(exc)
    
    # Check for common integrity errors
    if "unique constraint" in error_message.lower() or "duplicate key" in error_message.lower():
        if "email" in error_message.lower() or "users_email" in error_message.lower():
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "detail": "Email already registered",
                    "error": "duplicate_email"
                }
            )
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": "Duplicate entry violates unique constraint",
                "error": "duplicate_entry"
            }
        )
    
    if "foreign key constraint" in error_message.lower():
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": "Invalid reference: referenced entity does not exist",
                "error": "foreign_key_violation"
            }
        )
    
    # Generic integrity error
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": "Database integrity constraint violation",
            "error": "integrity_error"
        }
    )


async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
    """Handle general SQLAlchemy errors"""
    import logging
    logger = logging.getLogger(__name__)
    error_message = str(exc.orig) if hasattr(exc, 'orig') else str(exc)
    logger.error(f"SQLAlchemy error: {error_message}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": f"Database error occurred: {error_message}",
            "error": "database_error"
        }
    )


async def value_error_handler(request: Request, exc: ValueError):
    """Handle ValueError exceptions"""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": str(exc),
            "error": "validation_error"
        }
    )

