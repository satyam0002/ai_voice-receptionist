#!/usr/bin/env python3
"""
Test script for TTS endpoint - saves audio response to WAV file for playback.
"""

import struct
import wave
import json
import httpx

def test_tts_endpoint(text: str = "Hello, this is a test of the text to speech system."):
    """
    Test the TTS endpoint and save the audio to a WAV file.
    """
    url = "http://localhost:8000/voice/tts"

    # Send POST request with form data
    # Allow plenty of time for model loading and audio generation
    with httpx.Client(timeout=180.0) as client:
        response = client.post(url, data={"text": text})

    if response.status_code != 200:
        print(f"Error: {response.status_code}")
        print(response.text)
        return

    # Parse JSON response
    data = response.json()
    print(f"Status: {data.get('status')}")
    print(f"Sample Rate: {data.get('sample_rate')}")
    print(f"Text: {data.get('text')}")

    # Get audio data (list of int16 samples)
    audio_samples = data.get('audio_data', [])
    sample_rate = data.get('sample_rate', 22050)

    if not audio_samples:
        print("No audio data received")
        return

    print(f"Audio samples: {len(audio_samples)} samples")

    # Convert list of int16 to bytes
    audio_bytes = struct.pack('<' + 'h' * len(audio_samples), *audio_samples)

    # Save to WAV file
    output_file = "test_tts_output.wav"
    with wave.open(output_file, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_bytes)

    print(f"Audio saved to: {output_file}")
    print("You can now play this WAV file to hear the synthesized speech.")

if __name__ == "__main__":
    test_tts_endpoint()