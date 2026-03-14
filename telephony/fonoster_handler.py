"""
Fonoster Webhook Handler

Handles incoming call events from Fonoster (or the call simulator).
Translates call events into voice verb responses that Fonoster understands.

Voice Verbs:
  - answer: Pick up the call
  - say: Speak text to the caller (TTS)
  - gather: Listen for caller speech (STT), then send result back via webhook
  - hangup: End the call
"""

import json
import uuid
from typing import Dict, Any, List
from fastapi import Request, HTTPException

from services.session_manager import (
    get_session, save_session, delete_session,
    add_message, get_messages
)
from services.reservation_store import save_reservation
from services.call_logger import log_call
from api.ai_client import chat_with_ollama


# --- Voice Verb Helpers ---

def verb_answer() -> Dict[str, str]:
    """Pick up the call."""
    return {"verb": "answer"}


def verb_say(text: str) -> Dict[str, str]:
    """Speak text to the caller."""
    return {"verb": "say", "text": text}


def verb_gather(timeout: int = 10) -> Dict[str, Any]:
    """Listen for caller speech. Fonoster will send the result back via webhook."""
    return {
        "verb": "gather",
        "source": "speech",
        "timeout": timeout
    }


def verb_hangup() -> Dict[str, str]:
    """End the call."""
    return {"verb": "hangup"}


# --- Webhook Handler ---

async def telephony_webhook(request: Request) -> Dict[str, Any]:
    """
    Main webhook endpoint that Fonoster calls for call events.

    Fonoster sends JSON with:
      - type: "new_call" | "gather_result" | "hangup"
      - call_sid: unique call identifier
      - speech: transcribed text (only for gather_result)

    We respond with a list of voice verbs telling Fonoster what to do next.

    Args:
        request (Request): Incoming HTTP request from Fonoster

    Returns:
        Dict[str, Any]: Response with voice verbs
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    event_type = body.get("type", "")
    call_sid = body.get("call_sid", "")

    if not call_sid:
        raise HTTPException(status_code=400, detail="call_sid is required")

    # Route to the right handler
    if event_type == "new_call":
        return await handle_new_call(call_sid)
    elif event_type == "gather_result":
        speech = body.get("speech", "")
        return await handle_gather_result(call_sid, speech)
    elif event_type == "hangup":
        return await handle_hangup(call_sid)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown event type: {event_type}")


async def handle_new_call(call_sid: str) -> Dict[str, Any]:
    """
    Handle a new incoming call.
    Creates a session and sends a greeting + starts listening.
    """
    # Create session
    session = get_session(call_sid)
    greeting = "Hello! I'd be happy to help you make a reservation. May I have your full name please?"
    add_message(call_sid, "assistant", greeting)
    save_session(call_sid, session)

    # Log
    await log_call(call_sid, f"[CALL STARTED] Assistant: {greeting}")

    return {
        "call_sid": call_sid,
        "verbs": [
            verb_answer(),
            verb_say(greeting),
            verb_gather()
        ]
    }


async def handle_gather_result(call_sid: str, speech: str) -> Dict[str, Any]:
    """
    Handle speech input from the caller.
    Processes through Ollama AI, checks for reservation complete, responds.
    """
    if not speech or not speech.strip():
        # No speech detected — ask again
        return {
            "call_sid": call_sid,
            "verbs": [
                verb_say("I'm sorry, I didn't catch that. Could you please repeat?"),
                verb_gather()
            ]
        }

    # Add user message
    add_message(call_sid, "user", speech)

    # Get AI response
    messages = get_messages(call_sid)
    ai_response = await chat_with_ollama(messages)

    # Check for reservation complete
    reservation_saved = False
    if "RESERVATION_COMPLETE:" in ai_response:
        try:
            json_start = ai_response.find("RESERVATION_COMPLETE:") + len("RESERVATION_COMPLETE:")
            json_str = ai_response[json_start:].strip()
            reservation = json.loads(json_str)

            await save_reservation(reservation, call_sid)
            delete_session(call_sid)
            reservation_saved = True

            # Remove the RESERVATION_COMPLETE part from spoken response
            ai_response = ai_response[:ai_response.find("RESERVATION_COMPLETE:")].strip()
        except (json.JSONDecodeError, Exception) as e:
            print(f"Error parsing reservation JSON: {e}")

    # Add AI response to session (if not completed)
    if not reservation_saved:
        add_message(call_sid, "assistant", ai_response)
        save_session(call_sid, get_session(call_sid))

    # Log
    await log_call(call_sid, f"User: {speech} | Assistant: {ai_response}")

    # Build response verbs
    verbs: List[Dict[str, Any]] = [verb_say(ai_response)]

    if reservation_saved:
        # Reservation done — say goodbye and hang up
        verbs.append(verb_hangup())
    else:
        # Continue conversation — listen for more speech
        verbs.append(verb_gather())

    return {
        "call_sid": call_sid,
        "reservation_saved": reservation_saved,
        "verbs": verbs
    }


async def handle_hangup(call_sid: str) -> Dict[str, Any]:
    """
    Handle call hangup. Clean up the session.
    """
    delete_session(call_sid)
    await log_call(call_sid, "[CALL ENDED]")

    return {
        "call_sid": call_sid,
        "status": "call_ended"
    }
