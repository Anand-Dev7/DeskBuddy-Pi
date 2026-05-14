from PIL import ImageDraw


class MenuScreen:
    """ESP32-like touch menu.

    Normal screen:
      tap opens menu
    Menu screen:
      tap = next option
      long = select option
    """
    def __init__(self, display, items):
        self.display = display
        self.items = items
        self.index = 0
        self.dirty = True

    def open(self):
        self.index = 0
        self.dirty = True

    def next(self):
        self.index = (self.index + 1) % len(self.items)
        self.dirty = True

    def select(self):
        return self.items[self.index][1]

    def render(self):
        if not self.dirty:
            return

        img = self.display.bg()
        d = ImageDraw.Draw(img)
        d.text((22, 14), "DeskBuddy Menu", font=self.display.font_medium, fill=(80, 230, 255))

        # Sliding window of 5 items.
        start = 0 if self.index < 5 else self.index - 4
        visible = self.items[start:start + 5]
        y = 58
        for offset, (label, value) in enumerate(visible):
            i = start + offset
            selected = i == self.index
            fill = (120, 70, 210) if selected else (8, 20, 38)
            outline = (230, 190, 255) if selected else (40, 90, 130)
            self.display.card(d, (16, y, 224, y + 36), fill=fill, outline=outline, radius=12)
            prefix = "> " if selected else "  "
            d.text((28, y + 8), prefix + label, font=self.display.font_small, fill=(255, 255, 255))
            y += 43

        d.text((18, 286), "Tap: next", font=self.display.font_tiny, fill=(160, 180, 210))
        d.text((122, 286), "Long: select", font=self.display.font_tiny, fill=(255, 220, 90))
        self.display.show(img)
        self.dirty = False
