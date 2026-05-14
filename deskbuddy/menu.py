from PIL import ImageDraw


class MenuScreen:
    """ESP32-style touch menu.

    Tap while menu is open: move to next item.
    Long press while menu is open: select highlighted item.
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
        d.text((24, 16), "DeskBuddy Menu", font=self.display.font_medium, fill=(80, 230, 255))

        y = 58
        visible = self.items[:5]
        # keep selected visible by sliding window
        if self.index >= 5:
            start = self.index - 4
            visible = self.items[start:start + 5]
        else:
            start = 0

        for offset, (label, value) in enumerate(visible):
            i = start + offset
            selected = i == self.index
            fill = (120, 70, 210) if selected else (8, 20, 38)
            outline = (210, 170, 255) if selected else (40, 90, 130)
            self.display.card(d, (18, y, 222, y + 36), fill=fill, outline=outline, radius=12)
            d.text((34, y + 9), label, font=self.display.font_small, fill=(255, 255, 255))
            y += 43

        d.text((18, 286), "Tap: next", font=self.display.font_tiny, fill=(160, 180, 210))
        d.text((122, 286), "Long: select", font=self.display.font_tiny, fill=(255, 220, 90))
        self.display.show(img)
        self.dirty = False
