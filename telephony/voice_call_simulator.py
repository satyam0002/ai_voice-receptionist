"""
Voice Call Simulator

Interactive voice call simulator — speak into your mic and hear
the AI agent respond through your speakers, like a real phone call.

Features:
    - Silence detection: automatically stops recording when you stop talking
    - Uses the STT/TTS API endpoints (audio chunks saved to audio/<call_sid>/)
    - Speaks AI responses through your speakers

Usage:
    python -m telephony.voice_call_simulator

Controls:
    Press ENTER to start speaking. Recording stops automatically
    when silence is detected. Type 'quit' to hang up.
"""

import uuid
import time
import wave
import io
import struct
import httpx
import sys
import numpy as np

# Server config
SERVER_URL = "http://localhost:8000"
WEBHOOK_URL = f"{SERVER_URL}/telephony/webhook"
STT_URL = f"{SERVER_URL}/voice/stt"
TTS_URL = f"{SERVER_URL}/voice/tts"

# Audio config
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 1024

# Silence detection config
SILENCE_THRESHOLD = 500     # Audio level below this = silence (adjust if needed)
SILENCE_DURATION = 2.0      # Seconds of silence before auto-stop
MIN_RECORD_DURATION = 1.0   # Minimum recording time (seconds) before silence detection kicks in


def print_header():
    """Print header for the voice simulator."""
    print()
    print("=" * 55)
    print("  🎙️  VOICE CALL — AI Voice Reservation Agent")
    print("=" * 55)
    print()
    print("  Speak naturally — recording stops when you")
    print("  pause for 2 seconds (silence detection).")
    print()
    print("  Controls:")
    print("    ENTER  = Start speaking")
    print("    'quit' = Hang up the call")
    print()
    print("-" * 55)


def send_webhook(event_type: str, call_sid: str, speech: str = "") -> dict:
    """Send a webhook request to the server."""
    payload = {"type": event_type, "call_sid": call_sid}
    if speech:
        payload["speech"] = speech

    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(WEBHOOK_URL, json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.ConnectError:
        print("\n  ❌ Cannot connect to server. Run: python app.py")
        sys.exit(1)
    except httpx.HTTPStatusError as e:
        print(f"\n  ❌ Server error: {e.response.status_code}")
        sys.exit(1)


def transcribe_via_api(audio_wav_bytes: bytes, call_sid: str = "unknown") -> str:
    """
    Transcribe audio by calling the /voice/stt API endpoint.
    This ensures audio is saved via the standard pipeline.
    """
    try:
        with httpx.Client(timeout=120.0) as client:
            files = {"audio_file": ("recording.wav", audio_wav_bytes, "audio/wav")}
            data = {"call_sid": call_sid}
            response = client.post(STT_URL, files=files, data=data)
            response.raise_for_status()
            result = response.json()
            return result.get("text", "")
    except httpx.ConnectError:
        print("  ❌ Cannot connect to STT API")
        return ""
    except Exception as e:
        print(f"  ❌ STT API error: {e}")
        return ""


def speak_via_api(text: str, call_sid: str):
    """
    Convert text to speech via the /voice/tts API endpoint, then play it.
    This ensures audio is saved via the standard pipeline.
    """
    try:
        import pyaudio
    except ImportError:
        print(f"  📝 Agent: {text}")
        print("  ⚠️  pyaudio not installed — can't play audio")
        return

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(TTS_URL, data={"text": text, "call_sid": call_sid})
            response.raise_for_status()
            data = response.json()

        audio_samples = data.get("audio_data", [])
        sample_rate = data.get("sample_rate", 22050)

        if not audio_samples:
            print("  ⚠️  No audio returned from TTS")
            return

        # Convert int16 list back to bytes
        audio_bytes = struct.pack('<' + 'h' * len(audio_samples), *audio_samples)

        # Play through speakers
        audio = pyaudio.PyAudio()
        try:
            stream = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=sample_rate,
                output=True
            )
            stream.write(audio_bytes)
            stream.close()
        finally:
            audio.terminate()

    except Exception as e:
        print(f"  ⚠️  TTS playback error: {e}")
        # Fallback: use pyttsx3 directly for playback only
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass


def record_with_silence_detection() -> bytes:
    """
    Record audio from mic with automatic silence detection.
    Stops recording after SILENCE_DURATION seconds of silence.
    Returns WAV bytes.
    """
    try:
        import pyaudio
    except ImportError:
        print("  ❌ pyaudio not installed. Run: pip install pyaudio")
        return b""

    audio = pyaudio.PyAudio()
    frames = []
    silence_start = None
    recording_start = time.time()

    try:
        stream = audio.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE
        )

        print("  🔴 Recording... (speak now, stops on silence)")

        while True:
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            frames.append(data)

            # Calculate audio level (RMS)
            audio_data = np.frombuffer(data, dtype=np.int16)
            rms = np.sqrt(np.mean(audio_data.astype(np.float32) ** 2))

            elapsed = time.time() - recording_start

            # Only check silence after minimum recording time
            if elapsed > MIN_RECORD_DURATION:
                if rms < SILENCE_THRESHOLD:
                    # Silence detected
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start >= SILENCE_DURATION:
                        # Enough silence — stop
                        print("  ⏹️  Silence detected, stopped recording.")
                        break
                else:
                    # Sound detected — reset silence timer
                    silence_start = None

            # Safety: max 30 seconds
            if elapsed > 30:
                print("  ⏹️  Max duration reached.")
                break

        stream.stop_stream()
        stream.close()

    except Exception as e:
        print(f"  ❌ Recording error: {e}")
        return b""
    finally:
        audio.terminate()

    if not frames:
        return b""

    # Convert to WAV bytes
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(b"".join(frames))

    return buf.getvalue()


def extract_say_text(response: dict) -> str:
    """Extract the 'say' text from voice verb response."""
    verbs = response.get("verbs", [])
    texts = []
    for verb in verbs:
        if verb.get("verb") == "say":
            texts.append(verb.get("text", ""))
    return " ".join(texts)


def has_hangup(response: dict) -> bool:
    """Check if response contains a hangup verb."""
    verbs = response.get("verbs", [])
    return any(v.get("verb") == "hangup" for v in verbs)


def run_voice_simulator():
    """Run the voice call simulator with silence detection."""
    print_header()

    call_sid = f"voice_{uuid.uuid4().hex[:8]}"
    print(f"  Call ID: {call_sid}")
    print()

    # Step 1: Start the call
    print("  📞 Dialing...")
    response = send_webhook("new_call", call_sid)
    agent_text = extract_say_text(response)

    print(f"\n  🤖 Agent: {agent_text}")
    speak_via_api(agent_text, call_sid)

    # Step 2: Voice conversation loop
    while True:
        print()
        print("  Press ENTER to speak (or type 'quit'):")
        user_input = input("  > ").strip()

        if user_input.lower() in ("hangup", "quit", "exit", "q"):
            print("\n  📴 Hanging up...")
            send_webhook("hangup", call_sid)
            break

        # Record with silence detection
        audio_bytes = record_with_silence_detection()

        if not audio_bytes:
            print("  ⚠️  No audio captured. Try again.")
            continue

        # Transcribe via STT API
        print("  ⏳ Transcribing...")
        user_text = transcribe_via_api(audio_bytes, call_sid=call_sid)

        if not user_text or not user_text.strip():
            print("  ⚠️  No speech detected. Try again.")
            continue

        print(f"  🗣️  You said: {user_text}")

        # Send to AI via webhook
        print("  ⏳ AI is thinking...")
        response = send_webhook("gather_result", call_sid, speech=user_text)
        agent_text = extract_say_text(response)

        print(f"  🤖 Agent: {agent_text}")
        speak_via_api(agent_text, call_sid)

        # Check if done
        if response.get("reservation_saved"):
            print("\n  ✅ Reservation saved!")
            break

        if has_hangup(response):
            break

    # Done
    print()
    print("-" * 55)
    print(f"  Call {call_sid} completed.")
    print(f"  Audio saved:  audio/{call_sid}/")
    print(f"  Call log:     call_logs/{call_sid}.txt")
    print("-" * 55)
    print()


if __name__ == "__main__":
    run_voice_simulator()
