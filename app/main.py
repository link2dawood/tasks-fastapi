from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.core.database import init_db
from app.core.config import settings
from app.core.exceptions import (
    integrity_error_handler,
    sqlalchemy_error_handler,
    value_error_handler
)
from app.auth.route import router as auth_router
from app.profile.route import router as profile_router
from app.operations.route import router as operations_router
from app.logs.route import router as logs_router
from app.users.route import router as users_router
from app.workspaces.route import router as workspaces_router
from app.folders.route import router as folders_router
from app.tasks.route import router as tasks_router
from app.reminders.route import router as reminders_router
from app.planner.route import router as planner_router
from app.contacts.route import router as contacts_router
from app.tags.route import router as tags_router

# Create FastAPI app with Swagger UI enabled (default)
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Multi-tenant CRM Backend with Task Management",
    docs_url="/docs",  # Swagger UI endpoint
    redoc_url="/redoc"  # ReDoc endpoint (alternative to Swagger)
)


def custom_openapi():
    """
    Customize OpenAPI schema to include JWT Bearer authentication.
    This adds the "Authorize" button to Swagger UI.
    FastAPI automatically adds security requirements to endpoints that use Security(),
    but we need to ensure the security scheme is defined in the schema.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Multi-tenant CRM Backend with Task Management. "
                   "Use the 'Authorize' button (🔒) to add your JWT token for authenticated endpoints.",
        routes=app.routes,
        openapi_version="3.1.0",  # OpenAPI 3.1 specification
    )
    
    # Add security scheme for JWT Bearer token
    # FastAPI will automatically add security requirements to endpoints using Security()
    openapi_schema["components"]["securitySchemes"] = {
        "HTTPBearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your JWT token. Get it from /auth/signup or /auth/login endpoints. "
                         "Just paste the token value (Swagger will add 'Bearer ' prefix automatically)."
        }
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


# Override the default OpenAPI schema
app.openapi = custom_openapi

# CORS Middleware - Allow cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

# Global Exception Handlers
app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
app.add_exception_handler(ValueError, value_error_handler)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    await init_db()
    # Start background scheduler for automatic task status updates (e.g., snooze expiration)
    from app.core.scheduler import start_scheduler
    start_scheduler()


@app.on_event("shutdown")
async def shutdown_event():
    """Stop background scheduler on shutdown"""
    from app.core.scheduler import stop_scheduler
    stop_scheduler()

# Include routers
app.include_router(auth_router)  # Authentication endpoints
app.include_router(profile_router)  # Profile management endpoints
app.include_router(operations_router)  # Admin operations endpoints
app.include_router(logs_router)  # Log management endpoints
app.include_router(users_router)  # Users module (kept for backward compatibility)
app.include_router(workspaces_router)  # Workspace management
app.include_router(folders_router)  # Folder/List management
app.include_router(tasks_router)  # Task management
app.include_router(reminders_router)  # Reminders management
app.include_router(planner_router)  # Daily planner/My Day
app.include_router(contacts_router)  # Contact management
app.include_router(tags_router)  # Tag management

@app.get("/")
async def root():
    return {
        "message": "CRM Backend API",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

