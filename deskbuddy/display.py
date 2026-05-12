import os
import socket
import time

from PIL import Image, ImageDraw, ImageFont

from .config_store import load_config

try:
    from luma.core.interface.serial import spi
    from luma.lcd.device import ili9341
    DISPLAY_AVAILABLE = True
except Exception as exc:
    print("Display libraries not available:", exc)
    DISPLAY_AVAILABLE = False


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class DeskBuddyDisplay:
    def __init__(self):
        self.cfg = load_config()
        self.width = 240
        self.height = 320
        self.device = None
        self.font_big = self.font(42)
        self.font_medium = self.font(22)
        self.font_small = self.font(15)
        self.font_tiny = self.font(12)
        self.init_display()

    def font(self, size):
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for p in candidates:
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    def init_display(self):
        if not DISPLAY_AVAILABLE:
            print("Display unavailable. Web portal still works.")
            return
        try:
            cfg = self.cfg
            serial = spi(
                port=int(cfg.get("spi_port", 0)),
                device=int(cfg.get("spi_device", 0)),
                gpio_DC=int(cfg.get("gpio_dc", 25)),
                gpio_RST=int(cfg.get("gpio_rst", 24)),
                bus_speed_hz=int(cfg.get("spi_speed_hz", 32000000)),
            )
            self.device = ili9341(
                serial,
                width=240,
                height=320,
                rotate=int(cfg.get("display_rotate", 0)),
            )
            self.width = self.device.width
            self.height = self.device.height
            print(f"ILI9341 initialized: {self.width}x{self.height}")
        except Exception as exc:
            print("Display init failed:", exc)
            self.device = None

    def show(self, image):
        if self.device:
            self.device.display(image)

    def blank(self):
        self.show(Image.new("RGB", (self.width, self.height), "black"))

    def gradient_bg(self):
        img = Image.new("RGB", (self.width, self.height), (4, 10, 24))
        px = img.load()
        for y in range(self.height):
            for x in range(self.width):
                r = 5 + int(20 * y / self.height)
                g = 10 + int(18 * x / self.width)
                b = 30 + int(35 * y / self.height)
                px[x, y] = (r, g, b)
        return img

    def draw_header(self, draw, title):
        draw.rounded_rectangle(
            (8, 8, self.width - 8, 42),
            radius=12,
            fill=(12, 26, 54),
            outline=(75, 210, 255),
        )
        draw.text((18, 15), title, font=self.font_small, fill=(225, 246, 255))

    def boot_animation(self):
        for frame in range(45):
            img = self.gradient_bg()
            draw = ImageDraw.Draw(img)
            cx = self.width // 2
            pulse = frame % 12
            color = (80 + pulse * 10, 210, 255)

            draw.rounded_rectangle((55, 58, 185, 162), radius=24, fill=(12, 28, 52), outline=color, width=3)
            draw.rectangle((48, 92, 55, 124), fill=(120, 90, 255))
            draw.rectangle((185, 92, 192, 124), fill=(120, 90, 255))
            draw.line((cx, 58, cx, 38), fill=(255, 190, 80), width=2)
            draw.ellipse((cx - 5, 30, cx + 5, 40), fill=(255, 190, 80))

            if frame % 28 in (0, 1, 2):
                draw.line((80, 105, 105, 105), fill=(255, 255, 255), width=3)
                draw.line((135, 105, 160, 105), fill=(255, 255, 255), width=3)
            else:
                draw.ellipse((78, 92, 106, 120), outline=(80, 230, 255), width=3)
                draw.ellipse((134, 92, 162, 120), outline=(80, 230, 255), width=3)
                draw.ellipse((88, 102, 96, 110), fill=(255, 255, 255))
                draw.ellipse((144, 102, 152, 110), fill=(255, 255, 255))

            draw.arc((92, 112, 148, 154), 25, 155, fill=(120, 255, 170), width=3)

            title = "DeskBuddy"
            bbox = draw.textbbox((0, 0), title, font=self.font_medium)
            draw.text(((self.width - (bbox[2] - bbox[0])) // 2, 206), title, font=self.font_medium, fill=(255, 255, 255))
            draw.text((68, 248), "Starting...", font=self.font_small, fill=(155, 220, 255))
            self.show(img)
            time.sleep(0.045)
