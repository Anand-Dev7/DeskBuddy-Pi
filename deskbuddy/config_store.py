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
    "photo_interval_seconds": 10,
    "mode": "clock",
    "display_rotate": 0,
    "spi_port": 0,
    "spi_device": 0,
    "gpio_dc": 25,
    "gpio_rst": 24,
    "spi_speed_hz": 32000000,
    "backlight_gpio": 18,
    "brightness": 100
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
        print("Config load failed, using defaults:", exc)
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    with _lock:
        with CONFIG_FILE.open("w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
