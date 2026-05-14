#!/bin/bash
set -e
echo "Installing DeskBuddy Pi v2 - no virtualenv"
sudo apt update
sudo apt install -y python3 python3-pip python3-pil python3-flask python3-requests python3-spidev python3-lgpio python3-gpiozero fonts-dejavu-core
sudo python3 -m pip install --break-system-packages luma.lcd luma.core || true
sudo mkdir -p /opt/deskbuddy-pi
sudo cp -r . /opt/deskbuddy-pi/
sudo cp /opt/deskbuddy-pi/systemd/deskbuddy.service /etc/systemd/system/deskbuddy.service
sudo systemctl daemon-reload
sudo systemctl enable deskbuddy.service
sudo systemctl restart deskbuddy.service
echo "Done. Logs: journalctl -u deskbuddy.service -f"
