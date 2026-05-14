from PIL import Image, ImageDraw, ImageOps, ImageEnhance
from .config_store import PHOTOS_DIR

# PhotoBooth now supports 15 uploaded image slots.
MAX_PHOTOS = 15

# Allow very large originals. The Pi will resize/crop them to display size.
Image.MAX_IMAGE_PIXELS = None


class PhotoBoothScreen:
    def __init__(self, display):
        self.display = display
        self.index = 0

    def photo_files(self):
        """Return only actual uploaded photos, in slot order."""
        out = []
        for i in range(1, MAX_PHOTOS + 1):
            for ext in ("jpg", "jpeg", "png"):
                p = PHOTOS_DIR / f"photo{i}.{ext}"
                if p.exists():
                    out.append(p)
                    break
        return out

    def save_uploaded_photo(self, file_storage, slot=None):
        """Save a large uploaded original as a fitted display-sized JPG."""
        if not file_storage or not file_storage.filename:
            return None

        if slot is None:
            used = {p.stem for p in self.photo_files()}
            slot = 1
            while slot <= MAX_PHOTOS and f"photo{slot}" in used:
                slot += 1

        slot = int(slot)
        if slot < 1 or slot > MAX_PHOTOS:
            raise ValueError("Photo slot must be between 1 and 15")

        # Remove previous image in this slot, regardless of extension.
        for ext in ("jpg", "jpeg", "png"):
            old = PHOTOS_DIR / f"photo{slot}.{ext}"
            if old.exists():
                old.unlink()

        target = PHOTOS_DIR / f"photo{slot}.jpg"

        # No artificial upload-size limit here. Pillow opens the original,
        # applies EXIF orientation, then crops/resizes to fit the display.
        img = Image.open(file_storage.stream)
        img = ImageOps.exif_transpose(img).convert("RGB")
        img = ImageOps.fit(
            img,
            (self.display.width, self.display.height),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        img = ImageEnhance.Sharpness(img).enhance(1.08)
        img.save(target, "JPEG", quality=94, optimize=True, progressive=False)
        return target

    def clear(self):
        for p in self.photo_files():
            try:
                p.unlink()
            except Exception:
                pass
        self.index = 0

    def render(self):
        files = self.photo_files()

        # Show this message only when there are truly zero uploaded images.
        if not files:
            img = self.display.bg()
            d = ImageDraw.Draw(img)
            d.text((28, 104), "Photo Booth", font=self.display.font_medium, fill=(80, 230, 255))
            d.text((24, 154), "No Images to show", font=self.display.font_small, fill="white")
            d.text((24, 184), "Upload from portal", font=self.display.font_small, fill=(255, 220, 90))
            self.display.show(img)
            return

        # If 5 images are uploaded, only those 5 images are cycled.
        self.index %= len(files)
        path = files[self.index]
        self.index = (self.index + 1) % len(files)

        try:
            img = Image.open(path)
            img = ImageOps.exif_transpose(img).convert("RGB")
            img = ImageOps.fit(
                img,
                (self.display.width, self.display.height),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )
            self.display.show(img)
        except Exception as e:
            img = self.display.bg()
            d = ImageDraw.Draw(img)
            d.text((20, 120), "Photo Error", font=self.display.font_medium, fill=(255, 120, 120))
            d.text((20, 160), str(e)[:30], font=self.display.font_tiny, fill="white")
            self.display.show(img)
