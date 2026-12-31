#!/usr/bin/env bash
set -euo pipefail

# Free /dev/ttyTHS1 from Jetson Linux serial console (nvgetty) so the GPS module can use it,
# and grant current user access to serial devices.
echo "Disabling nvgetty on /dev/ttyTHS1..."
sudo systemctl stop nvgetty || true
sudo systemctl disable nvgetty || true

echo "Adding ${USER} to dialout group..."
sudo usermod -aG dialout "${USER}"

echo "Setup complete. Please REBOOT the Jetson Nano for UART and group changes to take effect."
