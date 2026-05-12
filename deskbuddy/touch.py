class TouchController:
    """
    No-touch stub.

    Your ILI9341 module has no touch controller, so this class intentionally does
    nothing. It exists so the app can be extended later with buttons, rotary
    encoder, capacitive touch, or GPIO input without changing app.py structure.
    """

    def __init__(self, enabled=False):
        self.enabled = enabled

    def poll(self):
        return None
