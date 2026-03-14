"""
Text-to-Speech Module

Uses pyttsx3 for local text-to-speech synthesis on Windows.
"""

import os
import io
import wave
import uuid
from typing import Optional, Tuple
from .audio_utils import get_audio_path
import pyttsx3

# TTS Configuration
# Note: On Windows this uses SAPI5
TTS_AVAILABLE = True

def text_to_speech(text: str, speaker: Optional[str] = None, call_sid: str = 'default') -> Tuple[bytes, int]:
    """
    Convert text to speech audio synchronously using pyttsx3.
    Output is raw PCM bytes.

    Args:
        text (str): Text to synthesize
        speaker (Optional[str]): Not used for SAPI5 currently
        call_sid (str): Unique call session identifier

    Returns:
        Tuple[bytes, int]: Audio data as raw PCM bytes and sample rate
    """
    output_path = get_audio_path(call_sid, "output")
    
    try:
        engine = pyttsx3.init()
        
        # Configure properties
        engine.setProperty('rate', 150)
        engine.setProperty('volume', 1.0)
        
        # Save to the standard output path
        engine.save_to_file(text, output_path)
        engine.runAndWait()
        
        # Read the WAV file and extract raw PCM
        with wave.open(output_path, 'rb') as wav_file:
            sample_rate = wav_file.getframerate()
            n_channels = wav_file.getnchannels()
            sampwidth = wav_file.getsampwidth()
            frames = wav_file.readframes(wav_file.getnframes())
            
            # The project expects 16-bit PCM bytes.
            # pyttsx3 on Windows usually outputs 22050Hz, Mono, 16-bit.
            return frames, sample_rate

    except Exception as e:
        print(f"Error in pyttsx3 text_to_speech: {e}")
        return b"", 22050

def get_available_models() -> list:
    """
    Get list of available TTS voices.
    """
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        return [v.name for v in voices]
    except:
        return ["Default"]

def get_model_info() -> dict:
    """
    Get information about the current TTS model.
    """
    return {
        "model": "pyttsx3 (SAPI5)",
        "speakers": get_available_models(),
        "languages": ["en"],
        "sample_rate": 22050
    }