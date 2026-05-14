#!/usr/bin/env python3
"""
DeskBuddy Pi v2 - closer ESP32-style behavior.

Touch rules:
- Clock/Weather/Forecast screens: single tap opens menu
- Menu screen: single tap moves to next menu option
- Menu screen: long tap selects highlighted option
- Clock screen: long tap opens PhotoBooth directly
- PhotoBooth screen: long tap exits PhotoBooth and returns to Clock
- No double-tap support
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


def handle_menu_selection(selected, display, clock):
    """Return True when caller should force redraw."""
    state["menu_open"] = False

    if selected == "exit":
        state["view"] = "clock"
    elif selected == "clock":
        state["view"] = "clock"
    elif selected == "toggle_clock":
        style = clock.toggle_style()
        display.boot_screen("Clock Style", style.title())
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
        time.sleep(0.7)
    elif selected == "brightness_down":
        value = display.brightness_down()
        display.brightness_screen()
        print("Brightness:", value)
        time.sleep(0.7)
    elif selected == "portal":
        display.portal_hint()
        time.sleep(2.0)
        state["view"] = "clock"
    elif selected == "restart":
        display.boot_screen("DeskBuddy", "Restarting UI...")
        state["view"] = "clock"
    else:
        state["view"] = "clock"

    return True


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
        ("Exit", "exit"),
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

            # --- Touch event handling, order matters ---
            if event == "tap":
                if state["menu_open"]:
                    # FIX: tap in menu moves selection only. It must not select or return to clock.
                    menu.next()
                    menu.render()
                    time.sleep(0.15)
                    continue
                else:
                    # Tap from normal screens opens menu.
                    state["menu_open"] = True
                    menu.open()
                    menu.render()
                    time.sleep(0.15)
                    continue

            if event == "long":
                if state["menu_open"]:
                    selected = menu.select()
                    handle_menu_selection(selected, display, clock)
                    last_view = None
                    time.sleep(0.2)
                    continue
                else:
                    # FIX: Long tap on clock toggles PhotoBooth directly, not menu.
                    if state.get("view") == "clock":
                        state["view"] = "photobooth"
                        last_photo_tick = 0
                        last_view = None
                    elif state.get("view") == "photobooth":
                        state["view"] = "clock"
                        last_view = None
                    else:
                        # Other screens long-press returns to clock.
                        state["view"] = "clock"
                        last_view = None
                    time.sleep(0.2)
                    continue

            # --- Render menu if open ---
            if state["menu_open"]:
                menu.render()
                time.sleep(0.05)
                continue

            # --- Screen rendering ---
            view = state.get("view", "clock")
            if view != last_view:
                display.clear()
                last_view = view
                if view == "photobooth":
                    last_photo_tick = 0

            if view == "weather":
                weather.render()
                time.sleep(0.5)

            elif view == "forecast":
                weather.render_forecast()
                time.sleep(0.5)

            elif view == "photobooth":
                # Non-blocking slideshow so long tap can close PhotoBooth.
                interval = max(2, int(load_config().get("photo_interval_seconds", 10)))
                now = time.time()
                if last_photo_tick == 0 or (now - last_photo_tick) >= interval:
                    photobooth.render()
                    last_photo_tick = now
                time.sleep(0.05)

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
            try:
                display.error_screen("App Error", "Check terminal logs")
            except Exception:
                pass
            time.sleep(3)
            state["view"] = "clock"
            state["menu_open"] = False
            last_view = None

    display.clear()


if __name__ == "__main__":
    main()
