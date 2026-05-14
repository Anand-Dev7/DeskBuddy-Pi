#!/usr/bin/env python3
"""
DeskBuddy Pi v2 - ESP32-style menu behavior requested by Anand.

Menu options only:
1. Clock
2. Show Weather
3. Brightness
4. About
5. Exit

Touch rules:
- Clock screen: tap opens menu, long opens PhotoBooth
- PhotoBooth: long closes PhotoBooth and returns to Clock
- Menu: tap moves next option, long selects highlighted option
- Show Weather screen: long returns to menu
- Brightness popup: tap changes brightness, long saves/closes popup back to menu
- About screen: long returns to menu
"""
import time
import traceback
import threading
import shutil

from PIL import ImageDraw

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
    "brightness_popup": False,
    "about_open": False,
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


def draw_bar(d, display, x, y, w, h, percent, color):
    percent = max(0, min(100, int(percent)))
    display.card(d, (x, y, x + w, y + h), fill=(22, 32, 48), outline=(75, 95, 130), radius=h // 2)
    fill_w = max(4, int((w - 4) * percent / 100))
    d.rounded_rectangle((x + 2, y + 2, x + fill_w, y + h - 2), radius=max(2, h // 2 - 2), fill=color)


def render_brightness_popup(display, menu):
    # Draw a single composed frame: dim menu underneath + popup on top.
    # Do not call menu.render() here, otherwise the display alternates menu/popup.

    img = display.bg()
    d = ImageDraw.Draw(img)
    # Recreate menu background faintly so popup feels layered.
    d.text((28, 16), "DeskBuddy", font=display.font_medium, fill=(55, 150, 170))
    y = 72
    for i, (label, value) in enumerate(menu.items):
        selected = i == menu.index
        fill = (50, 30, 90) if selected else (6, 14, 26)
        display.card(d, (16, y, 224, y + 34), fill=fill, outline=(35, 65, 90), radius=12)
        d.text((30, y + 8), ("> " if selected else "  ") + label, font=display.font_small, fill=(150, 165, 185))
        y += 42

    # Popup
    display.card(d, (20, 92, 220, 220), fill=(10, 18, 34), outline=(90, 220, 255), radius=18)
    d.text((54, 112), "Brightness", font=display.font_medium, fill=(80, 230, 255))
    d.text((92, 148), f"{display.brightness_percent}%", font=display.font_big, fill=(255, 220, 90))
    draw_bar(d, display, 44, 194, 152, 16, display.brightness_percent, (255, 220, 90))
    d.text((32, 236), "Tap: change  Long: save", font=display.font_tiny, fill=(230, 240, 255))
    display.show(img)


def mem_info():
    total = available = 0
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    total = int(line.split()[1]) * 1024
                elif line.startswith("MemAvailable:"):
                    available = int(line.split()[1]) * 1024
    except Exception:
        pass
    used = max(0, total - available)
    return used, total


def fmt_mb(n):
    return f"{n / (1024 * 1024):.0f}MB"


def render_about(display):
    img = display.bg()
    d = ImageDraw.Draw(img)
    d.text((28, 18), "About", font=display.font_medium, fill=(80, 230, 255))
    d.text((28, 48), "DeskBuddy Pi", font=display.font_small, fill=(255, 220, 90))

    used_ram, total_ram = mem_info()
    ram_pct = int((used_ram / total_ram) * 100) if total_ram else 0

    try:
        du = shutil.disk_usage("/")
        used_store = du.used
        total_store = du.total
        store_pct = int((used_store / total_store) * 100) if total_store else 0
    except Exception:
        used_store = total_store = store_pct = 0

    display.card(d, (18, 86, 222, 154), fill=(8, 20, 38), outline=(40, 100, 150), radius=14)
    d.text((30, 98), f"RAM {ram_pct}%", font=display.font_small, fill=(255, 255, 255))
    d.text((30, 120), f"{fmt_mb(used_ram)} / {fmt_mb(total_ram)}", font=display.font_tiny, fill=(190, 210, 230))
    draw_bar(d, display, 30, 136, 168, 12, ram_pct, (100, 255, 150))

    display.card(d, (18, 170, 222, 238), fill=(8, 20, 38), outline=(40, 100, 150), radius=14)
    d.text((30, 182), f"Storage {store_pct}%", font=display.font_small, fill=(255, 255, 255))
    d.text((30, 204), f"{fmt_mb(used_store)} / {fmt_mb(total_store)}", font=display.font_tiny, fill=(190, 210, 230))
    draw_bar(d, display, 30, 220, 168, 12, store_pct, (255, 190, 70))

    d.text((30, 284), "Long: back to menu", font=display.font_tiny, fill=(255, 220, 90))
    display.show(img)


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
        ("Show Weather", "weather"),
        ("Brightness", "brightness"),
        ("About", "about"),
        ("Exit", "exit"),
    ])

    web = threading.Thread(target=start_portal, args=(display, photobooth), daemon=True)
    web.start()

    last_view = None
    last_second_tick = 0
    last_photo_tick = 0

    while state["running"]:
        try:
            event = touch.poll()

            # Brightness popup has priority.
            if state["brightness_popup"]:
                if event == "tap":
                    # Increase and wrap around so one option can control brightness.
                    if display.brightness_percent >= 100:
                        display.set_brightness(10)
                    else:
                        display.set_brightness(display.brightness_percent + 10)
                    render_brightness_popup(display, menu)
                    time.sleep(0.12)
                    continue
                elif event == "long":
                    state["brightness_popup"] = False
                    state["menu_open"] = True
                    menu.dirty = True
                    time.sleep(0.18)
                    continue
                else:
                    render_brightness_popup(display, menu)
                    time.sleep(0.1)
                    continue

            # About screen: long returns to menu.
            if state["about_open"]:
                if event == "long":
                    state["about_open"] = False
                    state["menu_open"] = True
                    menu.dirty = True
                    time.sleep(0.18)
                    continue
                render_about(display)
                time.sleep(0.5)
                continue

            # Menu behavior.
            if state["menu_open"]:
                if event == "tap":
                    menu.next()
                    menu.render()
                    time.sleep(0.12)
                    continue
                elif event == "long":
                    selected = menu.select()
                    if selected == "clock":
                        # Selecting Clock toggles Smart <-> Simple and returns to home clock.
                        style = clock.toggle_style()
                        display.boot_screen("Clock", style.title())
                        state["view"] = "clock"
                        state["menu_open"] = False
                        last_view = None
                    elif selected == "weather":
                        # Show Weather means 3-day forecast; long on that screen returns to menu.
                        state["view"] = "forecast"
                        state["menu_open"] = False
                        last_view = None
                    elif selected == "brightness":
                        state["brightness_popup"] = True
                        # Keep menu_open true underneath popup.
                        state["menu_open"] = True
                        render_brightness_popup(display, menu)
                    elif selected == "about":
                        state["about_open"] = True
                        state["menu_open"] = False
                        render_about(display)
                    elif selected == "exit":
                        state["view"] = "clock"
                        state["menu_open"] = False
                        last_view = None
                    time.sleep(0.18)
                    continue
                else:
                    menu.render()
                    time.sleep(0.05)
                    continue

            # Normal screens.
            if event == "tap":
                if state.get("view") == "photobooth":
                    # PhotoBooth must ignore single tap. Only long tap exits.
                    time.sleep(0.12)
                    continue
                else:
                    state["menu_open"] = True
                    menu.open()
                    menu.render()
                    time.sleep(0.12)
                    continue

            if event == "long":
                if state.get("view") == "clock":
                    state["view"] = "photobooth"
                    last_view = None
                    last_photo_tick = 0
                elif state.get("view") == "photobooth":
                    state["view"] = "clock"
                    last_view = None
                elif state.get("view") == "forecast":
                    # User requested long on weather forecast returns to menu options.
                    state["menu_open"] = True
                    menu.open()
                    menu.render()
                else:
                    state["menu_open"] = True
                    menu.open()
                    menu.render()
                time.sleep(0.18)
                continue

            view = state.get("view", "clock")
            if view != last_view:
                display.clear()
                last_view = view
                if view == "photobooth":
                    last_photo_tick = 0

            if view == "forecast":
                weather.render_forecast()
                time.sleep(0.5)
            elif view == "weather":
                weather.render()
                time.sleep(0.5)
            elif view == "photobooth":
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
            state["brightness_popup"] = False
            state["about_open"] = False
            last_view = None

    display.clear()


if __name__ == "__main__":
    main()
