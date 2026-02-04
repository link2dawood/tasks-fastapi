from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from typing import AsyncGenerator

# Import all models to ensure they're registered with SQLModel
from app.users.models import User
from app.workspaces.models import Workspace, WorkspaceMember
from app.folders.models import Folder
from app.tasks.models import Task
from app.reminders.models import Reminder
from app.contacts.models import Contact
from app.tags.models import Tag, TaskTag  # Import tags models to register with SQLModel
from app.core.config import settings


# Convert postgresql:// to postgresql+asyncpg:// for async support
async_database_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# Create async engine
async_engine = create_async_engine(
    async_database_url,
    echo=settings.DB_ECHO,
    future=True
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def init_db():
    """
    Initialize database tables and create indexes.
    
    This function:
    1. Creates all tables defined in SQLModel models
    2. Creates critical indexes for optimal query performance
    """
    # Create tables
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    # Create indexes (after tables are created)
    from app.core.indexes import create_indexes
    await create_indexes(async_engine)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting async database session.
    This enables high-concurrency handling in FastAPI.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
