from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date
import uuid

from app.core.database import get_session
from app.core.dependencies import get_current_user_id
from app.logs.schema import LogEntry, LogFileResponse
from app.logs.service import get_logs_for_date

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("", response_model=LogFileResponse)
async def get_logs_file(
    log_date: date = Query(..., description="Date to retrieve logs for (YYYY-MM-DD format)"),
    current_user_id: uuid.UUID = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get log file entries for a specific date.
    Returns all log entries for the specified date.
    Requires authentication.
    """
    logs = await get_logs_for_date(session, log_date)
    
    return LogFileResponse(
        date=log_date.strftime("%Y-%m-%d"),
        logs=[
            LogEntry(
                timestamp=log.get("timestamp"),
                level=log.get("level", "INFO"),
                message=log.get("message", ""),
                module=log.get("module"),
                user_id=log.get("user_id"),
                workspace_id=log.get("workspace_id")
            )
            for log in logs
        ],
        total=len(logs)
    )

