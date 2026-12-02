#!/usr/bin/env bash
set -euo pipefail

SUBNET="${1:-192.168.1.0/24}"

echo "=== FarmServer Raspberry Pi Setup ==="
echo "Target farm Wi-Fi subnet: ${SUBNET}"
echo ""

echo "[1/4] Updating system packages..."
sudo apt-get update -y

echo "[2/4] Installing Tailscale..."
if ! command -v tailscale >/dev/null 2>&1; then
  curl -fsSL https://tailscale.com/install.sh | sh
else
  echo "Tailscale is already installed."
fi

echo "[3/4] Enabling IP forwarding for Tailscale Subnet Routing..."
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-tailscale.conf >/dev/null
echo 'net.ipv6.conf.all.forwarding = 1' | sudo tee -a /etc/sysctl.d/99-tailscale.conf >/dev/null
sudo sysctl -p /etc/sysctl.d/99-tailscale.conf

echo "[4/4] Starting Tailscale and advertising subnet ${SUBNET}..."
sudo tailscale up --advertise-routes="${SUBNET}"

echo ""
echo "=== Setup Complete ==="
echo "Next steps:"
echo "1. Open https://login.tailscale.com/admin/machines"
echo "2. Click '...' on this Raspberry Pi -> Edit route settings -> approve ${SUBNET}"
echo "3. Click '...' -> Disable key expiry (recommended for unattended farm Pi)"

