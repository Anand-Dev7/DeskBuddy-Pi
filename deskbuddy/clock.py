from datetime import datetime
import math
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
        if cfg.get("clock_style", "smart") == "simple":
            self.render_simple()
        else:
            self.render_smart()

    # ---------------- Simple clock ----------------
    def render_simple(self):
        now = datetime.now()
        h = now.hour
        ampm = "PM" if h >= 12 else "AM"
        hh = h % 12 or 12

        img = self.display.bg()
        d = ImageDraw.Draw(img)
        d.text((18, 76), f"{hh:02d}:{now.minute:02d}", font=self.display.font_big, fill=(255, 255, 255))
        self.display.card(d, (153, 84, 204, 122), fill=(0, 42, 130), outline=(30, 100, 255), radius=8)
        d.text((163, 91), f"{now.second:02d}", font=self.display.font_medium, fill=(255, 135, 70))
        d.text((210, 93), ampm, font=self.display.font_small, fill=(255, 210, 90))
        d.text((80, 152), now.strftime("%a"), font=self.display.font_medium, fill=(60, 230, 130))
        d.text((42, 198), now.strftime("%d/%m/%Y"), font=self.display.font_small, fill=(240, 245, 255))
        d.text((22, 292), "Tap: menu  Long: PhotoBooth", font=self.display.font_tiny, fill=(145, 170, 200))
        self.display.show(img)

    # ---------------- Smart clock helpers ----------------
    def draw_weather_icon(self, d, x, y, condition):
        c = (condition or "").lower()
        if "rain" in c or "drizzle" in c:
            # cloud + rain
            d.ellipse((x + 4, y + 10, x + 26, y + 32), fill=(225, 235, 245))
            d.ellipse((x + 20, y + 4, x + 48, y + 32), fill=(225, 235, 245))
            d.ellipse((x + 40, y + 12, x + 62, y + 34), fill=(225, 235, 245))
            d.rounded_rectangle((x + 10, y + 22, x + 58, y + 38), radius=7, fill=(225, 235, 245))
            for dx in (14, 30, 46):
                d.line((x + dx, y + 46, x + dx - 5, y + 58), fill=(80, 210, 255), width=3)
        elif "cloud" in c or "haze" in c or "mist" in c or "fog" in c:
            d.ellipse((x + 4, y + 15, x + 28, y + 39), fill=(220, 230, 240))
            d.ellipse((x + 22, y + 7, x + 52, y + 39), fill=(220, 230, 240))
            d.ellipse((x + 42, y + 18, x + 66, y + 42), fill=(220, 230, 240))
            d.rounded_rectangle((x + 10, y + 29, x + 62, y + 46), radius=8, fill=(220, 230, 240))
            if "haze" in c or "mist" in c or "fog" in c:
                for yy in (52, 59, 66):
                    d.line((x + 8, y + yy, x + 64, y + yy), fill=(170, 180, 190), width=2)
        elif "storm" in c or "thunder" in c:
            d.ellipse((x + 5, y + 12, x + 28, y + 35), fill=(110, 120, 135))
            d.ellipse((x + 24, y + 5, x + 54, y + 36), fill=(110, 120, 135))
            d.rounded_rectangle((x + 10, y + 26, x + 60, y + 43), radius=7, fill=(110, 120, 135))
            d.polygon([(x + 34, y + 43), (x + 24, y + 64), (x + 36, y + 58), (x + 29, y + 74), (x + 52, y + 48), (x + 39, y + 53)], fill=(255, 230, 50))
        else:
            # sun / clear default
            cx, cy = x + 34, y + 34
            d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(255, 165, 40))
            d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(255, 230, 70))
            for i in range(8):
                a = i * math.pi / 4
                x1 = cx + int(math.cos(a) * 24)
                y1 = cy + int(math.sin(a) * 24)
                x2 = cx + int(math.cos(a) * 31)
                y2 = cy + int(math.sin(a) * 31)
                d.line((x1, y1, x2, y2), fill=(255, 230, 70), width=3)

    def draw_temp_widget(self, d, x, y, temp):
        # thermometer
        d.rounded_rectangle((x + 4, y, x + 13, y + 31), radius=5, fill=(255, 255, 255))
        d.ellipse((x, y + 26, x + 17, y + 43), fill=(255, 100, 80))
        d.rectangle((x + 7, y + 13, x + 10, y + 34), fill=(255, 100, 80))
        # animation-like bar
        d.rounded_rectangle((x + 34, y + 15, x + 108, y + 25), radius=5, fill=(65, 100, 115))
        fillw = max(6, min(70, int((float(temp) + 5) / 50 * 70)))
        d.rounded_rectangle((x + 36, y + 17, x + 36 + fillw, y + 23), radius=3, fill=(255, 140, 75))
        d.text((x + 118, y + 7), f"{int(float(temp))}°C", font=self.display.font_small, fill=(255, 255, 255))

    def draw_humidity_widget(self, d, x, y, humidity):
        # water drop
        d.ellipse((x + 1, y + 14, x + 23, y + 38), fill=(70, 255, 120))
        d.polygon([(x + 12, y), (x + 2, y + 20), (x + 23, y + 20)], fill=(70, 255, 120))
        d.text((x + 34, y + 13), f"{int(humidity)}%", font=self.display.font_small, fill=(255, 255, 255))

    # ---------------- Smart clock ----------------
    def render_smart(self):
        cfg = load_config()
        self.weather_service.ensure_fetching_if_stale()
        w = self.state.get("last_weather") or {}
        now = datetime.now()
        city = w.get("city") or cfg.get("city", "Hyderabad")
        country = (w.get("country") or cfg.get("country", "IN")).upper()
        condition = w.get("condition", "Haze") if not w.get("error") else "--"
        temp = w.get("temp", 0)
        feels = w.get("feels", 0)
        humidity = w.get("humidity", 0)
        wind = w.get("wind", 0)

        h = now.hour
        ampm = "PM" if h >= 12 else "AM"
        hh = h % 12 or 12

        img = self.display.bg()
        d = ImageDraw.Draw(img)

        # Header like ESP32 mock: city, country badge, weekday, feels
        d.text((10, 8), city[:11], font=self.display.font_medium, fill=(120, 235, 255))
        self.display.card(d, (134, 6, 186, 34), fill=(150, 255, 100), outline=(100, 230, 80), radius=9)
        d.text((148, 12), country[:2], font=self.display.font_small, fill=(0, 40, 10))
        d.text((194, 13), now.strftime("%a"), font=self.display.font_small, fill=(255, 230, 80))
        d.text((10, 39), f"Feels {int(float(feels))}°C", font=self.display.font_small, fill=(255, 255, 255))

        # Big 12-hour time with seconds box + AM/PM
        d.text((11, 76), f"{hh:02d}:{now.minute:02d}", font=self.display.font_big, fill=(255, 255, 255))
        self.display.card(d, (153, 85, 205, 123), fill=(0, 45, 145), outline=(30, 110, 255), radius=7)
        d.text((163, 91), f"{now.second:02d}", font=self.display.font_medium, fill=(255, 255, 255))
        d.text((211, 95), ampm, font=self.display.font_small, fill=(255, 220, 90))

        # Date
        d.text((14, 150), now.strftime("%d/%m/%Y"), font=self.display.font_medium, fill=(255, 255, 255))

        # Weather icon on right side above wind area
        self.draw_weather_icon(d, 158, 150, condition)

        # Temp, condition badge, humidity, wind like ESP32 layout
        self.draw_temp_widget(d, 30, 206, temp)
        self.display.card(d, (155, 222, 232, 252), fill=(255, 255, 255), outline=(255, 255, 255), radius=10)
        d.text((169, 229), condition[:7], font=self.display.font_small, fill=(0, 0, 0))
        self.draw_humidity_widget(d, 36, 258, humidity)
        d.text((126, 275), f"Wind:{int(float(wind))}m/s", font=self.display.font_small, fill=(110, 255, 120))

        # Fetch dots at top-center while refreshing every 5 minutes
        if self.state.get("weather_fetching"):
            count = (int(datetime.now().timestamp() * 2) % 4) + 1
            dots = " ".join(["."] * count)
            d.text((96, 42), dots, font=self.display.font_small, fill=(255, 220, 90))

        self.display.show(img)
