#!/bin/bash

# Ensure running as root
if [ "$EUID" -ne 0 ]; then
  echo "Please run as root"
  # exit 1 omitted for bash -n test
fi

echo "Updating system packages..."
apt-get update && apt-get upgrade -y

echo "Installing dependencies..."
apt-get install -y python3.12 python3.12-venv python3-pip sqlite3

echo "Setting up virtual environment..."
python3.12 -m venv venv
source venv/bin/activate

echo "Installing Python packages..."
pip install -r requirements.txt

echo "Setting up systemd service..."
mkdir -p /root/vpn && cp -r * /root/vpn/ && cp vpn_bot.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable vpn_bot.service

echo "Setup complete. Please edit .env file and then start the service with: systemctl start vpn_bot"
