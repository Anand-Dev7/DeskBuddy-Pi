#!/usr/bin/env python3
"""
DeskBuddy Pi - Modular Version
Raspberry Pi Zero 2 W + DietPi + ILI9341 240x320 SPI TFT

No virtual environment required. Runs with system Python:
    python3 app.py

On boot, systemd runs this file automatically.
"""

import threading
import time

from deskbuddy.config_store import load_config
from deskbuddy.display import DeskBuddyDisplay
from deskbuddy.clock import render_clock
from deskbuddy.weather import render_weather
from deskbuddy.photobooth import PhotoBooth
from deskbuddy.portal import create_portal_app
from deskbuddy.touch import TouchController

state = {
    "running": True,
    "mode": "clock",
    "last_weather": None,
    "last_weather_at": 0,
}


def portal_thread(display, photobooth):
    app = create_portal_app(state, display, photobooth)
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)


def display_loop(display, photobooth, touch):
    display.boot_animation()

    while state["running"]:
        cfg = load_config()
        mode = state.get("mode") or cfg.get("mode", "clock")

        # No touch hardware is used by default. This stub is present for future expansion.
        touch.poll()

        if mode == "weather":
            render_weather(display, state)
            time.sleep(10)
        elif mode == "photobooth":
            photobooth.render_next()
            interval = int(load_config().get("photo_interval_seconds", 10))
            time.sleep(max(3, interval))
        else:
            render_clock(display)
            time.sleep(1)


def main():
    cfg = load_config()
    state["mode"] = cfg.get("mode", "clock")

    display = DeskBuddyDisplay()
    photobooth = PhotoBooth(display)
    touch = TouchController(enabled=False)

    web = threading.Thread(target=portal_thread, args=(display, photobooth), daemon=True)
    web.start()

    try:
        display_loop(display, photobooth, touch)
    except KeyboardInterrupt:
        state["running"] = False
        display.blank()


if __name__ == "__main__":
    main()
