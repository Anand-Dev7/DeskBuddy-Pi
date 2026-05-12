# No physical touch/menu is used in this Raspberry Pi build.
# The web portal is the primary menu/control surface.

MODES = ["clock", "weather", "photobooth"]


def normalize_mode(mode):
    return mode if mode in MODES else "clock"
