# FarmServer

Raspberry Pi server and setup guide for controlling remote farm **Tasmota ESP relay circuits** over **Tailscale** using the **Tasmotrol** Android app.

## Architecture

```text
[Android Phone]
  ├── Tailscale App (ON)
  └── Tasmotrol App (connects to 192.168.1.x)
         │
    (Tailscale VPN)
         │
[Raspberry Pi - FarmServer]
  └── Tailscale Subnet Router (192.168.1.0/24)
         │
    (Farm Wi-Fi)
         │
[ESP Relay Circuits - Tasmota]
  ├── 192.168.1.50 (e.g., Borewell Pump)
  ├── 192.168.1.51 (e.g., Field 1 Valve)
  └── ...
```

---

## Step-by-Step Setup

### 1. Farm Wi-Fi & Static IPs
1. Check your farm router's local subnet (commonly `192.168.1.0/24` or `192.168.0.0/24`).
2. In your router's **DHCP Reservation / Static IP** settings, reserve fixed IPs for:
   - **Raspberry Pi:** e.g., `192.168.1.10`
   - **Each ESP Relay Board:** e.g., `192.168.1.50`, `192.168.1.51`, etc.
3. Track your added devices in [`devices.md`](./devices.md).

### 2. Raspberry Pi Setup (`FarmServer`)
1. Flash **Raspberry Pi OS Lite (64-bit)** and connect it to the farm Wi-Fi.
2. Copy this `FarmServer` folder to the Raspberry Pi (or clone it).
3. Run the setup script:
   ```bash
   chmod +x scripts/setup_pi.sh
   ./scripts/setup_pi.sh 192.168.1.0/24
   ```
   *(Replace `192.168.1.0/24` with your farm router's subnet if different.)*
4. **Approve the Subnet Route in Tailscale:**
   - Open the [Tailscale Admin Console](https://login.tailscale.com/admin/machines).
   - Click `...` on your Raspberry Pi -> **Edit route settings** -> enable your subnet -> **Save**.
   - Click `...` -> **Disable key expiry** so the Pi stays connected permanently.

### 3. ESP Relay Setup (Tasmota)
1. Flash each ESP8266/ESP32 board using the [Tasmota Web Installer](https://tasmota.github.io/install/) over USB.
2. Connect to the ESP's `tasmota-xxxx` Wi-Fi hotspot and enter your farm Wi-Fi credentials.
3. Open the ESP's local web UI (`http://192.168.1.5x`):
   - **Configuration -> Configure Module / Template:** Assign `Relay 1`, `Relay 2`, etc. to the board's GPIO pins.
   - **Configuration -> Configure Other:** Set a clear **Device Name** and **Friendly Name**.
4. Open **Console** on the ESP web UI and paste the safety commands from [`tasmota/console_commands.txt`](./tasmota/console_commands.txt).

### 4. Android Phone Setup (Tailscale + Tasmotrol)
1. Install **Tailscale** and **Tasmotrol** from the Google Play Store.
2. Open **Tailscale**, sign in with the same account, and turn it **ON**.
3. Open **Tasmotrol**, tap **+**, and add each ESP using its **local farm IP** (e.g., `192.168.1.50`).

---

## Daily Usage
1. Turn on **Tailscale** on your phone.
2. Open **Tasmotrol** to view live status/metrics and control your farm relays.

