import time


class TouchController:
    """GPIO17 touch sensor with only two events: tap and long.

    Important behavior:
    - A long press fires once while the finger is still held.
    - Releasing after a long press will NOT create a tap.
    - No double-tap logic exists.
    """
    def __init__(self, pin=17, long_seconds=0.60):
        self.pin = pin
        self.long_seconds = long_seconds
        self.available = False
        self.last_pressed = False
        self.down_at = 0.0
        self.long_fired = False
        self.release_block_until = 0.0

        try:
            from gpiozero import Button
            # TTP223 style modules normally go HIGH when touched.
            self.button = Button(pin, pull_up=False, bounce_time=0.08)
            self.available = True
            print(f"Touch enabled on GPIO{pin}: short tap + long tap only")
        except Exception as e:
            self.button = None
            print("Touch unavailable:", e)

    def poll(self):
        if not self.available:
            return None

        now = time.time()
        pressed = self.button.is_pressed
        event = None

        # New press
        if pressed and not self.last_pressed:
            self.down_at = now
            self.long_fired = False

        # Holding
        elif pressed and self.last_pressed:
            if not self.long_fired and (now - self.down_at) >= self.long_seconds:
                self.long_fired = True
                self.release_block_until = now + 0.35
                event = "long"

        # Released
        elif not pressed and self.last_pressed:
            press_time = now - self.down_at
            if not self.long_fired and now >= self.release_block_until and press_time < self.long_seconds:
                event = "tap"

        self.last_pressed = pressed
        return event
