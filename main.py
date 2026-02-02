# This file is kept for backward compatibility
# The main application is now in app/main.py
# Run with: uvicorn app.main:app --reload

from app.main import app

__all__ = ["app"]

