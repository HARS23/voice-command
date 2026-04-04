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
        self.root.geometry("350x650")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.92)
        # Frameless overlay (commented for compatibility; thin titlebar ok)
        # self.root.wm_overridirect(True)
        self.root.configure(fg_color="#0a0a0a")
        self.root.after(100, self._position_overlay)

        self.root.protocol("WM_DELETE_WINDOW", on_hide)
        self.root.bind("<Unmap>", self._on_minimize)
        self.root.bind("<Escape>", lambda e: on_hide())

        self.on_toggle_mute = on_toggle_mute
        self.on_text_submit = on_text_submit
        self.queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.is_muted = False
        self.is_listening = False
        self.pulse_phase = 0.0
        self.drag_start_x = 0
        self.drag_start_y = 0

        self._build()
        self._poll_queue()
        self._animate_mic()

    def _position_overlay(self) -> None:
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = screen_width - 370
        y = (screen_height - 650) // 2  # Center vertically
        self.root.geometry(f"350x650+{x}+{y}")

    def _start_drag(self, event):
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root

    def _drag_window(self, event):
        dx = event.x_root - self.drag_start_x
        dy = event.y_root - self.drag_start_y
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self.root.geometry(f"350x650+{int(x)}+{int(y)}")
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root

    def _build(self) -> None:
        self.container = ctk.CTkFrame(
            self.root,
            corner_radius=28,
            fg_color="#1a0002",
            border_width=2,
            border_color="#3b0205",
        )
        self.container.pack(fill="both", expand=True, padx=12, pady=12)

        self.title_frame = ctk.CTkFrame(
            self.container,
            fg_color="transparent",
            height=45,
            cursor="fleur",
        )
        self.title_frame.pack(fill="x", pady=(16, 6))
        self.title_frame.bind("<Button-1>", self._start_drag)
        self.title_frame.bind("<B1-Motion>", self._drag_window)

        title = ctk.CTkLabel(
            self.title_frame,
            text="Dumbass",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color="#ff4444",
        )
        title.pack(anchor="w", padx=12)

        self.canvas = tk.Canvas(
            self.container,
            width=160,
            height=160,
            bg="#1a0002",
            bd=0,
            highlightthickness=0,
        )
        self.canvas.pack(pady=4)

        self.status_label = ctk.CTkLabel(
            self.container,
            text="Idle",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#ff9999",
        )
        self.status_label.pack(pady=(2, 8))

        self.query_label = ctk.CTkLabel(
            self.container,
            text="Last query: waiting...",
            wraplength=310,
            justify="left",
            text_color="#ffffff",
        )
        self.query_label.pack(padx=16, pady=(0, 8), anchor="w")

        self.response_label = ctk.CTkLabel(
            self.container,
            text="Response: ready.",
            wraplength=310,
            justify="left",
            text_color="#ff6666",
        )
        self.response_label.pack(padx=16, pady=(0, 12), anchor="w")

        self.text_row = ctk.CTkFrame(self.container, fg_color="transparent")
        self.text_row.pack(fill="x", padx=16, pady=(0, 10))

        self.text_input = ctk.CTkEntry(
            self.text_row,
            placeholder_text="Type a message to Dumbass...",
            height=38,
            corner_radius=20,
            fg_color="#2a0000",
            border_color="#4a0000",
            text_color="white",
            placeholder_text_color="#ff9999",
        )
        self.text_input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.text_input.bind("<Return>", self._submit_text_event)

        self.send_button = ctk.CTkButton(
            self.text_row,
            text="Send",
            width=72,
            height=38,
            corner_radius=20,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="white",
            command=self.submit_text,
        )
        self.send_button.pack(side="right")

        self.mute_button = ctk.CTkButton(
            self.container,
            text="Mute",
            width=140,
            height=40,
            corner_radius=20,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="white",
            font=ctk.CTkFont(weight="bold"),
            command=self.toggle_mute,
        )
        self.mute_button.pack(pady=(0, 12))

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

        # Slide in animation
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        y = (screen_height - 650) // 2
        offscreen_x = screen_width
        self.root.geometry(f"350x650+{offscreen_x}+{y}")
        self.root.update_idletasks()
        self.root.after(50, lambda: self.root.geometry(f"350x650+{screen_width - 370}+{y}"))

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
                if "\n" in payload:
                    query, response = payload.split("\n", 1)
                else:
                    query, response = "", payload
                self.query_label.configure(text=f"Last query: {query}")
                self.response_label.configure(text=f"Response: {response}")
        self.root.after(100, self._poll_queue)

    def _animate_mic(self) -> None:
        self.canvas.delete("all")
        cx, cy = 80, 80
        base_radius = 38
        pulse = (math.sin(self.pulse_phase) + 1) * 10 if self.is_listening else 0
        outer = base_radius + pulse

        self.canvas.create_oval(cx - outer, cy - outer, cx + outer, cy + outer, fill="#330202", outline="")
        self.canvas.create_oval(cx - 44, cy - 44, cx + 44, cy + 44, fill="#4a0000", outline="")
        self.canvas.create_oval(cx - base_radius, cy - base_radius, cx + base_radius, cy + base_radius, fill="#ff4444", outline="")
        self.canvas.create_text(cx, cy, text="MIC", fill="#000000", font=("Segoe UI", 18, "bold"))

        self.pulse_phase += 0.25
        self.root.after(40, self._animate_mic)

    def run(self) -> None:
        self.root.mainloop()
