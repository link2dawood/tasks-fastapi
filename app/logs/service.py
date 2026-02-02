from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from datetime import datetime, date
import os
import json


async def get_logs_for_date(
    session: AsyncSession,
    log_date: date
) -> List[dict]:
    """
    Get log file entries for a specific date.
    Reads from log files stored in the logs directory.
    In production, this would query a database table or read from log files.
    """
    # Format date as YYYY-MM-DD for filename
    date_str = log_date.strftime("%Y-%m-%d")
    
    # Log file path (in production, configure this path)
    log_dir = os.getenv("LOG_DIR", "/app/logs")
    log_file = os.path.join(log_dir, f"app-{date_str}.log")
    
    logs = []
    
    # Check if log file exists
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Try to parse JSON log entry
                    try:
                        log_entry = json.loads(line)
                        # Ensure timestamp is datetime
                        if isinstance(log_entry.get("timestamp"), str):
                            log_entry["timestamp"] = datetime.fromisoformat(log_entry["timestamp"])
                        logs.append(log_entry)
                    except json.JSONDecodeError:
                        # If not JSON, try to parse as plain text log
                        # Format: [timestamp] LEVEL: message
                        if ']' in line and ':' in line:
                            parts = line.split(']', 1)
                            if len(parts) == 2:
                                timestamp_str = parts[0].strip('[')
                                rest = parts[1].strip()
                                if ':' in rest:
                                    level, message = rest.split(':', 1)
                                    logs.append({
                                        "timestamp": datetime.fromisoformat(timestamp_str) if 'T' in timestamp_str else datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S"),
                                        "level": level.strip(),
                                        "message": message.strip(),
                                        "module": None,
                                        "user_id": None,
                                        "workspace_id": None
                                    })
        except Exception as e:
            # If file read fails, return empty list
            # In production, log this error
            pass
    
    # Sort by timestamp descending (newest first)
    logs.sort(key=lambda x: x.get("timestamp", datetime.min), reverse=True)
    
    return logs

