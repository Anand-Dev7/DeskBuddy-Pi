# DeskBuddy Pi Modular Build

Raspberry Pi Zero 2 W + DietPi + ILI9341 240x320 SPI TFT.

This build uses **no virtual environment**. It runs directly with system Python and starts automatically using systemd.

## Expected structure

```txt
deskbuddy-pi/
├── app.py
├── config.json
├── requirements.txt
├── photos/
│   ├── photo1.jpg
│   ├── photo2.jpg
│   └── photo3.jpg
├── deskbuddy/
│   ├── __init__.py
│   ├── display.py
│   ├── clock.py
│   ├── menu.py
│   ├── weather.py
│   ├── photobooth.py
│   ├── portal.py
│   ├── touch.py
│   └── config_store.py
└── systemd/
    └── deskbuddy.service
```

## Enable SPI

```bash
sudo dietpi-config
# Advanced Options -> SPI -> Enable
sudo reboot
```

## Install

Copy/extract the folder to the Pi, then run:

```bash
cd /opt/deskbuddy-pi
sudo bash install.sh
```

## Manual run

```bash
cd /opt/deskbuddy-pi
python3 app.py
```

## Auto start service

```bash
sudo systemctl status deskbuddy.service
journalctl -u deskbuddy.service -f
```

## Web portal

Open:

```txt
http://<raspberry-pi-ip>:5000
```

Use the portal to change modes, upload photos, update weather config, and clear photos.


# DeskBuddy Pi v2

ESP32-style DeskBuddy port for Raspberry Pi Zero 2 W + ILI9341.

Features:
- GPIO17 touch menu
- Clock / Weather / PhotoBooth
- Flask setup portal similar to ESP32 flow
- Portrait display with -90 rotation default
- High-quality PhotoBooth: uploaded images are cropped/fitted to full 240x320 screen and saved as JPG files, not base64 strings
- No virtual environment

## Wiring
ILI9341: SCK GPIO11, MOSI GPIO10, CS GPIO8, DC GPIO25, RST GPIO24, BL 3.3V or GPIO18. Touch OUT to GPIO17.

## Test manually

```bash
cd ~/Desktop/deskbuddy-pi-v2
sudo python3 app.py
```

## Install autostart

```bash
cd ~/Desktop/deskbuddy-pi-v2
sudo bash install.sh
```

Portal: http://<pi-ip>:5000

Touch controls:
- Tap: open menu / select
- Double tap: next item or next view
- Long press: close menu
