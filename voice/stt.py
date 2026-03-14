"""
Speech-to-Text Module

Uses OpenAI Whisper for local speech recognition.
"""

import io
import os
import shutil
import subprocess
from typing import Optional
from .audio_utils import get_audio_path

import numpy as np

# Try to import whisper, but make it optional
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    print("Warning: openai-whisper not installed. STT functionality will not work.")

# Try to import soundfile for decoding common audio formats (wav, mp3, etc.)
try:
    import soundfile as sf
    SOUND_FILE_AVAILABLE = True
except ImportError:
    SOUND_FILE_AVAILABLE = False
    print("Warning: soundfile not installed. Audio decoding for STT may not work.")

# Try to import librosa for resampling (optional)
try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

# Load model once at module level
MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")  # Options: tiny, base, small, medium, large
whisper_model = None

def load_whisper_model() -> Optional[any]:
    """
    Load the Whisper model if not already loaded.

    Returns:
        whisper.Whisper or None: Loaded Whisper model, or None if not available
    """
    global whisper_model
    if not WHISPER_AVAILABLE:
        print("Whisper not available - install with: pip install openai-whisper")
        return None

    if whisper_model is None:
        print(f"Loading Whisper model: {MODEL_SIZE}")
        # Set device (CPU for now, can be changed to CUDA if GPU available)
        device = "cuda" if hasattr(__import__('torch'), 'cuda') and __import__('torch').cuda.is_available() else "cpu"
        whisper_model = whisper.load_model(MODEL_SIZE, device=device)
        print(f"Whisper model loaded on {device}")
    return whisper_model

def _ffmpeg_convert_to_wav_bytes(audio_data: bytes, sample_rate: int = 16000) -> Optional[bytes]:
    """Convert arbitrary audio bytes (e.g., m4a) to WAV bytes using ffmpeg."""
    ffmpeg_cmd = shutil.which("ffmpeg")
    if not ffmpeg_cmd:
        print("Warning: ffmpeg not found in PATH. Install ffmpeg to decode m4a / other formats.")
        return None

    try:
        proc = subprocess.Popen(
            [
                ffmpeg_cmd,
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                "pipe:0",
                "-ar",
                str(sample_rate),
                "-ac",
                "1",
                "-f",
                "wav",
                "pipe:1",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        out, err = proc.communicate(input=audio_data, timeout=30)
        if proc.returncode != 0:
            print(f"ffmpeg error: {err.decode('utf-8', errors='replace')}")
            return None
        return out

    except Exception as e:
        print(f"Error converting audio via ffmpeg: {e}")
        return None


def _decode_audio_bytes(audio_data: bytes, target_sample_rate: int = 16000) -> Optional[np.ndarray]:
    """Decode raw audio bytes into a float32 numpy array.

    Supports common file formats (wav, mp3, flac, etc.) using soundfile.
    If required, resamples to the target sample rate using librosa.

    Falls back to ffmpeg-based conversion (e.g., for m4a / AAC) if soundfile fails.
    """
    if not SOUND_FILE_AVAILABLE:
        print("Warning: soundfile not available. Cannot decode audio bytes.")
        return None

    def _decode_with_soundfile(data_bytes: bytes) -> Optional[np.ndarray]:
        try:
            with io.BytesIO(data_bytes) as bio:
                data, sr = sf.read(bio, dtype="float32")

            # Convert to mono
            if data.ndim > 1:
                data = np.mean(data, axis=1)

            # Resample if needed
            if sr != target_sample_rate:
                if LIBROSA_AVAILABLE:
                    data = librosa.resample(data, orig_sr=sr, target_sr=target_sample_rate)
                else:
                    print(
                        f"Warning: audio sample rate is {sr} but target is {target_sample_rate}. "
                        "Install librosa to enable resampling."
                    )
            return data

        except Exception as e:
            print(f"soundfile decode failed: {e}")
            return None

    audio_np = _decode_with_soundfile(audio_data)
    if audio_np is not None:
        return audio_np

    # Fallback: try converting via ffmpeg (m4a / aac / other formats)
    wav_bytes = _ffmpeg_convert_to_wav_bytes(audio_data, sample_rate=target_sample_rate)
    if wav_bytes is None:
        return None

    return _decode_with_soundfile(wav_bytes)


async def speech_to_text(audio_data: bytes, sample_rate: int = 16000, call_sid: str = 'unknown') -> str:
    """Convert audio data to text using Whisper."""

    if not WHISPER_AVAILABLE:
        return "Speech-to-text not available - install openai-whisper"

    if not SOUND_FILE_AVAILABLE:
        return "Speech-to-text not available - install soundfile"

    try:
        model = load_whisper_model()
        if model is None:
            return "Failed to load Whisper model"

        # Save incoming audio to a structured path
        input_path = get_audio_path(call_sid, "input") 
        try:
            with open(input_path, "wb") as f:
                f.write(audio_data)
        except Exception as e:
            print(f"Warning: Could not save input audio: {e}")

        audio_np = _decode_audio_bytes(audio_data, target_sample_rate=sample_rate)
        if audio_np is None or len(audio_np) == 0:
            # If ffmpeg is not available, m4a (AAC) / other formats may not decode.
            if not shutil.which("ffmpeg"):
                return "No audio content detected or could not decode audio.\n" \
                       "If you are using m4a/MP4/AAC, install ffmpeg and make it available in PATH."
            return "No audio content detected or could not decode audio."

        # Whisper expects float32 waveform in range [-1, 1]
        result = model.transcribe(audio_np, fp16=False)
        return result.get("text", "").strip()

    except Exception as e:
        print(f"Error in speech_to_text: {e}")
        return ""

def get_supported_languages() -> list:
    """
    Get list of languages supported by Whisper.

    Returns:
        list: List of language codes
    """
    return ["en", "es", "fr", "de", "it", "pt", "ru", "ja", "zh", "ko"]  # Common languages