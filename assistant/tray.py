"""System tray integration for Dumbass."""

from __future__ import annotations

import threading
from typing import Callable

import pystray
from PIL import Image, ImageDraw


class TrayIcon:
    """Tray controller for show/hide and quit actions."""

    def __init__(self, on_show: Callable[[], None], on_quit: Callable[[], None]) -> None:
        self.on_show = on_show
        self.on_quit = on_quit
        self.icon = pystray.Icon(
            "dumbass",
            self._create_image(),
            "Dumbass",
            menu=pystray.Menu(
                pystray.MenuItem("Show", self._handle_show),
                pystray.MenuItem("Quit", self._handle_quit),
            ),
        )

    def _create_image(self) -> Image.Image:
        image = Image.new("RGB", (64, 64), "#0f1720")
        draw = ImageDraw.Draw(image)
        draw.ellipse((8, 8, 56, 56), fill="#1d4ed8")
        draw.ellipse((18, 18, 46, 46), fill="#7dd3fc")
        return image

    def _handle_show(self, icon: pystray.Icon, item) -> None:
        self.on_show()

    def _handle_quit(self, icon: pystray.Icon, item) -> None:
        self.on_quit()
        self.icon.stop()

    def run(self) -> None:
        thread = threading.Thread(target=self.icon.run, daemon=True)
        thread.start()

