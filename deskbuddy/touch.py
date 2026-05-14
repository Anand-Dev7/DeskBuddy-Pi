import time


class TouchController:
    """GPIO touch sensor with ESP32-style events only: tap and long.

    - tap: short press/release
    - long: press and hold

    Double tap is intentionally removed because it was unreliable on the sensor.
    """
    def __init__(self, pin=17, long_seconds=0.85):
        self.pin = pin
        self.long_seconds = long_seconds
        self.available = False
        self.last_pressed = False
        self.down_at = 0.0
        self.long_fired = False

        try:
            from gpiozero import Button
            self.button = Button(pin, pull_up=False, bounce_time=0.06)
            self.available = True
            print(f"Touch sensor enabled on GPIO{pin}; events: tap, long")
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
            self.long_fired = False

        elif pressed and self.last_pressed:
            if not self.long_fired and (now - self.down_at) >= self.long_seconds:
                self.long_fired = True
                event = "long"

        elif not pressed and self.last_pressed:
            if not self.long_fired:
                event = "tap"

        self.last_pressed = pressed
        return event
