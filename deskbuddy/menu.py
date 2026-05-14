from PIL import ImageDraw

class MenuScreen:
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
        img = self.display.bg(); d = ImageDraw.Draw(img)
        d.text((24, 18), "DeskBuddy Menu", font=self.display.font_medium, fill=(80,230,255))
        y = 68
        for i, (label, value) in enumerate(self.items):
            selected = i == self.index
            fill = (120, 70, 210) if selected else (8, 20, 38)
            outline = (210, 170, 255) if selected else (40, 90, 130)
            self.display.card(d, (18, y, 222, y + 36), fill=fill, outline=outline, radius=12)
            d.text((34, y + 9), label, font=self.display.font_small, fill=(255,255,255))
            y += 44
        d.text((18, 292), "Tap: select • Double: next • Long: back", font=self.display.font_tiny, fill=(160,180,210))
        self.display.show(img)
        self.dirty = False
