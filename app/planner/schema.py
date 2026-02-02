from pydantic import BaseModel
from uuid import UUID
from typing import List
from app.tasks.schema import TaskRead


class PlannerTodayResponse(BaseModel):
    """Response for today's planner view"""
    date: str  # YYYY-MM-DD format
    tasks: List[TaskRead]
    total: int


class PlannerAddTask(BaseModel):
    """Add a task to today's planner"""
    task_id: UUID

