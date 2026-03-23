"""LLM and persistent memory management."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from groq import Groq

from assistant.config import GROQ_API_KEY, LLM_MODEL, MEMORY_FILE, MEMORY_MAX_MESSAGES, SYSTEM_PROMPT


class Brain:
    """Manages conversation state and Groq chat completions."""

    def __init__(self, memory_file: Path | None = None) -> None:
        self.memory_file = memory_file or MEMORY_FILE
        self.memory = self._load_memory()
        self.client = Groq(api_key=GROQ_API_KEY or None)

    def _load_memory(self) -> dict[str, Any]:
        if not self.memory_file.exists():
            memory = {"messages": []}
            self._save_memory(memory)
            return memory

        try:
            with self.memory_file.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if "messages" not in data or not isinstance(data["messages"], list):
                raise ValueError("Invalid memory schema")
            return data
        except (OSError, ValueError, json.JSONDecodeError):
            backup = self.memory_file.with_suffix(".broken.json")
            try:
                self.memory_file.replace(backup)
            except OSError:
                pass
            memory = {"messages": []}
            self._save_memory(memory)
            return memory

    def _save_memory(self, memory: dict[str, Any] | None = None) -> None:
        payload = memory if memory is not None else self.memory
        with self.memory_file.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2, ensure_ascii=True)

    def add_message(self, role: str, content: str) -> None:
        self.memory["messages"].append({"role": role, "content": content})
        self.memory["messages"] = self.memory["messages"][-MEMORY_MAX_MESSAGES:]
        self._save_memory()

    def ask(self, user_text: str) -> str:
        if not GROQ_API_KEY:
            raise RuntimeError("Missing GROQ_API_KEY in .env")

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.memory["messages"][-MEMORY_MAX_MESSAGES:])
        messages.append({"role": "user", "content": user_text})

        completion = self.client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.6,
        )

        try:
            assistant_text = completion.choices[0].message.content.strip()
        except (AttributeError, IndexError, TypeError) as exc:
            raise RuntimeError("Unexpected Groq chat response format") from exc

        self.add_message("user", user_text)
        self.add_message("assistant", assistant_text)
        return assistant_text
