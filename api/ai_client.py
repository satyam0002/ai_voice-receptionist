"""
AI Client Module

Handles interactions with Ollama AI model.
"""

import os
import httpx
from typing import List, Dict

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

SYSTEM_PROMPT = """
You are a helpful receptionist. Collect these details one at a time:
1. Full name
2. Date of reservation
3. Time of reservation
4. Party size (number of people)
5. Special requests (optional — ask once, accept if none)

Rules:
- Keep replies SHORT — max 2 sentences (this is a phone call)
- Ask for ONE piece of info at a time
- Once you have name, date, time, and party size — confirm all details back
- After confirming, end with exactly:
  RESERVATION_COMPLETE: {"name": "...", "date": "...", "time": "...", "party_size": "...", "special_requests": "..."}
- Be warm and professional
"""


async def chat_with_ollama(messages: List[Dict[str, str]]) -> str:
    """
    Send messages to Ollama and get response.

    Args:
        messages (List[Dict[str, str]]): List of messages

    Returns:
        str: AI response
    """
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
        "stream": False
    }
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        return response.json()["message"]["content"]