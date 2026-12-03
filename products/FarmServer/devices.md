# FarmServer Device Registry

Track your Raspberry Pi and ESP relay circuits here as you add them one by one.

## Network Info
- **Farm Wi-Fi SSID:** `<your-wifi-ssid>`
- **Router Subnet:** `192.168.1.0/24`
- **Raspberry Pi Local IP:** `192.168.1.10`
- **Raspberry Pi Tailscale IP:** `100.x.y.z`

## ESP Nodes (RAS Crab Farming)

| # | Device Name | Local IP | Role / Firmware | Relays / Actuators / Sensors | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `filter_esp` | `192.168.1.50` | Tasmota (HTTP / Tasmotrol) | CH1: UV Light 1, CH2: UV Light 2, CH3: Aerator, CH4: Submersible Motor, CH5: Light 1, CH6: Light 2, CH7: Drum Cleaning, CH8: Submersible Motor 2 | Pending |
| 2 | `flush_esp` | `192.168.1.51` | ESP32 (Tasmota / Custom) | MG996R Servo + Feedback Servo (Box Water Flushing) | Pending |
| 3 | `sensor_esp` | `192.168.1.52` | ESP32 (Tasmota / Custom) | pH, EC, NH₃ Sensors + Cleaning Servo | Pending |

