"""Audio recording, STT, TTS, and playback."""

from __future__ import annotations

import os
import tempfile
import threading
import wave
from pathlib import Path

import pyttsx3
import sounddevice as sd
from groq import Groq

from assistant.config import (
    CHANNELS,
    GROQ_API_KEY,
    PHRASE_TIME_LIMIT,
    SAMPLE_RATE,
    STT_MODEL,
    STT_LANGUAGE,
    TEMP_DIR,
    WAKE_LISTEN_INTERVAL,
)


class VoiceEngine:
    """Handles audio input/output and Groq speech endpoints."""

    def __init__(self) -> None:
        self.temp_dir = TEMP_DIR
        self.client = Groq(api_key=GROQ_API_KEY or None)
        self.audio_lock = threading.RLock()
        self.is_speaking = threading.Event()
        self.tts_engine = None
        self.tts_error: str | None = None

        try:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty("rate", 185)
        except Exception as exc:
            self.tts_error = str(exc)

    def record_to_wav(self, duration: float | None = None) -> Path:
        if not GROQ_API_KEY:
            raise RuntimeError("Missing GROQ_API_KEY in .env")

        with self.audio_lock:
            duration = duration or PHRASE_TIME_LIMIT
            frames = int(duration * SAMPLE_RATE)
            recording = sd.rec(frames, samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="int16")
            sd.wait()

            fd, temp_path = tempfile.mkstemp(prefix="dumbass_", suffix=".wav", dir=self.temp_dir)
            os.close(fd)
            Path(temp_path).unlink(missing_ok=True)
            wav_path = Path(temp_path)

            with wave.open(str(wav_path), "wb") as wav_file:
                wav_file.setnchannels(CHANNELS)
                wav_file.setsampwidth(2)
                wav_file.setframerate(SAMPLE_RATE)
                wav_file.writeframes(recording.tobytes())
        return wav_path

    def listen_for_wake_window(self) -> Path:
        return self.record_to_wav(duration=WAKE_LISTEN_INTERVAL)

    def listen_for_command(self) -> Path:
        return self.record_to_wav(duration=PHRASE_TIME_LIMIT)

    def transcribe_file(self, wav_path: Path) -> str:
        with wav_path.open("rb") as audio_file:
            transcription = self.client.audio.transcriptions.create(
                file=(wav_path.name, audio_file.read()),
                model=STT_MODEL,
                language=STT_LANGUAGE or None,
                temperature=0.0,
                response_format="verbose_json",
            )
        text = (transcription.text or "").strip()
        if not text:
            raise RuntimeError("No transcript returned from Groq STT")
        return text

    def _chunk_text(self, text: str, limit: int = 200) -> list[str]:
        cleaned = " ".join(text.split()).strip()
        if not cleaned:
            return []

        chunks: list[str] = []
        current = ""
        for sentence in cleaned.replace("!", ".").replace("?", ".").split("."):
            sentence = sentence.strip()
            if not sentence:
                continue
            candidate = sentence if not current else f"{current}. {sentence}"
            if len(candidate) <= limit:
                current = candidate
                continue
            if current:
                chunks.append(f"{current}.")
                current = ""
            while len(sentence) > limit:
                split_at = sentence.rfind(" ", 0, limit)
                if split_at <= 0:
                    split_at = limit
                chunks.append(sentence[:split_at].strip())
                sentence = sentence[split_at:].strip()
            current = sentence
        if current:
            chunks.append(f"{current}.")
        return chunks

    def _speak_chunk(self, text: str) -> None:
        if self.tts_engine is None:
            raise RuntimeError(f"TTS unavailable: {self.tts_error or 'pyttsx3 initialization failed'}")
        try:
            with self.audio_lock:
                self.is_speaking.set()
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
        finally:
            self.is_speaking.clear()

    def speak(self, text: str) -> None:
        chunks = self._chunk_text(text)
        if not chunks:
            return
        for chunk in chunks:
            self._speak_chunk(chunk)
