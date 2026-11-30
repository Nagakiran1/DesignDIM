# Wirex ESP32-C3 Direct PWM Servo & Wi-Fi Control Setup

This setup connects two servos directly to an **ESP32-C3** (no external PCA9685/servo driver board) and controls them in **+ / − degree steps** or **direct angle** from a localhost React app over **Wi-Fi → Mosquitto MQTT → FastAPI WebSocket**.

---

## 1. ESP32-C3 Pinout (Direct PWM)

| Component | Wire Color | ESP32-C3 Pin | Power Supply | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Servo 1 (MG996R Linear Pusher)** | Signal (Orange/Yellow) | **GPIO 4** | — | Hardware LEDC PWM (`50 Hz`, `500–2500 µs`) |
| **Servo 2 (SG90 / MG90S Turret)** | Signal (Orange/Yellow) | **GPIO 5** | — | Hardware LEDC PWM (`50 Hz`, `500–2500 µs`) |
| **Servo 1 & 2 VCC** | Red | — | **External 5V–6V DC (≥ 3A)** | **Do NOT power MG996R from ESP32 3.3V or USB 5V** |
| **Common Ground** | Brown / Black | **GND** | **External PSU GND** | **Must tie ESP32-C3 GND and Servo PSU GND together** |

### Why GPIO 4 & GPIO 5?
- Safe hardware LEDC PWM pins on ESP32-C3.
- Avoids strapping pins (**GPIO 2, 8, 9**) so the servos do not twitch or block boot.
- Avoids USB Serial/JTAG pins (**GPIO 18, 19**).

---

## 2. Flash the ESP32-C3 Firmware

1. Open `firmware/Wirex_Servos_ESP32C3/Wirex_Servos_ESP32C3.ino` in Arduino IDE.
2. Install libraries via **Library Manager**:
   - `ESP32Servo`
   - `PubSubClient`
   - `ArduinoJson`
3. Update `ssid`, `password`, and `mqtt_server` (your Mac/host local IP) if needed.
4. Select **ESP32C3 Dev Module** (set **USB CDC On Boot: Enabled** for Serial Monitor) and upload.

---

## 3. Run the Localhost Control Stack

### Terminal 1 — Mosquitto MQTT Broker
```bash
mosquitto -c /Users/naga/Documents/projects/Sparks/Wirex/products/Wirex/software/mosquitto_local.conf -v
```

### Terminal 2 — FastAPI WebSocket ↔ MQTT Gateway
```bash
python3 /Users/naga/Documents/projects/Sparks/Wirex/products/Wirex/software/fastapi_server.py
```

### Terminal 3 — Wirex React Control App (`localhost`)
```bash
cd /Users/naga/Documents/projects/Sparks/Wirex/products/Wirex/software/WirexApp
npm install
npm run dev
```
Open the URL printed by Vite (e.g. `http://localhost:5173`) to nudge Servo 1 & Servo 2 in **−15°, −5°, −1°, +1°, +5°, +15°** steps or set any angle `0°–180°`.

