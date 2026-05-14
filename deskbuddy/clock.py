from datetime import datetime
from PIL import ImageDraw
from .display import local_ip
from .config_store import load_config

class ClockScreen:
    def __init__(self, display):
        self.display = display

    def render(self):
        cfg = load_config()
        now = datetime.now()
        img = self.display.bg(); d = ImageDraw.Draw(img)
        city = cfg.get("city", "Hyderabad")
        country = cfg.get("country", "IN")

        d.text((12, 10), city, font=self.display.font_small, fill=(90, 230, 255))
        self.display.card(d, (150, 6, 198, 32), fill=(25, 210, 120), outline=(25, 210, 120), radius=9)
        d.text((160, 11), country, font=self.display.font_tiny, fill=(0, 20, 10))
        d.text((204, 11), now.strftime("%a"), font=self.display.font_tiny, fill=(255, 230, 60))

        h = now.hour
        ampm = "PM" if h >= 12 else "AM"
        hh = h % 12 or 12
        time_main = f"{hh:02d}:{now.minute:02d}"
        sec = f"{now.second:02d}"

        d.text((14, 62), time_main, font=self.display.font_big, fill=(255, 255, 255))
        self.display.card(d, (156, 70, 205, 108), fill=(0, 14, 60), outline=(0, 60, 120), radius=8)
        d.text((165, 77), sec, font=self.display.font_medium, fill=(255, 135, 70))
        d.text((210, 80), ampm, font=self.display.font_small, fill=(255, 135, 70))

        d.text((12, 142), now.strftime("%d/%m/%Y"), font=self.display.font_small, fill=(240, 245, 255))
        self.display.card(d, (12, 178, 228, 248), fill=(8, 20, 38), outline=(38, 90, 130), radius=16)
        d.text((28, 194), "Portal", font=self.display.font_tiny, fill=(120, 230, 255))
        d.text((28, 216), f"{local_ip()}:5000", font=self.display.font_small, fill=(255, 220, 100))
        d.text((18, 282), "Tap: menu  •  Double tap: next", font=self.display.font_tiny, fill=(145, 170, 200))
        self.display.show(img)
