"""
Reservation Store Module

Handles saving and reading reservations from a JSON file.
"""

import os
import json
import aiofiles
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

RESERVATIONS_FILE = Path(os.getenv("RESERVATIONS_FILE", "reservations.json"))


async def save_reservation(reservation: Dict[str, Any], call_sid: str) -> None:
    """
    Save a reservation to the JSON file.

    Args:
        reservation (Dict[str, Any]): Reservation data
        call_sid (str): Unique call identifier
    """
    reservation["call_sid"] = call_sid
    reservation["created_at"] = datetime.now().isoformat()

    # Read existing reservations
    reservations = await get_all_reservations()

    # Append new one
    reservations.append(reservation)

    # Write back
    async with aiofiles.open(RESERVATIONS_FILE, 'w') as f:
        await f.write(json.dumps(reservations, indent=2))


async def get_all_reservations() -> List[Dict[str, Any]]:
    """
    Get all saved reservations.

    Returns:
        List[Dict[str, Any]]: List of reservations
    """
    if not RESERVATIONS_FILE.exists():
        return []

    async with aiofiles.open(RESERVATIONS_FILE, 'r') as f:
        content = await f.read()
        return json.loads(content) if content else []