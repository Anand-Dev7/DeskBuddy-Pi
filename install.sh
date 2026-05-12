#!/bin/bash
set -e

echo "DeskBuddy Pi installer - no virtualenv"
echo "Make sure SPI is enabled in dietpi-config: Advanced Options -> SPI -> Enable"

sudo apt update
sudo apt install -y python3 python3-pip python3-pil python3-flask python3-requests python3-spidev python3-rpi.gpio fonts-dejavu-core

if pip3 install luma.lcd luma.core; then
  echo "Installed luma packages"
else
  echo "Retrying with --break-system-packages"
  pip3 install --break-system-packages luma.lcd luma.core
fi

sudo mkdir -p /opt/deskbuddy-pi
sudo cp -r . /opt/deskbuddy-pi/
sudo cp /opt/deskbuddy-pi/systemd/deskbuddy.service /etc/systemd/system/deskbuddy.service
sudo systemctl daemon-reload
sudo systemctl enable deskbuddy.service
sudo systemctl restart deskbuddy.service

echo "DeskBuddy Pi installed and started."
echo "Logs: journalctl -u deskbuddy.service -f"
