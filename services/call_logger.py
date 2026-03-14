"""
Call Logger Module

Logs every call with transcript to individual files in call_logs/ directory.
"""

import os
import aiofiles
from pathlib import Path
from datetime import datetime

CALL_LOGS_DIR = Path(os.getenv("CALL_LOGS_DIR", "call_logs"))


async def log_call(call_sid: str, transcript: str) -> None:
    """
    Log a call transcript to a file.

    Args:
        call_sid (str): Unique call identifier
        transcript (str): Call transcript
    """
    CALL_LOGS_DIR.mkdir(exist_ok=True)

    log_file = CALL_LOGS_DIR / f"{call_sid}.txt"
    timestamp = datetime.now().isoformat()

    log_entry = f"[{timestamp}] {transcript}\n"

    async with aiofiles.open(log_file, 'a') as f:
        await f.write(log_entry)