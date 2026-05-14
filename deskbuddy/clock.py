from datetime import datetime
from PIL import ImageDraw
from .display import local_ip
from .config_store import load_config, update_config
from .weather import WeatherService


class ClockScreen:
    def __init__(self, display, state=None):
        self.display = display
        self.state = state if state is not None else {}
        self.weather_service = WeatherService(self.state)

    def toggle_style(self):
        cfg = load_config()
        current = cfg.get("clock_style", "smart")
        new_style = "simple" if current == "smart" else "smart"
        update_config(clock_style=new_style)
        return new_style

    def render(self):
        cfg = load_config()
        style = cfg.get("clock_style", "smart")
        if style == "simple":
            self.render_simple()
        else:
            self.render_smart()

    def render_simple(self):
        cfg = load_config()
        now = datetime.now()
        h = now.hour
        ampm = "PM" if h >= 12 else "AM"
        hh = h % 12 or 12
        img = self.display.bg()
        d = ImageDraw.Draw(img)
        time_main = f"{hh:02d}:{now.minute:02d}"
        d.text((18, 82), time_main, font=self.display.font_big, fill=(255, 255, 255))
        d.text((184, 98), ampm, font=self.display.font_small, fill=(255, 135, 70))
        d.text((82, 150), f"{now.second:02d}", font=self.display.font_medium, fill=(255, 135, 70))
        d.text((58, 198), now.strftime("%a"), font=self.display.font_medium, fill=(40, 230, 130))
        d.text((42, 236), now.strftime("%d/%m/%Y"), font=self.display.font_small, fill=(240, 245, 255))
        d.text((24, 292), "Tap: menu  Long: PhotoBooth", font=self.display.font_tiny, fill=(145, 170, 200))
        self.display.show(img)

    def render_smart(self):
        cfg = load_config()
        self.weather_service.ensure_fetching_if_stale()
        w = self.state.get("last_weather") or {}
        now = datetime.now()
        city = cfg.get("city", "Hyderabad")
        country = cfg.get("country", "IN")
        h = now.hour
        ampm = "PM" if h >= 12 else "AM"
        hh = h % 12 or 12

        img = self.display.bg()
        d = ImageDraw.Draw(img)

        d.text((10, 10), w.get("city", city), font=self.display.font_small, fill=(90, 230, 255))
        self.display.card(d, (138, 6, 186, 32), fill=(25, 210, 120), outline=(25, 210, 120), radius=9)
        d.text((148, 11), country, font=self.display.font_tiny, fill=(0, 20, 10))
        d.text((194, 11), now.strftime("%a"), font=self.display.font_tiny, fill=(255, 230, 60))

        d.text((12, 62), f"{hh:02d}:{now.minute:02d}", font=self.display.font_big, fill=(255, 255, 255))
        self.display.card(d, (154, 70, 203, 108), fill=(0, 14, 60), outline=(0, 60, 120), radius=8)
        d.text((163, 77), f"{now.second:02d}", font=self.display.font_medium, fill=(255, 135, 70))
        d.text((208, 80), ampm, font=self.display.font_small, fill=(255, 135, 70))

        d.text((12, 136), now.strftime("%d/%m/%Y"), font=self.display.font_small, fill=(240, 245, 255))

        if w and not w.get("error"):
            # Condition badge / weather widget
            self.display.card(d, (154, 128, 232, 158), fill=(255, 255, 255), outline=(255, 255, 255), radius=10)
            d.text((162, 136), w.get("condition", "--")[:7], font=self.display.font_tiny, fill=(0, 0, 0))

            self.display.card(d, (10, 174, 112, 214), fill=(8, 20, 38), outline=(40, 100, 150), radius=12)
            d.text((20, 184), f"Temp {int(w.get('temp', 0))}°C", font=self.display.font_tiny, fill=(255, 255, 255))
            d.text((20, 200), f"Feels {int(w.get('feels', 0))}°C", font=self.display.font_tiny, fill=(255, 220, 90))

            self.display.card(d, (124, 174, 230, 214), fill=(8, 20, 38), outline=(40, 100, 150), radius=12)
            d.text((134, 184), f"Hum {int(w.get('humidity', 0))}%", font=self.display.font_tiny, fill=(130, 255, 170))
            d.text((134, 200), f"Wind {w.get('wind', 0)}", font=self.display.font_tiny, fill=(130, 255, 170))
        else:
            d.text((16, 182), "Weather loading...", font=self.display.font_small, fill=(255, 220, 90))

        if self.state.get("weather_fetching"):
            count = (int(datetime.now().timestamp() * 2) % 4) + 1
            dots = " ".join(["."] * count)
            d.text((96, 36), dots, font=self.display.font_small, fill=(255, 220, 90))

        self.display.card(d, (12, 228, 228, 270), fill=(8, 20, 38), outline=(38, 90, 130), radius=14)
        d.text((24, 238), "Portal", font=self.display.font_tiny, fill=(120, 230, 255))
        d.text((82, 238), f"{local_ip()}:5000", font=self.display.font_tiny, fill=(255, 220, 100))
        d.text((18, 292), "Tap: menu  Long: PhotoBooth", font=self.display.font_tiny, fill=(145, 170, 200))
        self.display.show(img)
