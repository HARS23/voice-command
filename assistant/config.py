"""Configuration helpers for the Dumbass assistant."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
ASSISTANT_DIR = BASE_DIR / "assistant"
MEMORY_FILE = ASSISTANT_DIR / "memory.json"
TEMP_DIR = BASE_DIR / "temp"
TEMP_DIR.mkdir(exist_ok=True)

APP_NAME = "Dumbass"
SYSTEM_PROMPT = (
    "You are Dumbass, a smart Windows desktop assistant. Be concise, friendly, "
    "and helpful. You can hear user speech through transcription, speak replies "
    "out loud with text-to-speech, and perform local Windows desktop actions "
    "when available. Never say you are only text-based or that you cannot speak "
    "unless the app explicitly tells you audio playback failed. If you cannot do "
    "something, suggest an alternative. You can help write code, explain bugs, "
    "debug snippets, and suggest fixes when the user asks for programming help. "
    "Keep responses under 3 sentences unless the user asks for details."
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

STT_MODEL = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo").strip()
LLM_MODEL = os.getenv("GROQ_LLM_MODEL", "llama-3.3-70b-versatile").strip()

SAMPLE_RATE = int(os.getenv("MIC_SAMPLE_RATE", "16000"))
CHANNELS = int(os.getenv("MIC_CHANNELS", "1"))
WAKE_WORD = os.getenv("WAKE_WORD", "dumbass").strip().lower()
PHRASE_TIME_LIMIT = float(os.getenv("PHRASE_TIME_LIMIT", "6"))
WAKE_LISTEN_INTERVAL = float(os.getenv("WAKE_LISTEN_INTERVAL", "2.5"))
MEMORY_MAX_MESSAGES = int(os.getenv("MEMORY_MAX_MESSAGES", "20"))
WEATHER_URL = "https://wttr.in"
SCREENSHOT_DIR = Path.home() / "Desktop"

STT_LANGUAGE = os.getenv("GROQ_STT_LANGUAGE", "en").strip()
