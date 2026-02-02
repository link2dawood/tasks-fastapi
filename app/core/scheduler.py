"""
Background scheduler for automatic task status updates.
Handles snooze expiration: automatically changes SNOOZED tasks back to TODO when snooze_until expires.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlmodel import select
from datetime import datetime
from app.tasks.models import Task
from app.core.enums import TaskStatus
import logging

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler()


async def check_expired_snoozes():
    """
    Background task that runs periodically to check for expired snoozes.
    Changes tasks with status SNOOZED and snooze_until < now() back to TODO.
    """
    try:
        # Use the existing async session factory from database module
        from app.core.database import AsyncSessionLocal
        
        async with AsyncSessionLocal() as session:
            # Find all tasks that are SNOOZED and have expired snooze_until
            now = datetime.utcnow()
            statement = select(Task).where(
                Task.status == TaskStatus.SNOOZED,
                Task.snooze_until.isnot(None),
                Task.snooze_until <= now,
                Task.deleted_at.is_(None)  # Don't process deleted tasks
            )
            
            result = await session.execute(statement)
            expired_tasks = result.scalars().all()
            
            if expired_tasks:
                updated_count = 0
                for task in expired_tasks:
                    task.status = TaskStatus.TODO
                    task.snooze_until = None  # Clear snooze_until
                    task.updated_at = datetime.utcnow()
                    session.add(task)
                    updated_count += 1
                
                await session.commit()
                logger.info(f"Auto-updated {updated_count} expired snoozed tasks from SNOOZED to TODO")
            else:
                logger.debug("No expired snoozed tasks found")
                await session.commit()  # Commit even if no tasks to update
        
    except Exception as e:
        logger.error(f"Error checking expired snoozes: {e}", exc_info=True)


def start_scheduler():
    """
    Start the background scheduler.
    Runs check_expired_snoozes every minute to check for expired snoozes.
    """
    if not scheduler.running:
        # Run every minute to check for expired snoozes
        scheduler.add_job(
            check_expired_snoozes,
            trigger=IntervalTrigger(minutes=1),
            id="check_expired_snoozes",
            name="Check for expired snoozed tasks",
            replace_existing=True
        )
        scheduler.start()
        logger.info("Background scheduler started: Checking for expired snoozes every minute")


def stop_scheduler():
    """Stop the background scheduler."""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Background scheduler stopped")

