# AI Voice Reservation Agent

This is an AI-powered voice agent that answers incoming phone calls and handles reservations automatically. It runs entirely on your local machine using FastAPI, Ollama (for AI), and other local tools.

## Project Overview

- **Framework**: FastAPI + Uvicorn (async)
- **AI Brain**: Ollama with llama3.2:3b model
- **Storage**: JSON file for reservations
- **Current Phase**: Phase 1 - Core API (FastAPI server with Ollama conversation, no voice or phone yet)

## Configuration

The application uses environment variables for configuration. Copy the example file and modify as needed:

```bash
cp .env.example .env
```

### Environment Variables

- `OLLAMA_URL`: Ollama API endpoint (default: http://localhost:11434/api/chat)
- `OLLAMA_MODEL`: AI model to use (default: llama3:8b)
- `HOST`: Server host (default: 0.0.0.0)
- `PORT`: Server port (default: 8000)
- `RESERVATIONS_FILE`: Path to reservations JSON file (default: reservations.json)
- `CALL_LOGS_DIR`: Directory for call logs (default: call_logs)
- `WHISPER_MODEL`: Whisper model size (default: base) - options: tiny, base, small, medium, large
- `TTS_MODEL`: Coqui TTS model (default: tts_models/en/ljspeech/tacotron2-DDC_ph)
- `AUDIO_SAMPLE_RATE`: Audio sample rate (default: 16000)
- `DEBUG`: Enable debug mode (default: true)

## Setup Instructions

1. **Install Ollama** (if not already installed):
   - Download from https://ollama.ai/
   - Pull the llama3.2:3b model: `ollama pull llama3.2:3b`

2. **Start Ollama**:
   - Run `ollama serve` in a terminal (it should be running at http://localhost:11434)

3. **Activate Virtual Environment**:
   ```
   venv\Scripts\activate  # On Windows
   ```

4. **Install Dependencies**:
   ```
   pip install -r requirements.txt
   ```

## How to Start the Application

1. **Ensure Ollama is running** with the llama3:8b model.

2. **Run the FastAPI server**:
   ```
   python app.py
   ```
   Or alternatively:
   ```
   uvicorn app:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Access the API**:
   - Open http://localhost:8000/docs in your browser for the interactive API documentation
   - Use the `/health` endpoint to check if Ollama is reachable

## Testing the API

- **POST /voice**: Start a new call session
- **POST /handle_speech**: Handle speech input (simulate conversation)
- **GET /reservations**: View saved reservations
- **GET /health**: Check system status - verifies Ollama is running, model is downloaded, AND model is loaded in memory
- **POST /voice/stt**: Convert audio file to text (Phase 2)
- **POST /voice/tts**: Convert text to speech (Phase 2)
- **POST /voice/conversation**: Full voice conversation turn (Phase 2)

## Development Phases

- **Phase 1** (Current): Core API with FastAPI and Ollama
- **Phase 2**: Add voice pipeline (Whisper STT + Coqui TTS)
- **Phase 3**: Add telephony (Fonoster + ngrok)
- **Phase 4**: Real phone integration (Telnyx)

## Project Structure

```
voice-agent/
  app.py                          # Main entry point
  api/
    app.py                        # FastAPI app configuration
    routes.py                     # API endpoint handlers
    ai_client.py                  # Ollama AI client
  services/
    session_manager.py            # In-memory session storage
    reservation_store.py          # JSON reservation storage
    call_logger.py                # Call logging
  voice/                          # Voice processing (Phase 2)
    stt.py                        # Speech-to-text with Whisper
    tts.py                        # Text-to-speech with Coqui TTS
    audio.py                      # Audio I/O handling
  requirements.txt                # Python dependencies
  reservations.json               # Saved reservations
  call_logs/                      # Call transcripts
  audio/                          # Audio files (for future phases)
```

## Optional Voice Dependencies (Phase 2)

For full voice functionality, install these optional packages:

```bash
# Speech-to-text
pip install openai-whisper

# Text-to-speech
pip install coqui-tts

# Audio I/O (requires system dependencies)
pip install pyaudio
```

The system works without these - voice endpoints will return appropriate messages when dependencies are missing.

## Notes

- All code uses async/await for I/O operations
- Sessions are stored in-memory (Python dict)
- Reservations are saved to a JSON file
- Keep Ollama running in the background for the AI to work