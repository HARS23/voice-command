# Dumbass

Dumbass is a Windows desktop AI voice assistant built in Python with:

- STT: Groq `whisper-large-v3-turbo`
- LLM: Groq `llama-3.3-70b-versatile`
- TTS: offline Windows speech via `pyttsx3`

The app uses the official `groq` Python SDK for transcription and chat, and offline Windows TTS for spoken replies.

## Features

- Continuous wake-word loop for `Dumbass`
- Local persistent memory in `assistant/memory.json`
- Windows app control, web search, power commands, screenshots, weather, and timers
- Floating dark-themed CustomTkinter widget
- System tray support with show and quit controls
- Mute toggle and graceful error display

## Setup

1. Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Use a standard Windows Python from `python.org` if possible. MSYS2 Python environments sometimes try to build packages like `numpy` from source and can fail with SSL/certificate issues.

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and add your Groq API key:

```powershell
Copy-Item .env.example .env
```

4. Run the assistant:

```powershell
python -m assistant.main
```

## Notes

- This project targets Windows.
- STT is implemented in the same style as Groq's current Python example: `client.audio.transcriptions.create(..., model="whisper-large-v3-turbo", response_format="verbose_json")`.
- Spoken replies use offline Windows TTS, so they do not depend on Groq TTS limits.
- Some commands like shutdown, restart, lock, sleep, screenshots, and app closing take immediate action on your machine.
