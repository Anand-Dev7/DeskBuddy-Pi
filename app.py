#!/usr/bin/env python3
"""
DeskBuddy Pi v2 - ESP32-style behavior for Raspberry Pi Zero 2 W + ILI9341.

Touch behavior:
- On normal screens: short tap opens menu
- In menu: short tap moves to next option
- In menu: long tap selects option
- On clock screen: long tap opens PhotoBooth
- In PhotoBooth: long tap closes PhotoBooth and returns to clock

No double-tap logic is used.
"""
import time
import traceback
import threading

from deskbuddy.config_store import load_config, update_config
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
    "previous_view": "clock",
    "menu_open": False,
    "portal_running": True,
    "last_weather": None,
    "last_forecast": None,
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


def apply_menu_selection(selected, display, clock):
    if selected == "clock":
        state["view"] = "clock"
    elif selected == "toggle_clock":
        new_style = clock.toggle_style()
        display.boot_screen("Clock Style", new_style.title())
        state["view"] = "clock"
    elif selected == "weather":
        state["view"] = "weather"
    elif selected == "forecast":
        state["view"] = "forecast"
    elif selected == "photobooth":
        state["view"] = "photobooth"
    elif selected == "brightness_up":
        value = display.brightness_up()
        display.brightness_screen()
        print("Brightness:", value)
    elif selected == "brightness_down":
        value = display.brightness_down()
        display.brightness_screen()
        print("Brightness:", value)
    elif selected == "portal":
        display.portal_hint()
    elif selected == "restart":
        display.boot_screen("DeskBuddy", "Restarting UI...")
        state["view"] = "clock"


def main():
    print("DeskBuddy Pi v2 starting...")
    cfg = load_config()
    state["view"] = cfg.get("startup_view", "clock")

    display = DeskBuddyDisplay()
    display.boot_screen("DeskBuddy", "Starting...")

    touch = TouchController(pin=int(cfg.get("touch_gpio", 17)))
    clock = ClockScreen(display, state)
    weather = WeatherScreen(display, state)
    photobooth = PhotoBoothScreen(display)

    menu = MenuScreen(display, [
        ("Clock", "clock"),
        ("Simple/Smart", "toggle_clock"),
        ("Weather", "weather"),
        ("3-Day Forecast", "forecast"),
        ("Photo Booth", "photobooth"),
        ("Bright +", "brightness_up"),
        ("Bright -", "brightness_down"),
        ("Setup Portal", "portal"),
        ("Restart UI", "restart"),
    ])

    web = threading.Thread(target=start_portal, args=(display, photobooth), daemon=True)
    web.start()

    last_view = None
    last_second_tick = 0
    last_photo_tick = 0

    while state["running"]:
        try:
            event = touch.poll()

            if event == "tap":
                if state["menu_open"]:
                    # ESP32-style: tap cycles menu items.
                    menu.next()
                else:
                    # Short tap opens menu from any screen.
                    state["menu_open"] = True
                    menu.open()

            elif event == "long":
                if state["menu_open"]:
                    # ESP32-style: long press selects highlighted menu item.
                    selected = menu.select()
                    state["menu_open"] = False
                    apply_menu_selection(selected, display, clock)
                    last_view = None
                else:
                    # Long tap behavior requested: clock <-> photobooth toggle.
                    if state.get("view") == "photobooth":
                        state["view"] = "clock"
                        last_view = None
                    elif state.get("view") == "clock":
                        state["previous_view"] = "clock"
                        state["view"] = "photobooth"
                        last_photo_tick = 0
                        last_view = None
                    else:
                        # On weather/forecast, long returns to clock for predictable behavior.
                        state["view"] = "clock"
                        last_view = None

            if state["menu_open"]:
                menu.render()
                time.sleep(0.05)
                continue

            view = state.get("view", "clock")
            if view != last_view:
                display.clear()
                last_view = view
                if view == "photobooth":
                    last_photo_tick = 0

            if view == "weather":
                weather.render()
                time.sleep(0.5)  # lets the fetch dots animate

            elif view == "forecast":
                weather.render_forecast()
                time.sleep(0.5)  # lets the fetch dots animate

            elif view == "photobooth":
                # Non-blocking slideshow so long tap can close PhotoBooth any time.
                interval = max(2, int(load_config().get("photo_interval_seconds", 10)))
                now = time.time()
                if last_photo_tick == 0 or (now - last_photo_tick) >= interval:
                    photobooth.render()
                    last_photo_tick = now
                time.sleep(0.05)

            else:
                # Clock updates every second.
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
