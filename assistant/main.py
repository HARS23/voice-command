"""Entry point and orchestration loop for Dumbass."""

from __future__ import annotations

import threading
import time

from assistant.brain import Brain
from assistant.commands import CommandHandler
from assistant.config import WAKE_WORD
from assistant.gui import AssistantGUI
from assistant.voice import VoiceEngine
from assistant.tray import TrayIcon


class DumbassAssistant:
    """Coordinates the GUI, tray, voice pipeline, and command execution."""

    def __init__(self) -> None:
        self.running = True
        self.is_muted = False
        self.voice = VoiceEngine()
        self.brain = Brain()
        self.gui = AssistantGUI(self._toggle_mute, self._hide_window, self.submit_text_query)
        self.commands = CommandHandler(self._safe_speak)
        self.tray = TrayIcon(self._show_window, self.stop)

    def _toggle_mute(self, muted: bool) -> None:
        self.is_muted = muted
        self.gui.set_status("Muted" if muted else "Idle")

    def _hide_window(self) -> None:
        self.gui.hide()

    def _show_window(self) -> None:
        self.gui.show()

    def _safe_speak(self, text: str) -> None:
        if self.is_muted:
            return
        try:
            self.voice.speak(text)
        except Exception as exc:
            print(f"TTS error: {exc}")
            self.gui.set_status(f"Audio error: {exc}")

    def _cleanup_temp_file(self, path) -> None:
        if path:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

    def _process_query(self, query: str, should_speak: bool = True) -> None:
        self.gui.set_status("Processing")
        system_result = self.commands.handle(query)
        if system_result is None:
            system_result = self.brain.ask(query)

        self.gui.update_conversation(query, system_result)
        self.gui.set_status("Responding")
        if should_speak:
            self._safe_speak(system_result)
        self.gui.set_status("Idle")

    def submit_text_query(self, query: str) -> None:
        def worker() -> None:
            try:
                self._process_query(query)
            except Exception as exc:
                self.gui.update_conversation(query, str(exc))
                self.gui.set_status(f"Error: {exc}")

        threading.Thread(target=worker, daemon=True).start()

    def _listen_loop(self) -> None:
        while self.running:
            wake_path = None
            command_path = None
            try:
                if self.voice.is_speaking.is_set():
                    time.sleep(0.1)
                    continue
                self.gui.set_status("Listening for wake word")
                self.gui.set_listening(True)
                wake_path = self.voice.listen_for_wake_window()
                transcript = self.voice.transcribe_file(wake_path).lower()
                if WAKE_WORD not in transcript:
                    continue

                self.gui.set_status("Wake word detected")
                self._safe_speak("Yes?")

                command_path = self.voice.listen_for_command()
                self.gui.set_status("Processing")
                command_text = self.voice.transcribe_file(command_path)
                self._process_query(command_text)
            except Exception as exc:
                self.gui.update_conversation("Error", str(exc))
                self.gui.set_status(f"Error: {exc}")
                time.sleep(1.0)
            finally:
                self.gui.set_listening(False)
                self._cleanup_temp_file(wake_path)
                self._cleanup_temp_file(command_path)

    def start(self) -> None:
        self.tray.run()
        listener = threading.Thread(target=self._listen_loop, daemon=True)
        listener.start()
        self.gui.run()

    def stop(self) -> None:
        self.running = False
        try:
            self.gui.root.quit()
        except Exception:
            pass


def main() -> None:
    app = DumbassAssistant()
    app.start()


if __name__ == "__main__":
    main()
