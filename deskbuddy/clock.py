from datetime import datetime
from PIL import ImageDraw

from .display import local_ip


def render_clock(display):
    img = display.gradient_bg()
    draw = ImageDraw.Draw(img)
    now = datetime.now()

    display.draw_header(draw, "DeskBuddy")

    time_text = now.strftime("%H:%M")
    date_text = now.strftime("%a, %d %b %Y")

    bbox = draw.textbbox((0, 0), time_text, font=display.font_big)
    tx = (display.width - (bbox[2] - bbox[0])) // 2
    draw.text((tx, 88), time_text, font=display.font_big, fill=(255, 255, 255))

    bbox = draw.textbbox((0, 0), date_text, font=display.font_small)
    dx = (display.width - (bbox[2] - bbox[0])) // 2
    draw.text((dx, 148), date_text, font=display.font_small, fill=(145, 205, 255))

    ip = local_ip()
    draw.rounded_rectangle((16, 240, display.width - 16, 296), radius=14, fill=(10, 28, 44), outline=(48, 120, 160))
    draw.text((28, 250), "Portal", font=display.font_tiny, fill=(120, 235, 255))
    draw.text((28, 270), f"http://{ip}:5000", font=display.font_small, fill=(255, 214, 120))

    display.show(img)
