from pathlib import Path
from PIL import Image, ImageDraw, ImageOps, ImageEnhance

from .config_store import PHOTOS_DIR


class PhotoBooth:
    def __init__(self, display):
        self.display = display
        self.index = 0

    def photo_files(self):
        files = []
        for ext in ("*.jpg", "*.jpeg", "*.png"):
            files.extend(PHOTOS_DIR.glob(ext))
        return sorted(files)

    def save_uploaded_photo(self, file_storage):
        if not file_storage or not file_storage.filename:
            return None

        # Save as numbered JPG based on upload order/name.
        existing = self.photo_files()
        next_number = min(len(existing) + 1, 999)
        target = PHOTOS_DIR / f"photo{next_number}.jpg"

        img = Image.open(file_storage.stream).convert("RGB")
        img = ImageOps.fit(img, (240, 320), method=Image.LANCZOS)
        img = ImageEnhance.Sharpness(img).enhance(1.15)
        img.save(target, quality=88, optimize=True)
        return target

    def render_next(self):
        files = self.photo_files()
        img = Image.new("RGB", (self.display.width, self.display.height), (0, 0, 0))
        draw = ImageDraw.Draw(img)

        if not files:
            self.display.draw_header(draw, "PhotoBooth")
            draw.text((22, 125), "No photos uploaded", font=self.display.font_medium, fill=(255, 255, 255))
            draw.text((22, 160), "Use web portal", font=self.display.font_small, fill=(140, 220, 255))
            self.display.show(img)
            return

        self.index = self.index % len(files)
        path = files[self.index]
        self.index = (self.index + 1) % len(files)

        try:
            photo = Image.open(path).convert("RGB")
            photo = ImageOps.fit(photo, (self.display.width, self.display.height), method=Image.LANCZOS)
            self.display.show(photo)
        except Exception as exc:
            draw.text((15, 120), "Photo error", font=self.display.font_medium, fill=(255, 120, 120))
            draw.text((15, 160), str(exc)[:30], font=self.display.font_small, fill=(255, 220, 220))
            self.display.show(img)
