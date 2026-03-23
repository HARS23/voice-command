"""System commands the assistant can execute on Windows."""

from __future__ import annotations

import re
import subprocess
import threading
import time
import webbrowser
from datetime import datetime
from typing import Callable
from urllib.parse import quote_plus

import pyautogui
import requests
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
from ctypes import POINTER, cast

from assistant.config import SCREENSHOT_DIR, WEATHER_URL


class CommandHandler:
    """Maps natural language to local Windows actions."""

    def __init__(self, speak_callback: Callable[[str], None] | None = None) -> None:
        self.speak_callback = speak_callback
        self.app_map = {
            "chrome": ["cmd", "/c", "start", "chrome"],
            "edge": ["cmd", "/c", "start", "msedge"],
            "microsoft edge": ["cmd", "/c", "start", "msedge"],
            "notepad": ["notepad"],
            "vs code": ["cmd", "/c", "start", "code"],
            "code": ["cmd", "/c", "start", "code"],
            "file explorer": ["explorer"],
            "explorer": ["explorer"],
            "calculator": ["calc"],
            "task manager": ["taskmgr"],
        }
        self.process_map = {
            "chrome": "chrome.exe",
            "edge": "msedge.exe",
            "microsoft edge": "msedge.exe",
            "notepad": "notepad.exe",
            "vs code": "Code.exe",
            "code": "Code.exe",
            "calculator": "CalculatorApp.exe",
            "task manager": "Taskmgr.exe",
            "file explorer": "explorer.exe",
            "explorer": "explorer.exe",
        }

    def handle(self, text: str) -> str | None:
        lowered = text.lower().strip()

        handlers: list[tuple[bool, Callable[[], str]]] = [
            (lowered.startswith("open "), lambda: self._open_app(lowered[5:])),
            (lowered.startswith("close "), lambda: self._close_app(lowered[6:])),
            ("open youtube" in lowered, self._open_youtube),
            ("open google" in lowered, self._open_google),
            ("open edge" in lowered or "open microsoft edge" in lowered, self._open_edge),
            ("search edge for" in lowered or "search on edge for" in lowered, lambda: self._edge_search(lowered)),
            ("search youtube on edge for" in lowered or "youtube on edge" in lowered, lambda: self._youtube_search(lowered, use_edge=True)),
            ("google search" in lowered or lowered.startswith("search google for"), lambda: self._google_search(lowered)),
            ("youtube search" in lowered or lowered.startswith("search youtube for"), lambda: self._youtube_search(lowered)),
            ("shutdown" in lowered, self._shutdown),
            ("restart" in lowered, self._restart),
            ("lock" in lowered and "caps" not in lowered, self._lock),
            ("sleep" in lowered, self._sleep),
            ("volume up" in lowered, lambda: self._change_volume(0.08)),
            ("volume down" in lowered, lambda: self._change_volume(-0.08)),
            ("mute" in lowered and "unmute" not in lowered, self._mute),
            ("unmute" in lowered, self._unmute),
            ("time" in lowered and "timer" not in lowered, self._current_time),
            ("date" in lowered, self._current_date),
            ("screenshot" in lowered, self._screenshot),
            ("weather" in lowered, lambda: self._weather(lowered)),
            ("set a timer" in lowered or lowered.startswith("timer "), lambda: self._set_timer(lowered)),
        ]

        for matches, action in handlers:
            if matches:
                return action()
        return None

    def _open_edge_url(self, url: str) -> None:
        subprocess.Popen(["cmd", "/c", "start", "msedge", url], shell=False)

    def _open_app(self, app_name: str) -> str:
        target = app_name.strip()
        for key, command in self.app_map.items():
            if key in target:
                subprocess.Popen(command, shell=False)
                return f"Opening {key}."
        return "I couldn't match that app. Try Chrome, Notepad, VS Code, File Explorer, Calculator, or Task Manager."

    def _close_app(self, app_name: str) -> str:
        target = app_name.strip()
        for key, process_name in self.process_map.items():
            if key in target:
                subprocess.run(["taskkill", "/IM", process_name, "/F"], check=False, capture_output=True)
                return f"Closing {key}."
        return "I couldn't match that app to close."

    def _open_edge(self) -> str:
        self._open_edge_url("https://www.bing.com")
        return "Opening Microsoft Edge."

    def _open_youtube(self) -> str:
        self._open_edge_url("https://www.youtube.com")
        return "Opening YouTube in Edge."

    def _open_google(self) -> str:
        self._open_edge_url("https://www.google.com")
        return "Opening Google in Edge."

    def _google_search(self, text: str) -> str:
        query = self._extract_search_query(text, ["google search", "search google for", "search for"])
        if not query:
            return "Tell me what you want to search on Google."
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")
        return f"Searching Google for {query}."

    def _edge_search(self, text: str) -> str:
        query = self._extract_search_query(text, ["search edge for", "search on edge for"])
        if not query:
            return "Tell me what you want to search in Edge."
        self._open_edge_url(f"https://www.bing.com/search?q={quote_plus(query)}")
        return f"Searching Edge for {query}."

    def _youtube_search(self, text: str, use_edge: bool = False) -> str:
        query = self._extract_search_query(text, ["search youtube on edge for", "youtube on edge", "youtube search", "search youtube for"])
        if not query:
            return "Tell me what you want to search on YouTube."
        url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
        if use_edge:
            self._open_edge_url(url)
            return f"Searching YouTube in Edge for {query}."
        webbrowser.open(url)
        return f"Searching YouTube for {query}."

    def _extract_search_query(self, text: str, prefixes: list[str]) -> str:
        for prefix in prefixes:
            if prefix in text:
                return text.split(prefix, 1)[1].strip(" :")
        return ""

    def _shutdown(self) -> str:
        subprocess.Popen(["shutdown", "/s", "/t", "5"], shell=False)
        return "Shutting down the PC in 5 seconds."

    def _restart(self) -> str:
        subprocess.Popen(["shutdown", "/r", "/t", "5"], shell=False)
        return "Restarting the PC in 5 seconds."

    def _lock(self) -> str:
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"], shell=False)
        return "Locking the PC."

    def _sleep(self) -> str:
        subprocess.Popen(
            ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
            shell=False,
        )
        return "Putting the PC to sleep."

    def _endpoint_volume(self):
        speakers = AudioUtilities.GetSpeakers()
        interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(interface, POINTER(IAudioEndpointVolume))

    def _change_volume(self, delta: float) -> str:
        volume = self._endpoint_volume()
        current = volume.GetMasterVolumeLevelScalar()
        volume.SetMasterVolumeLevelScalar(max(0.0, min(1.0, current + delta)), None)
        return "Adjusted the volume."

    def _mute(self) -> str:
        self._endpoint_volume().SetMute(1, None)
        return "Muted the volume."

    def _unmute(self) -> str:
        self._endpoint_volume().SetMute(0, None)
        return "Unmuted the volume."

    def _current_time(self) -> str:
        return f"The time is {datetime.now().strftime('%I:%M %p')}."

    def _current_date(self) -> str:
        return f"Today's date is {datetime.now().strftime('%A, %B %d, %Y')}."

    def _screenshot(self) -> str:
        SCREENSHOT_DIR.mkdir(exist_ok=True)
        filename = SCREENSHOT_DIR / f"dumbass_screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        image = pyautogui.screenshot()
        image.save(filename)
        return f"Screenshot saved to {filename}."

    def _weather(self, text: str) -> str:
        city = "London"
        match = re.search(r"weather(?: in| for)? (?P<city>[a-zA-Z ]+)", text)
        if match:
            city = match.group("city").strip()

        response = requests.get(f"{WEATHER_URL}/{quote_plus(city)}?format=3", timeout=15)
        response.raise_for_status()
        return response.text.strip()

    def _set_timer(self, text: str) -> str:
        match = re.search(r"(\d+)\s*(second|seconds|minute|minutes)", text)
        if not match:
            return "Tell me the timer length in seconds or minutes."

        amount = int(match.group(1))
        unit = match.group(2)
        seconds = amount * 60 if "minute" in unit else amount

        thread = threading.Thread(target=self._timer_worker, args=(seconds,), daemon=True)
        thread.start()
        return f"Timer set for {amount} {unit}."

    def _timer_worker(self, seconds: int) -> None:
        time.sleep(seconds)
        if self.speak_callback:
            self.speak_callback("Your timer is done.")
