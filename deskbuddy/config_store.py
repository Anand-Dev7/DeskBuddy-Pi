import json
from pathlib import Path
from threading import Lock

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = BASE_DIR / "config.json"
PHOTOS_DIR = BASE_DIR / "photos"
PHOTOS_DIR.mkdir(exist_ok=True)

DEFAULT_CONFIG = {
    "city": "Hyderabad",
    "country": "IN",
    "api_key": "51b0d52ef797830fc47dcc2d47eff0ff",
    "startup_view": "clock",
    "clock_style": "smart",
    "photo_interval_seconds": 10,
    "touch_gpio": 17,
    "backlight_gpio": 18,
    "brightness_percent": 85,
    "display_width": 240,
    "display_height": 320,
    "display_rotate_degrees": -90,
    "spi_speed_hz": 16000000,
    "use_12_hour": True,
    "portal_port": 5000
}

_lock = Lock()


def load_config():
    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG.copy())
        return DEFAULT_CONFIG.copy()
    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        cfg = DEFAULT_CONFIG.copy()
        cfg.update(data)
        return cfg
    except Exception as exc:
        print("Config load failed:", exc)
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    merged = DEFAULT_CONFIG.copy()
    merged.update(cfg or {})
    with _lock:
        with CONFIG_FILE.open("w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2)
    return merged


def update_config(**changes):
    cfg = load_config()
    cfg.update(changes)
    return save_config(cfg)
