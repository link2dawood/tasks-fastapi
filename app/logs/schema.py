from pydantic import BaseModel
from typing import List
from datetime import datetime


class LogEntry(BaseModel):
    """Log entry response"""
    timestamp: datetime
    level: str
    message: str
    module: str = None
    user_id: str = None
    workspace_id: str = None

    class Config:
        from_attributes = True


class LogFileResponse(BaseModel):
    """Log file response for a specific date"""
    date: str
    logs: List[LogEntry]
    total: int

