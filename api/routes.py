"""
Routes Module

Contains FastAPI route handlers for different endpoints.
"""

from fastapi import Form, HTTPException, UploadFile, File
from typing import Dict, Any
import httpx
import json
import struct
from services.session_manager import get_session, save_session, delete_session, add_message, get_messages
from services.reservation_store import save_reservation, get_all_reservations
from services.call_logger import log_call
from .ai_client import chat_with_ollama, OLLAMA_MODEL
from voice.stt import speech_to_text
from voice.tts import text_to_speech
from voice.audio import record_audio_async, play_audio_data


async def start_voice_call(call_sid: str = Form(...)) -> Dict[str, str]:
    """
    Endpoint called when a new call starts.

    Args:
        call_sid (str): Unique call identifier

    Returns:
        Dict[str, str]: Initial message and call_sid
    """
    try:
        # Create session
        session = get_session(call_sid)
        initial_message = "Hello! I'd be happy to help you make a reservation. May I have your full name please?"
        add_message(call_sid, "assistant", initial_message)
        save_session(call_sid, session)

        # Log the call start
        await log_call(call_sid, f"Call started. Assistant: {initial_message}")

        return {"message": initial_message, "call_sid": call_sid}
    except Exception as e:
        print(f"Error in /voice: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


async def handle_speech(call_sid: str = Form(...), speech: str = Form(...)) -> Dict[str, Any]:
    """
    Endpoint called every time the caller says something.

    Args:
        call_sid (str): Unique call identifier
        speech (str): Transcribed speech

    Returns:
        Dict[str, Any]: Response message, call_sid, and reservation_saved flag
    """
    try:
        # Add user message
        add_message(call_sid, "user", speech)

        # Get messages and chat with Ollama
        messages = get_messages(call_sid)
        ai_response = await chat_with_ollama(messages)

        # Check for reservation complete
        reservation_saved = False
        if "RESERVATION_COMPLETE:" in ai_response:
            # Extract JSON
            json_start = ai_response.find("RESERVATION_COMPLETE:") + len("RESERVATION_COMPLETE:")
            json_str = ai_response[json_start:].strip()
            reservation = json.loads(json_str)

            # Save reservation
            await save_reservation(reservation, call_sid)

            # Delete session
            delete_session(call_sid)

            reservation_saved = True

            # Remove the RESERVATION_COMPLETE part from response
            ai_response = ai_response[:ai_response.find("RESERVATION_COMPLETE:")].strip()

        # Add AI response to messages if session still exists
        if not reservation_saved:
            add_message(call_sid, "assistant", ai_response)
            save_session(call_sid, get_session(call_sid))

        # Log the interaction
        await log_call(call_sid, f"User: {speech} | Assistant: {ai_response}")

        return {
            "message": ai_response,
            "call_sid": call_sid,
            "reservation_saved": reservation_saved
        }
    except httpx.ConnectError:
        return {
            "message": "AI service unavailable. Please try again.",
            "call_sid": call_sid,
            "reservation_saved": False,
            "error": True
        }
    except Exception as e:
        print(f"Unexpected error in /handle_speech: {e}")
        return {
            "message": "Something went wrong.",
            "call_sid": call_sid,
            "reservation_saved": False,
            "error": True
        }


async def get_reservations() -> Dict[str, Any]:
    """
    Get all saved reservations.

    Returns:
        Dict[str, Any]: Reservations list and total count
    """
    try:
        reservations = await get_all_reservations()
        return {"reservations": reservations, "total": len(reservations)}
    except Exception as e:
        print(f"Error in /reservations: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


async def health_check() -> Dict[str, str]:
    """
    Check if Ollama is reachable, model is available, and model is running.

    Returns:
        Dict[str, str]: Status info
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Check if Ollama is running and get available models
            response = await client.get("http://localhost:11434/api/tags")
            response.raise_for_status()
            models = response.json().get("models", [])
            model_available = any(model["name"] == OLLAMA_MODEL for model in models)

            # Check if model is running (loaded in memory)
            ps_response = await client.get("http://localhost:11434/api/ps")
            ps_response.raise_for_status()
            running_models = ps_response.json().get("models", [])
            model_running = any(model["name"] == OLLAMA_MODEL for model in running_models)

        status = "healthy" if model_available and model_running else "unhealthy"

        if model_available and model_running:
            return {"status": "healthy", "ollama": "reachable", "model": f"{OLLAMA_MODEL} available and running"}
        elif model_available and not model_running:
            return {"status": "degraded", "ollama": "reachable", "model": f"{OLLAMA_MODEL} available but not running"}
        else:
            return {"status": "unhealthy", "ollama": "reachable", "model": f"{OLLAMA_MODEL} not available"}

    except httpx.ConnectError:
        return {"status": "unhealthy", "ollama": "unreachable", "model": "unknown"}
    except Exception as e:
        print(f"Error in /health: {e}")
        return {"status": "unhealthy", "ollama": "error", "model": "unknown"}


async def speech_to_text_endpoint(audio_file: UploadFile = File(...), call_sid: str = Form("unknown")) -> Dict[str, str]:
    """
    Convert uploaded audio file to text.

    Args:
        audio_file (UploadFile): Audio file to transcribe
        call_sid (str): Call session identifier for audio storage

    Returns:
        Dict[str, str]: Transcribed text
    """
    try:
        # Read audio data
        audio_data = await audio_file.read()

        # Convert to text (pass call_sid so audio is saved to correct folder)
        text = await speech_to_text(audio_data, call_sid=call_sid)

        # Whisper may return an empty string if the audio has no detectable speech
        if not text or not text.strip():
            return {"text": "", "status": "no_speech_detected", "message": "No speech detected in the provided audio."}

        return {"text": text, "status": "success"}

    except Exception as e:
        print(f"Error in STT endpoint: {e}")
        raise HTTPException(status_code=500, detail="Speech-to-text failed")


async def text_to_speech_endpoint(text: str = Form(...), call_sid: str = Form("test_sid")) -> Dict[str, Any]:
    """
    Convert text to speech audio.

    Args:
        text (str): Text to synthesize

    Returns:
        Dict[str, Any]: Audio data and metadata
    """
    try:
        # Convert text to speech
        audio_data, sample_rate = text_to_speech(text, call_sid=call_sid)

        # Convert bytes to list of int16 samples
        audio_samples = list(struct.unpack('<' + 'h' * (len(audio_data) // 2), audio_data))

        return {
            "audio_data": audio_samples,  # List of int16 PCM samples
            "sample_rate": sample_rate,
            "text": text,
            "status": "success"
        }

    except Exception as e:
        print(f"Error in TTS endpoint: {e}")
        raise HTTPException(status_code=500, detail="Text-to-speech failed")


async def voice_conversation(audio_file: UploadFile = File(...), call_sid: str = Form(...)) -> Dict[str, Any]:
    """
    Process a complete voice conversation turn: STT -> AI -> TTS.

    Args:
        audio_file (UploadFile): User's speech audio
        call_sid (str): Call session identifier

    Returns:
        Dict[str, Any]: AI response audio and metadata
    """
    try:
        # Step 1: Speech to Text
        audio_data = await audio_file.read()
        user_text = await speech_to_text(audio_data, call_sid=call_sid)

        if not user_text.strip():
            return {
                "error": "No speech detected",
                "status": "failed"
            }

        # Step 2: Process with AI (reuse existing logic)
        add_message(call_sid, "user", user_text)

        messages = get_messages(call_sid)
        ai_response = await chat_with_ollama(messages)

        # Check for reservation complete
        reservation_saved = False
        if "RESERVATION_COMPLETE:" in ai_response:
            json_start = ai_response.find("RESERVATION_COMPLETE:") + len("RESERVATION_COMPLETE:")
            json_str = ai_response[json_start:].strip()
            reservation = json.loads(json_str)

            await save_reservation(reservation, call_sid)
            delete_session(call_sid)
            reservation_saved = True

            ai_response = ai_response[:ai_response.find("RESERVATION_COMPLETE:")].strip()
        else:
            add_message(call_sid, "assistant", ai_response)
            save_session(call_sid, get_session(call_sid))

        # Step 3: Text to Speech
        audio_response, sample_rate = text_to_speech(ai_response, call_sid=call_sid)

        # Convert bytes to list of int16 samples
        audio_samples = list(struct.unpack('<' + 'h' * (len(audio_response) // 2), audio_response))

        # Log the interaction
        await log_call(call_sid, f"Voice: {user_text} | AI: {ai_response}")

        return {
            "user_text": user_text,
            "ai_text": ai_response,
            "audio_data": audio_samples,  # List of int16 PCM samples
            "sample_rate": sample_rate,
            "call_sid": call_sid,
            "reservation_saved": reservation_saved,
            "status": "success"
        }

    except Exception as e:
        print(f"Error in voice conversation: {e}")
        raise HTTPException(status_code=500, detail="Voice conversation failed")