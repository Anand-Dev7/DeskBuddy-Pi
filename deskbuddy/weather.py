import time
import requests
from PIL import ImageDraw

from .config_store import load_config


def fetch_weather():
    cfg = load_config()
    city = cfg.get("city", "Hyderabad")
    country = cfg.get("country", "IN")
    api_key = cfg.get("api_key", "")

    if not api_key:
        return {"error": "No API key"}

    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": f"{city},{country}", "appid": api_key, "units": "metric"},
            timeout=8,
        )
        r.raise_for_status()
        data = r.json()
        return {
            "city": data.get("name", city),
            "temp": data.get("main", {}).get("temp"),
            "humidity": data.get("main", {}).get("humidity"),
            "desc": data.get("weather", [{}])[0].get("description", ""),
            "wind": data.get("wind", {}).get("speed"),
        }
    except Exception as exc:
        return {"error": str(exc)}


def render_weather(display, state):
    now = time.time()
    if not state.get("last_weather") or now - state.get("last_weather_at", 0) > 900:
        state["last_weather"] = fetch_weather()
        state["last_weather_at"] = now

    w = state["last_weather"]
    img = display.gradient_bg()
    draw = ImageDraw.Draw(img)
    display.draw_header(draw, "Weather")

    if w.get("error"):
        draw.text((18, 90), "Weather error", font=display.font_medium, fill=(255, 120, 120))
        draw.text((18, 125), w["error"][:28], font=display.font_small, fill=(255, 210, 210))
    else:
        draw.text((18, 78), w.get("city", ""), font=display.font_medium, fill=(255, 255, 255))
        draw.text((18, 120), f"{w.get('temp', '--')}°C", font=display.font_big, fill=(255, 214, 120))
        draw.text((18, 190), w.get("desc", "").title(), font=display.font_small, fill=(150, 220, 255))
        draw.text((18, 220), f"Humidity: {w.get('humidity', '--')}%", font=display.font_small, fill=(210, 230, 255))
        draw.text((18, 245), f"Wind: {w.get('wind', '--')} m/s", font=display.font_small, fill=(210, 230, 255))

    display.show(img)
