import os
import socket
import time
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from .config_store import load_config, update_config


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class RawILI9341Device:
    """Simple raw ILI9341 SPI fallback driver."""
    def __init__(self, width=240, height=320, dc=25, rst=24, bl=18, speed=16000000):
        import spidev
        import lgpio
        self.width = width
        self.height = height
        self.dc = dc
        self.rst = rst
        self.bl = bl
        self.lgpio = lgpio
        self.chip = lgpio.gpiochip_open(0)
        self.spi = spidev.SpiDev()
        self.spi.open(0, 0)
        self.spi.max_speed_hz = speed
        self.spi.mode = 0
        # Do not claim BL here. Brightness/PWM is managed by DeskBuddyDisplay.
        # Claiming it in the raw driver causes "GPIO busy" when PWM starts.
        self._init()

    def _gpio(self, pin, val):
        try:
            self.lgpio.gpio_claim_output(self.chip, pin)
        except Exception:
            pass
        self.lgpio.gpio_write(self.chip, pin, val)

    def _cmd(self, v):
        self._gpio(self.dc, 0)
        self.spi.xfer2([v])

    def _data(self, arr):
        self._gpio(self.dc, 1)
        self.spi.xfer2(list(arr))

    def _init(self):
        self._gpio(self.rst, 1); time.sleep(.1)
        self._gpio(self.rst, 0); time.sleep(.1)
        self._gpio(self.rst, 1); time.sleep(.2)
        self._cmd(0x01); time.sleep(.15)
        self._cmd(0x11); time.sleep(.15)
        self._cmd(0x3A); self._data([0x55])
        self._cmd(0x36); self._data([0x48])
        self._cmd(0x29); time.sleep(.1)

    def _window(self, x0, y0, x1, y1):
        self._cmd(0x2A); self._data([x0 >> 8, x0 & 255, x1 >> 8, x1 & 255])
        self._cmd(0x2B); self._data([y0 >> 8, y0 & 255, y1 >> 8, y1 & 255])
        self._cmd(0x2C)

    def display(self, image):
        image = image.convert("RGB").resize((self.width, self.height))
        self._window(0, 0, self.width - 1, self.height - 1)
        self._gpio(self.dc, 1)
        pix = image.load()
        for y in range(self.height):
            row = bytearray()
            for x in range(self.width):
                r, g, b = pix[x, y]
                c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
                row.append((c >> 8) & 255)
                row.append(c & 255)
            if hasattr(self.spi, "writebytes2"):
                self.spi.writebytes2(row)
            else:
                self.spi.xfer2(list(row))


class DeskBuddyDisplay:
    def __init__(self):
        cfg = load_config()
        self.logical_width = int(cfg.get("display_width", 240))
        self.logical_height = int(cfg.get("display_height", 320))
        self.rotate_degrees = int(cfg.get("display_rotate_degrees", -90))
        self.backlight_gpio = int(cfg.get("backlight_gpio", 18))
        self.brightness_percent = int(cfg.get("brightness_percent", 85))
        self.width = self.logical_width
        self.height = self.logical_height
        self.device = None
        self.device_kind = "none"
        self.pwm = None
        self.font_big = self.font(46)
        self.font_medium = self.font(24)
        self.font_small = self.font(16)
        self.font_tiny = self.font(12)
        self.font_mono = self.font(18)
        self.init_display()
        self.init_brightness()

    def font(self, size):
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for p in paths:
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    def init_display(self):
        cfg = load_config()
        speed = int(cfg.get("spi_speed_hz", 16000000))
        print("Starting display init. Logical", self.logical_width, self.logical_height, "rotate", self.rotate_degrees)
        try:
            from luma.core.interface.serial import spi
            from luma.lcd.device import ili9341
            serial = spi(port=0, device=0, gpio_DC=25, gpio_RST=24, bus_speed_hz=speed)
            modes = [(240, 320, 0), (320, 240, 0), (320, 240, 1), (320, 240, 3)]
            for w, h, rot in modes:
                try:
                    print("Trying luma", w, h, rot)
                    self.device = ili9341(serial, width=w, height=h, rotate=rot)
                    self.device_kind = "luma"
                    print("Display initialized via luma:", self.device.width, self.device.height)
                    return
                except Exception as e:
                    print("Luma mode failed:", e)
        except Exception as e:
            print("Luma unavailable:", e)

        try:
            print("Trying raw ILI9341 fallback")
            self.device = RawILI9341Device(width=240, height=320, speed=speed, bl=self.backlight_gpio)
            self.device_kind = "raw"
            print("Display initialized via raw fallback")
        except Exception as e:
            print("Raw display failed:", e)
            self.device = None

    def init_brightness(self):
        try:
            from gpiozero import PWMLED
            self.pwm = PWMLED(self.backlight_gpio, frequency=1000)
            self.set_brightness(self.brightness_percent, save=False)
            print(f"Brightness PWM enabled on GPIO{self.backlight_gpio}")
        except Exception as e:
            print("PWM brightness unavailable; using software brightness dimming:", e)
            self.pwm = None
            # Do not claim the backlight GPIO as a plain LED here. If the pin is
            # busy, claiming it again makes PWM recovery harder. Software
            # brightness below still dims rendered frames even when hardware PWM
            # cannot control BL/LED.

    def set_brightness(self, percent, save=True):
        percent = max(0, min(100, int(percent)))
        self.brightness_percent = percent
        if self.pwm is not None:
            self.pwm.value = percent / 100.0
        if save:
            update_config(brightness_percent=percent)

    def brightness_up(self):
        self.set_brightness(min(100, self.brightness_percent + 15))
        return self.brightness_percent

    def brightness_down(self):
        self.set_brightness(max(10, self.brightness_percent - 15))
        return self.brightness_percent

    def _prepare_for_device(self, image):
        image = image.convert("RGB").resize((self.logical_width, self.logical_height))
        if self.pwm is None and self.brightness_percent < 100:
            factor = max(0.05, self.brightness_percent / 100.0)
            image = ImageEnhance.Brightness(image).enhance(factor)
        if self.rotate_degrees:
            image = image.rotate(self.rotate_degrees, expand=True)
        if self.device is not None:
            image = image.resize((self.device.width, self.device.height))
        return image

    def show(self, image):
        if self.device is None:
            print("Display not initialized; skipping frame")
            return
        try:
            self.device.display(self._prepare_for_device(image))
        except Exception as e:
            print("Display show failed:", e)

    def clear(self):
        self.show(Image.new("RGB", (self.width, self.height), "black"))

    def bg(self):
        img = Image.new("RGB", (self.width, self.height), "black")
        px = img.load()
        for y in range(self.height):
            for x in range(self.width):
                px[x, y] = (3 + y // 20, 8 + x // 18, 24 + y // 10)
        return img.filter(ImageFilter.GaussianBlur(0.3))

    def card(self, draw, box, fill=(12, 24, 45), outline=(50, 160, 220), radius=14):
        draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=1)

    def boot_screen(self, title="DeskBuddy", subtitle="Starting..."):
        img = self.bg()
        d = ImageDraw.Draw(img)
        self.card(d, (18, 78, 222, 222), fill=(8, 18, 34), outline=(90, 220, 255), radius=22)
        d.text((48, 120), title, font=self.font_medium, fill=(80, 230, 255))
        d.text((72, 158), subtitle, font=self.font_small, fill=(235, 245, 255))
        self.show(img)
        time.sleep(0.8)

    def error_screen(self, title, msg=""):
        img = Image.new("RGB", (self.width, self.height), (28, 0, 0))
        d = ImageDraw.Draw(img)
        d.text((20, 80), title, font=self.font_medium, fill=(255, 160, 160))
        d.text((20, 125), msg, font=self.font_small, fill=(255, 230, 230))
        self.show(img)

    def portal_hint(self):
        img = self.bg()
        d = ImageDraw.Draw(img)
        self.card(d, (12, 48, 228, 236), fill=(8, 18, 34), outline=(80, 220, 255), radius=18)
        d.text((32, 70), "Setup Portal", font=self.font_medium, fill=(80, 220, 255))
        d.text((28, 120), "Open in browser:", font=self.font_small, fill="white")
        d.text((28, 150), f"http://{local_ip()}:5000", font=self.font_small, fill=(255, 210, 90))
        d.text((28, 196), "Tap: menu", font=self.font_tiny, fill=(160, 190, 220))
        self.show(img)

    def brightness_screen(self):
        img = self.bg()
        d = ImageDraw.Draw(img)
        self.card(d, (18, 88, 222, 210), fill=(8, 18, 34), outline=(80, 220, 255), radius=18)
        d.text((48, 108), "Brightness", font=self.font_medium, fill=(80, 230, 255))
        d.text((88, 150), f"{self.brightness_percent}%", font=self.font_big, fill=(255, 220, 90))
        d.text((32, 232), "Use menu to adjust", font=self.font_tiny, fill=(170, 190, 220))
        self.show(img)
