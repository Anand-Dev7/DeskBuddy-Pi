import time
import threading
from collections import defaultdict
from datetime import datetime

import requests
from PIL import ImageDraw
from .config_store import load_config


class WeatherService:
    def __init__(self, state):
        self.state = state
        self._lock = threading.Lock()

    def fetch_current(self):
        cfg = load_config()
        key = cfg.get("api_key", "")
        city = cfg.get("city", "Hyderabad")
        country = cfg.get("country", "IN")
        if not key:
            return {"error": "No API key"}
        try:
            r = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": f"{city},{country}", "appid": key, "units": "metric"},
                timeout=12,
            )
            r.raise_for_status()
            j = r.json()
            return {
                "city": j.get("name", city),
                "country": country,
                "temp": j.get("main", {}).get("temp", 0),
                "feels": j.get("main", {}).get("feels_like", 0),
                "humidity": j.get("main", {}).get("humidity", 0),
                "wind": j.get("wind", {}).get("speed", 0),
                "condition": j.get("weather", [{}])[0].get("main", "--"),
                "desc": j.get("weather", [{}])[0].get("description", "--"),
            }
        except Exception as e:
            return {"error": str(e)[:80]}

    def fetch_forecast(self):
        cfg = load_config()
        key = cfg.get("api_key", "")
        city = cfg.get("city", "Hyderabad")
        country = cfg.get("country", "IN")
        if not key:
            return {"error": "No API key", "days": []}
        try:
            r = requests.get(
                "https://api.openweathermap.org/data/2.5/forecast",
                params={"q": f"{city},{country}", "appid": key, "units": "metric"},
                timeout=12,
            )
            r.raise_for_status()
            j = r.json()
            grouped = defaultdict(list)
            for item in j.get("list", []):
                dt = datetime.fromtimestamp(item.get("dt", 0))
                day_key = dt.strftime("%Y-%m-%d")
                grouped[day_key].append(item)

            days = []
            today = datetime.now().strftime("%Y-%m-%d")
            for day_key in sorted(grouped.keys()):
                if day_key == today:
                    continue
                items = grouped[day_key]
                temps = [x.get("main", {}).get("temp", 0) for x in items]
                hums = [x.get("main", {}).get("humidity", 0) for x in items]
                winds = [x.get("wind", {}).get("speed", 0) for x in items]
                mid = min(items, key=lambda x: abs(datetime.fromtimestamp(x.get("dt", 0)).hour - 12))
                days.append({
                    "label": datetime.strptime(day_key, "%Y-%m-%d").strftime("%a"),
                    "min": min(temps),
                    "max": max(temps),
                    "humidity": sum(hums) / max(1, len(hums)),
                    "wind": sum(winds) / max(1, len(winds)),
                    "condition": mid.get("weather", [{}])[0].get("main", "--"),
                })
                if len(days) >= 3:
                    break
            return {"days": days}
        except Exception as e:
            return {"error": str(e)[:80], "days": []}

    def _worker(self):
        current = self.fetch_current()
        forecast = self.fetch_forecast()
        with self._lock:
            self.state["last_weather"] = current
            self.state["last_forecast"] = forecast
            self.state["last_weather_at"] = time.time()
            self.state["weather_fetching"] = False

    def ensure_fetching_if_stale(self):
        now = time.time()
        stale = (not self.state.get("last_weather")) or now - self.state.get("last_weather_at", 0) > 300
        if stale and not self.state.get("weather_fetching"):
            self.state["weather_fetching"] = True
            threading.Thread(target=self._worker, daemon=True).start()


class WeatherScreen:
    def __init__(self, display, state):
        self.display = display
        self.state = state
        self.service = WeatherService(state)

    def draw_fetch_dots(self, d):
        if not self.state.get("weather_fetching"):
            return
        count = (int(time.time() * 2) % 4) + 1
        text = " ".join(["."] * count)
        x = max(0, (self.display.width - len(text) * 10) // 2)
        d.text((x, 8), text, font=self.display.font_small, fill=(255, 220, 90))

    def render(self):
        self.service.ensure_fetching_if_stale()
        w = self.state.get("last_weather") or {"error": "Fetching weather..."}
        img = self.display.bg()
        d = ImageDraw.Draw(img)
        self.draw_fetch_dots(d)
        d.text((14, 32), "Weather", font=self.display.font_medium, fill=(80, 230, 255))

        if w.get("error"):
            d.text((18, 100), "Weather", font=self.display.font_small, fill=(255, 220, 90))
            d.text((18, 130), w["error"], font=self.display.font_tiny, fill=(255, 220, 220))
        else:
            d.text((16, 62), f"{w['city']}  {w['country']}", font=self.display.font_small, fill=(255, 255, 255))
            d.text((14, 102), f"{int(w['temp'])}°C", font=self.display.font_big, fill=(255, 220, 90))
            self.display.card(d, (134, 98, 228, 148), fill=(255, 255, 255), outline=(255, 255, 255), radius=12)
            d.text((146, 115), w["condition"][:8], font=self.display.font_small, fill=(0, 0, 0))
            self.display.card(d, (14, 178, 226, 258), fill=(8, 20, 38), outline=(40, 100, 150), radius=16)
            d.text((28, 194), f"Feels {int(w['feels'])}°C", font=self.display.font_small, fill=(230, 240, 255))
            d.text((28, 222), f"Humidity {int(w['humidity'])}%", font=self.display.font_small, fill=(130, 255, 170))
            d.text((28, 250), f"Wind {w['wind']} m/s", font=self.display.font_small, fill=(130, 255, 170))

        d.text((18, 292), "Tap: menu", font=self.display.font_tiny, fill=(145, 170, 200))
        self.display.show(img)

    def render_forecast(self):
        self.service.ensure_fetching_if_stale()
        fc = self.state.get("last_forecast") or {"days": [], "error": "Fetching forecast..."}
        img = self.display.bg()
        d = ImageDraw.Draw(img)
        self.draw_fetch_dots(d)
        d.text((18, 28), "3-Day Forecast", font=self.display.font_medium, fill=(80, 230, 255))

        if fc.get("error") and not fc.get("days"):
            d.text((18, 108), fc["error"], font=self.display.font_tiny, fill=(255, 220, 220))
        else:
            y = 76
            for day in fc.get("days", [])[:3]:
                self.display.card(d, (14, y, 226, y + 58), fill=(8, 20, 38), outline=(40, 100, 150), radius=14)
                d.text((28, y + 10), day["label"], font=self.display.font_small, fill=(255, 220, 90))
                d.text((78, y + 10), f"{int(day['min'])}-{int(day['max'])}°C", font=self.display.font_small, fill=(255, 255, 255))
                d.text((28, y + 34), day["condition"][:10], font=self.display.font_tiny, fill=(130, 255, 170))
                d.text((130, y + 34), f"W {day['wind']:.1f}", font=self.display.font_tiny, fill=(130, 255, 170))
                y += 68

        d.text((18, 292), "Tap: menu", font=self.display.font_tiny, fill=(145, 170, 200))
        self.display.show(img)
