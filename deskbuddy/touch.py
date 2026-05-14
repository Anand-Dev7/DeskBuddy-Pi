import time

class TouchController:
    """GPIO17 touch sensor: tap=open/select, double tap=next, long press=back/menu."""
    def __init__(self, pin=17):
        self.pin = pin
        self.available = False
        self.last_pressed = False
        self.down_at = 0
        self.last_tap_at = 0
        self.pending_tap = False
        try:
            from gpiozero import Button
            self.button = Button(pin, pull_up=False, bounce_time=0.05)
            self.available = True
            print(f"Touch sensor enabled on GPIO{pin}")
        except Exception as e:
            self.button = None
            print("Touch unavailable:", e)

    def poll(self):
        if not self.available:
            return None
        now = time.time()
        pressed = self.button.is_pressed
        event = None
        if pressed and not self.last_pressed:
            self.down_at = now
        elif not pressed and self.last_pressed:
            duration = now - self.down_at
            if duration > 0.8:
                event = "long"
                self.pending_tap = False
            else:
                if now - self.last_tap_at < 0.35:
                    event = "double"
                    self.pending_tap = False
                    self.last_tap_at = 0
                else:
                    self.pending_tap = True
                    self.last_tap_at = now
        if self.pending_tap and now - self.last_tap_at > 0.36:
            event = "tap"
            self.pending_tap = False
        self.last_pressed = pressed
        return event
