"""CustomTkinter floating widget for Dumbass."""

from __future__ import annotations

import math
import queue
import tkinter as tk
from typing import Callable

import customtkinter as ctk


class AssistantGUI:
    """Floating widget that shows state and controls."""

    def __init__(
        self,
        on_toggle_mute: Callable[[bool], None],
        on_hide: Callable[[], None],
        on_text_submit: Callable[[str], None],
    ) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.root = ctk.CTk()
        self.root.title("Dumbass")
        self.root.geometry("380x420")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.configure(fg_color="#101218")
        self.root.protocol("WM_DELETE_WINDOW", on_hide)
        self.root.bind("<Unmap>", self._on_minimize)

        self.on_toggle_mute = on_toggle_mute
        self.on_text_submit = on_text_submit
        self.queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.is_muted = False
        self.is_listening = False
        self.pulse_phase = 0.0

        self._build()
        self._poll_queue()
        self._animate_mic()

    def _build(self) -> None:
        self.container = ctk.CTkFrame(
            self.root,
            corner_radius=24,
            fg_color="#171a22",
            border_width=1,
            border_color="#2c3240",
        )
        self.container.pack(fill="both", expand=True, padx=14, pady=14)

        title = ctk.CTkLabel(
            self.container,
            text="Dumbass",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="#f3f5f7",
        )
        title.pack(pady=(18, 8))

        self.canvas = tk.Canvas(
            self.container,
            width=170,
            height=170,
            bg="#171a22",
            bd=0,
            highlightthickness=0,
        )
        self.canvas.pack(pady=8)

        self.status_label = ctk.CTkLabel(
            self.container,
            text="Idle",
            font=ctk.CTkFont(size=14),
            text_color="#9ca3af",
        )
        self.status_label.pack(pady=(4, 12))

        self.query_label = ctk.CTkLabel(
            self.container,
            text="Last query: waiting...",
            wraplength=320,
            justify="left",
            text_color="#d2d8e1",
        )
        self.query_label.pack(padx=20, pady=(0, 10), anchor="w")

        self.response_label = ctk.CTkLabel(
            self.container,
            text="Response: ready.",
            wraplength=320,
            justify="left",
            text_color="#8bc5ff",
        )
        self.response_label.pack(padx=20, pady=(0, 20), anchor="w")

        self.text_row = ctk.CTkFrame(self.container, fg_color="transparent")
        self.text_row.pack(fill="x", padx=18, pady=(0, 14))

        self.text_input = ctk.CTkEntry(
            self.text_row,
            placeholder_text="Type a message to Dumbass...",
            height=38,
            corner_radius=16,
        )
        self.text_input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.text_input.bind("<Return>", self._submit_text_event)

        self.send_button = ctk.CTkButton(
            self.text_row,
            text="Send",
            width=72,
            height=38,
            corner_radius=16,
            fg_color="#3d8bfd",
            hover_color="#2f6fed",
            command=self.submit_text,
        )
        self.send_button.pack(side="right")

        self.mute_button = ctk.CTkButton(
            self.container,
            text="Mute",
            width=120,
            corner_radius=18,
            fg_color="#2f6fed",
            hover_color="#2558ba",
            command=self.toggle_mute,
        )
        self.mute_button.pack(pady=(0, 18))

    def toggle_mute(self) -> None:
        self.is_muted = not self.is_muted
        self.mute_button.configure(text="Unmute" if self.is_muted else "Mute")
        self.on_toggle_mute(self.is_muted)

    def _submit_text_event(self, event) -> str:
        self.submit_text()
        return "break"

    def submit_text(self) -> None:
        text = self.text_input.get().strip()
        if not text:
            return
        self.text_input.delete(0, "end")
        self.on_text_submit(text)

    def set_listening(self, listening: bool) -> None:
        self.queue.put(("listening", "1" if listening else "0"))

    def update_conversation(self, query: str, response: str) -> None:
        self.queue.put(("conversation", f"{query}\n{response}"))

    def set_status(self, text: str) -> None:
        self.queue.put(("status", text))

    def hide(self) -> None:
        self.root.withdraw()

    def show(self) -> None:
        self.root.deiconify()
        self.root.after(50, self.root.lift)

    def _on_minimize(self, event) -> None:
        if self.root.state() == "iconic":
            self.hide()

    def _poll_queue(self) -> None:
        while not self.queue.empty():
            event, payload = self.queue.get()
            if event == "listening":
                self.is_listening = payload == "1"
            elif event == "status":
                self.status_label.configure(text=payload)
            elif event == "conversation":
                query, response = payload.split("\n", 1)
                self.query_label.configure(text=f"Last query: {query}")
                self.response_label.configure(text=f"Response: {response}")
        self.root.after(100, self._poll_queue)

    def _animate_mic(self) -> None:
        self.canvas.delete("all")
        cx, cy = 85, 85
        base_radius = 42
        pulse = (math.sin(self.pulse_phase) + 1) * 8 if self.is_listening else 0
        outer = base_radius + pulse

        self.canvas.create_oval(cx - outer, cy - outer, cx + outer, cy + outer, fill="#1f344d", outline="")
        self.canvas.create_oval(cx - 48, cy - 48, cx + 48, cy + 48, fill="#295b8f", outline="")
        self.canvas.create_oval(cx - base_radius, cy - base_radius, cx + base_radius, cy + base_radius, fill="#71c6ff", outline="")
        self.canvas.create_text(cx, cy, text="MIC", fill="#071019", font=("Segoe UI", 18, "bold"))

        self.pulse_phase += 0.18
        self.root.after(50, self._animate_mic)

    def run(self) -> None:
        self.root.mainloop()
