"""
Audio Utilities Module

Handles directory creation and path management for structured audio storage.
"""

import os
import time

def get_audio_path(call_sid: str, type_prefix: str) -> str:
    """
    Get a structured path for saving an audio file.
    Creates the directory if it doesn't exist.
    
    Args:
        call_sid (str): The unique call session identifier.
        type_prefix (str): Prefix for the file (e.g., 'input' or 'output').
        
    Returns:
        str: Absolute path to the new audio file.
    """
    # Base audio directory
    base_dir = "audio"
    
    # Call-specific directory
    call_dir = os.path.join(base_dir, call_sid)
    if not os.path.exists(call_dir):
        os.makedirs(call_dir, exist_ok=True)
        
    # Generate timestamped filename to keep all turns
    timestamp = int(time.time())
    filename = f"{type_prefix}_{timestamp}.wav"
    
    return os.path.join(call_dir, filename)
