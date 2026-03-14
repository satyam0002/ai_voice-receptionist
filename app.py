"""
AI Voice Reservation Agent - Main Entry Point

Imports the FastAPI app from the api module.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from api.app import app

if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))

    uvicorn.run(app, host=host, port=port)