"""
Session Manager Module

Manages in-memory conversation sessions for voice calls.
Each session is keyed by call_sid and contains messages and reservation data.
"""

from typing import Dict, List, Any

# In-memory storage for sessions
sessions: Dict[str, Dict[str, Any]] = {}


def get_session(call_sid: str) -> Dict[str, Any]:
    """
    Retrieve the session for a given call_sid.
    If not exists, create a new one.

    Args:
        call_sid (str): Unique call identifier

    Returns:
        Dict[str, Any]: Session data with 'messages' and 'reservation'
    """
    if call_sid not in sessions:
        sessions[call_sid] = {
            "messages": [],
            "reservation": {}
        }
    return sessions[call_sid]


def save_session(call_sid: str, session_data: Dict[str, Any]) -> None:
    """
    Save or update the session data for a call_sid.

    Args:
        call_sid (str): Unique call identifier
        session_data (Dict[str, Any]): Session data to save
    """
    sessions[call_sid] = session_data


def delete_session(call_sid: str) -> None:
    """
    Delete the session for a call_sid after reservation is saved.

    Args:
        call_sid (str): Unique call identifier
    """
    if call_sid in sessions:
        del sessions[call_sid]


def add_message(call_sid: str, role: str, content: str) -> None:
    """
    Add a message to the session's message history.

    Args:
        call_sid (str): Unique call identifier
        role (str): 'user' or 'assistant'
        content (str): Message content
    """
    session = get_session(call_sid)
    session["messages"].append({"role": role, "content": content})


def get_messages(call_sid: str) -> List[Dict[str, str]]:
    """
    Get the message history for a session.

    Args:
        call_sid (str): Unique call identifier

    Returns:
        List[Dict[str, str]]: List of messages
    """
    session = get_session(call_sid)
    return session["messages"]