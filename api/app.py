"""
AI Voice Reservation Agent - FastAPI Server

Main application for handling voice calls and reservations.
Phase 1: Core API with Ollama integration.
"""

from fastapi import FastAPI
from .routes import (
    start_voice_call, handle_speech, get_reservations, health_check,
    speech_to_text_endpoint, text_to_speech_endpoint, voice_conversation
)
from telephony.fonoster_handler import telephony_webhook

app = FastAPI(title="AI Voice Reservation Agent", version="1.0.0")

# Register routes
app.post("/voice")(start_voice_call)
app.post("/handle_speech")(handle_speech)
app.get("/reservations")(get_reservations)
app.get("/health")(health_check)

# Voice Pipeline routes (Phase 2)
app.post("/voice/stt")(speech_to_text_endpoint)
app.post("/voice/tts")(text_to_speech_endpoint)
app.post("/voice/conversation")(voice_conversation)

# Telephony routes (Phase 3)
app.post("/telephony/webhook")(telephony_webhook)