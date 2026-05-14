#!/usr/bin/env python3
"""
DeskBuddy Pi v2 - ESP32-style DeskBuddy for Raspberry Pi Zero 2 W + ILI9341.
- GPIO17 touch menu
- Portrait UI with configurable rotation (-90 default)
- Clock, Weather, PhotoBooth, Setup Portal
- Runs directly with system Python, no virtualenv required
"""
import time
import traceback
import threading

from deskbuddy.config_store import load_config
from deskbuddy.display import DeskBuddyDisplay
from deskbuddy.clock import ClockScreen
from deskbuddy.weather import WeatherScreen
from deskbuddy.photobooth import PhotoBoothScreen
from deskbuddy.menu import MenuScreen
from deskbuddy.touch import TouchController
from deskbuddy.portal import create_portal_app

state = {
    "running": True,
    "view": "clock",
    "menu_open": False,
    "portal_running": True,
    "last_weather": None,
    "last_weather_at": 0,
    "weather_fetching": False,
}


def start_portal(display, photobooth):
    try:
        app = create_portal_app(state, display, photobooth)
        app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False, threaded=True)
    except Exception:
        print("[Portal] crashed")
        traceback.print_exc()


def main():
    print("DeskBuddy Pi v2 starting...")
    cfg = load_config()
    state["view"] = cfg.get("startup_view", "clock")

    display = DeskBuddyDisplay()
    display.boot_screen("DeskBuddy", "Starting...")

    touch = TouchController(pin=int(cfg.get("touch_gpio", 17)))
    clock = ClockScreen(display)
    weather = WeatherScreen(display, state)
    photobooth = PhotoBoothScreen(display)
    menu = MenuScreen(display, [
        ("Clock", "clock"),
        ("Weather", "weather"),
        ("Photo Booth", "photobooth"),
        ("Setup Portal", "portal"),
        ("Restart UI", "restart"),
    ])

    web = threading.Thread(target=start_portal, args=(display, photobooth), daemon=True)
    web.start()

    last_view = None
    last_second_tick = 0

    while state["running"]:
        try:
            event = touch.poll()

            if event == "tap":
                if state["menu_open"]:
                    selected = menu.select()
                    if selected in ["clock", "weather", "photobooth"]:
                        state["view"] = selected
                        state["menu_open"] = False
                        last_view = None
                    elif selected == "portal":
                        display.portal_hint()
                        state["menu_open"] = False
                        last_view = None
                    elif selected == "restart":
                        display.boot_screen("DeskBuddy", "Restarting UI...")
                        state["menu_open"] = False
                        last_view = None
                else:
                    state["menu_open"] = True
                    menu.open()

            elif event == "long":
                if state["menu_open"]:
                    state["menu_open"] = False
                    last_view = None
                else:
                    state["menu_open"] = True
                    menu.open()

            elif event == "double":
                if state["menu_open"]:
                    menu.next()
                else:
                    order = ["clock", "weather", "photobooth"]
                    idx = order.index(state["view"]) if state["view"] in order else 0
                    state["view"] = order[(idx + 1) % len(order)]
                    last_view = None

            if state["menu_open"]:
                menu.render()
                time.sleep(0.05)
                continue

            view = state.get("view", "clock")
            if view != last_view:
                display.clear()
                last_view = view

            if view == "weather":
                # Short sleep so the top-center dots animation can update while fetching.
                weather.render()
                time.sleep(0.5)
            elif view == "photobooth":
                photobooth.render()
                interval = max(2, int(load_config().get("photo_interval_seconds", 10)))
                time.sleep(interval)
            else:
                now = int(time.time())
                if now != last_second_tick:
                    clock.render()
                    last_second_tick = now
                time.sleep(0.05)

        except KeyboardInterrupt:
            print("DeskBuddy stopped")
            break
        except Exception:
            print("[Main loop] error")
            traceback.print_exc()
            display.error_screen("App Error", "Check terminal logs")
            time.sleep(3)
            state["view"] = "clock"
            state["menu_open"] = False
            last_view = None

    display.clear()


if __name__ == "__main__":
    main()
