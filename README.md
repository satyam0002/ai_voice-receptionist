# AI Voice Reservation Agent

An AI-powered voice agent that answers incoming phone calls and handles restaurant reservations automatically. Runs entirely on your local machine — no cloud APIs required for Phases 1 & 2.

## Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| Phase 1 | ✅ Complete | Core API — FastAPI + Ollama conversation |
| Phase 2 | ✅ Complete | Voice Pipeline — Whisper STT + pyttsx3 TTS |
| Phase 3 | ✅ Complete | Telephony — Webhook handler + Call simulator |
| Phase 4 | 🔜 Planned | Real Phone Calls — Telnyx SIP |

---

## Tech Stack

- **Framework**: FastAPI + Uvicorn (async)
- **AI Brain**: Ollama with `llama3.2:3b` (runs locally)
- **STT**: OpenAI Whisper (local transcription)
- **TTS**: pyttsx3 / Windows SAPI5 (local synthesis)
- **Telephony**: Fonoster webhooks + call simulator
- **Storage**: JSON file for reservations, per-call text logs
- **Audio**: Structured per-call WAV storage in `audio/<call_sid>/`

---

## Setup

### 1. Prerequisites

- **Python 3.10+**
- **Ollama** — [download here](https://ollama.ai/), then pull the model:
  ```bash
  ollama pull llama3.2:3b
  ```

### 2. Clone & Configure

```bash
# Copy the example env file and edit as needed
cp .env.example .env
```

#### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.2:3b` | AI model to use |
| `HOST` | `0.0.0.0` | Server bind host |
| `PORT` | `8000` | Server port |
| `RESERVATIONS_FILE` | `reservations.json` | Reservation storage path |
| `CALL_LOGS_DIR` | `call_logs` | Call log directory |
| `WHISPER_MODEL` | `base` | Whisper model size (`tiny`, `base`, `small`, `medium`, `large`) |
| `AUDIO_SAMPLE_RATE` | `16000` | Audio sample rate |
| `DEBUG` | `true` | Enable debug logging |

### 3. Activate Virtual Environment

```bash
venv\Scripts\activate   # Windows
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

For full voice support (Whisper STT):
```bash
pip install openai-whisper
```

---

## Running the App

### Start Ollama first
```bash
ollama serve
```

### Start the FastAPI server
```bash
python app.py
```
Or with auto-reload:
```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000/docs** for interactive API documentation.

---

## API Endpoints

### Phase 1 — Core API
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/voice` | Start a new call session |
| `POST` | `/handle_speech` | Send user speech text, get AI response |
| `GET` | `/reservations` | View all saved reservations |
| `GET` | `/health` | Check Ollama status (healthy / degraded / unhealthy) |

### Phase 2 — Voice Pipeline
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/voice/stt` | Upload audio file → transcribed text (Whisper) |
| `POST` | `/voice/tts` | Send text → PCM audio data (pyttsx3) |
| `POST` | `/voice/conversation` | Full voice turn: audio → STT → AI → TTS → audio |

### Phase 3 — Telephony
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/telephony/webhook` | Fonoster call events → voice verb responses |

---

## 📞 Call Simulators (Phase 3)

Test the telephony flow without Docker or Fonoster:

```bash
# Terminal 1: Start the server
python app.py
```

### Text-based (type your messages)
```bash
python -m telephony.call_simulator
```

### Voice-based (speak & listen) 🎙️🔊
```bash
python -m telephony.voice_call_simulator
```
- Press ENTER to start speaking
- **Silence detection** auto-stops recording after 2s of silence
- AI responds through your speakers
- Uses your STT/TTS APIs — audio chunks saved to `audio/<call_sid>/`

---

## Project Structure

```
voice_ai_agent/
├── app.py                        # Entry point — starts Uvicorn
├── app.yaml                      # Fonoster voice app config
├── .env                          # Local config (not committed)
├── .env.example                  # Config template (committed)
├── requirements.txt              # Python dependencies
├── reservations.json             # Saved reservations
│
├── api/
│   ├── app.py                    # FastAPI app setup & route registration
│   ├── routes.py                 # All endpoint handlers
│   └── ai_client.py              # Ollama chat client
│
├── services/
│   ├── session_manager.py        # In-memory call session storage
│   ├── reservation_store.py      # JSON reservation persistence
│   └── call_logger.py            # Per-call interaction logging
│
├── voice/
│   ├── stt.py                    # Whisper speech-to-text
│   ├── tts.py                    # pyttsx3 text-to-speech
│   ├── audio.py                  # Mic/speaker I/O helpers
│   └── audio_utils.py            # Path helpers for audio/<call_sid>/ storage
│
├── telephony/
│   ├── fonoster_handler.py       # Webhook handler (voice verbs)
│   ├── call_simulator.py         # Text-based call simulator
│   └── voice_call_simulator.py   # Voice call simulator (mic + speakers)
│
├── audio/                        # Audio files, organized by call_sid
│   └── <call_sid>/
│       ├── input_<timestamp>.wav
│       └── output_<timestamp>.wav
│
└── call_logs/                    # Call transcripts
    └── <call_sid>.txt
```

---

## Notes

- All AI and voice processing is **100% local** — no API keys or internet required for Phases 1 & 2
- Audio files are stored per-call to avoid overwrites in multi-turn conversations
- Sessions are in-memory; restarting the server clears active sessions
- All I/O uses `async/await` for performance