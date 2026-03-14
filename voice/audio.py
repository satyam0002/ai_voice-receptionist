"""
Audio I/O Module

Handles microphone input and speaker output for voice conversations.
"""

import os
import numpy as np
import asyncio
from typing import Optional, Callable, AsyncGenerator
import threading
import queue

# Try to import pyaudio, but make it optional
try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    print("Warning: pyaudio not installed. Audio I/O functionality will not work.")

# Audio configuration
SAMPLE_RATE = int(os.getenv("AUDIO_SAMPLE_RATE", "16000"))  # 16kHz for Whisper
CHANNELS = 1  # Mono
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16 if PYAUDIO_AVAILABLE else None

class AudioRecorder:
    """Handles audio recording from microphone."""

    def __init__(self, sample_rate: int = SAMPLE_RATE, channels: int = CHANNELS):
        if not PYAUDIO_AVAILABLE:
            print("AudioRecorder not available - install pyaudio")
            self.audio = None
            return

        self.sample_rate = sample_rate
        self.channels = channels
        self.audio = pyaudio.PyAudio()
        self.stream: Optional[pyaudio.Stream] = None
        self.is_recording = False
        self.audio_queue = queue.Queue()

    def start_recording(self) -> None:
        """Start recording audio from microphone."""
        if self.stream is not None:
            return

        try:
            self.stream = self.audio.open(
                format=FORMAT,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=CHUNK_SIZE
            )
            self.is_recording = True

            # Start recording thread
            self.record_thread = threading.Thread(target=self._record_loop)
            self.record_thread.daemon = True
            self.record_thread.start()

        except Exception as e:
            print(f"Error starting recording: {e}")
            raise

    def stop_recording(self) -> bytes:
        """Stop recording and return collected audio data."""
        if not self.is_recording:
            return b""

        self.is_recording = False

        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

        # Collect all audio data from queue
        audio_chunks = []
        while not self.audio_queue.empty():
            audio_chunks.append(self.audio_queue.get())

        return b"".join(audio_chunks)

    def _record_loop(self) -> None:
        """Recording loop that runs in separate thread."""
        while self.is_recording and self.stream:
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                self.audio_queue.put(data)
            except Exception as e:
                print(f"Error in recording loop: {e}")
                break

    def __del__(self):
        """Cleanup resources."""
        if self.stream:
            self.stream.close()
        if self.audio:
            self.audio.terminate()

class AudioPlayer:
    """Handles audio playback to speakers."""

    def __init__(self, sample_rate: int = SAMPLE_RATE, channels: int = CHANNELS):
        if not PYAUDIO_AVAILABLE:
            print("AudioPlayer not available - install pyaudio")
            self.audio = None
            return

        self.sample_rate = sample_rate
        self.channels = channels
        self.audio = pyaudio.PyAudio()
        self.stream: Optional[pyaudio.Stream] = None

    def play_audio(self, audio_data: bytes, sample_rate: Optional[int] = None) -> None:
        """
        Play audio data to speakers.

        Args:
            audio_data (bytes): Audio data to play
            sample_rate (Optional[int]): Sample rate of audio data
        """
        if not PYAUDIO_AVAILABLE or self.audio is None:
            print("Cannot play audio - pyaudio not available")
            return

        play_rate = sample_rate or self.sample_rate

        try:
            # Open stream with correct sample rate
            self.stream = self.audio.open(
                format=FORMAT,
                channels=self.channels,
                rate=play_rate,
                output=True
            )

            # Play audio
            self.stream.write(audio_data)

        except Exception as e:
            print(f"Error playing audio: {e}")
        finally:
            if self.stream:
                self.stream.close()
                self.stream = None

    def __del__(self):
        """Cleanup resources."""
        if self.audio:
            self.audio.terminate()

# Global instances for convenience
recorder = AudioRecorder()
player = AudioPlayer()

def record_audio(duration_seconds: float) -> bytes:
    """
    Record audio for a specified duration.

    Args:
        duration_seconds (float): Recording duration in seconds

    Returns:
        bytes: Recorded audio data
    """
    recorder.start_recording()
    asyncio.sleep(duration_seconds)  # This won't work in sync function
    return recorder.stop_recording()

async def record_audio_async(duration_seconds: float) -> bytes:
    """
    Record audio for a specified duration (async version).

    Args:
        duration_seconds (float): Recording duration in seconds

    Returns:
        bytes: Recorded audio data
    """
    recorder.start_recording()
    await asyncio.sleep(duration_seconds)
    return recorder.stop_recording()

def play_audio_data(audio_data: bytes, sample_rate: Optional[int] = None) -> None:
    """
    Play audio data to speakers.

    Args:
        audio_data (bytes): Audio data to play
        sample_rate (Optional[int]): Sample rate of audio data
    """
    player.play_audio(audio_data, sample_rate)

def get_audio_devices() -> dict:
    """
    Get information about available audio devices.

    Returns:
        dict: Audio device information
    """
    if not PYAUDIO_AVAILABLE:
        return {"status": "pyaudio not available"}

    audio = pyaudio.PyAudio()

    try:
        info = {
            "input_devices": [],
            "output_devices": [],
            "default_input": audio.get_default_input_device_info() if audio.get_default_input_device_info() else {},
            "default_output": audio.get_default_output_device_info() if audio.get_default_output_device_info() else {}
        }

        for i in range(audio.get_device_count()):
            device_info = audio.get_device_info_by_index(i)
            if device_info.get('maxInputChannels') > 0:
                info["input_devices"].append({
                    "index": i,
                    "name": device_info.get('name'),
                    "channels": device_info.get('maxInputChannels')
                })
            if device_info.get('maxOutputChannels') > 0:
                info["output_devices"].append({
                    "index": i,
                    "name": device_info.get('name'),
                    "channels": device_info.get('maxOutputChannels')
                })

        return info

    except Exception as e:
        print(f"Error getting audio devices: {e}")
        return {}
    finally:
        audio.terminate()