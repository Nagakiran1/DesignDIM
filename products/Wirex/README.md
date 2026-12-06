# Wirex — 21-Switch Dual-Servo Groove & Push-Rack Controller

Wirex positions a rotating groove turret (**Servo 1**) to any of **21 discrete grooves (`#1`–`#21`)** and actuates a linear push rack (**Servo 2**) to feed/push at that groove.

---

## 1. Frozen Calibration Constants

- **Base / Center Position (Switch `#11`):** `1.0°`
- **Step Size ($\alpha$):** `6.0°`
- **Formula for Switch `N` (`1 … 21`):**
  $$\text{angle}(N) = 1.0^\circ + (N - 11) \times 6.0^\circ$$
- **Full 21-Switch Table:**

| Switch | Angle (`°`) | Raw Goal | Switch | Angle (`°`) | Raw Goal | Switch | Angle (`°`) | Raw Goal |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | `-59.0°` | `353` | **#8** | `-17.0°` | `592` | **#15** | `+25.0°` | `832` |
| **#2** | `-53.0°` | `387` | **#9** | `-11.0°` | `626` | **#16** | `+31.0°` | `866` |
| **#3** | `-47.0°` | `421` | **#10** | `-5.0°` | `660` | **#17** | `+37.0°` | `900` |
| **#4** | `-41.0°` | `455` | **#11 (Base)** | **`+1.0°`** | **`695`** | **#18** | `+43.0°` | `934` |
| **#5** | `-35.0°` | `489` | **#12** | `+7.0°` | `729` | **#19** | `+49.0°` | `968` |
| **#6** | `-29.0°` | `524` | **#13** | `+13.0°` | `763` | **#20** | `+55.0°` | `1003` |
| **#7** | `-23.0°` | `558` | **#14** | `+19.0°` | `797` | **#21** | `+61.0°` | `1037` |

---

## 2. Hardware & Pinout (ESP32-C3)

| Servo | Role | Protocol / Signal | ESP32-C3 Pin | Power |
| :--- | :--- | :--- | :--- | :--- |
| **Servo 1 — Groove Selector** | Rotates turret to Switch `#1–#21` | KPOWER 4-Wire UART (`115200` baud, `ID 1`) | **`GPIO 4`** (`RX ← White`), **`GPIO 5`** (`TX → Yellow`) | External `5.0–5.5 V` (`≥ 2 A`, `470–1000 µF` cap) |
| **Servo 2 — Push Rack** | Pushes `0° → 180°`, waits `2 s`, retracts `0°` | MG996R 3-Wire `50 Hz` PWM (`500–2500 µs`) | **`GPIO 6`** (`PWM`) | External `5.0–5.5 V` (`≥ 3 A` total) |

> [!WARNING]
> Always connect **External PSU `(-)` ↔ ESP32-C3 `GND` ↔ Servo `GND`**. Never power servos from ESP32-C3 `3.3V` or USB `5V`, and keep KPOWER supply ≤ `5.5 V` (max window `6.5 V`).

Wiring diagram: [docs/kpower_esp32c3_wiring.jpg](docs/kpower_esp32c3_wiring.jpg)

---

## 3. Automated Sequence per Switch (`#1`–`#21`)

1. Rotate **Servo 1 (KPOWER ID 1)** to `1.0° + (Switch - 11) × 6.0°`.
2. Push **Servo 2 (MG996R, `GPIO 6`)** to **`180°`**.
3. Wait **`2.0` seconds**.
4. Pull **Servo 2** back to **`0°`**.
5. Report live encoder position (`0x24`), load, voltage, and temperature.

---

## 4. Software & Firmware Layout

- **USB FastAPI Control App (`http://localhost:8002/`):** [software/kservo_fastapi_app.py](software/kservo_fastapi_app.py)
  - `GET /api/switches` — lists all 21 switches (`#1`–`#21`), angles, and raw targets.
  - `POST /api/switch/{1..21}` — triggers Switch `#N` (rotate + 2s push-rack cycle).
- **USB ESP32-C3 Firmware:** [firmware/Wirex_KServoBus_ESP32C3/Wirex_KServoBus_ESP32C3.ino](firmware/Wirex_KServoBus_ESP32C3/Wirex_KServoBus_ESP32C3.ino)
- **Taskmatrol-Ready Wi-Fi / MQTT / HTTP 21-Switch Firmware (Preliminary):** [firmware/Wirex_21Switch_ESP32C3/Wirex_21Switch_ESP32C3.ino](firmware/Wirex_21Switch_ESP32C3/Wirex_21Switch_ESP32C3.ino)
  - **MQTT Command (`wirex/switches/set`):** `{"switch_id": 1..21, "auto_push": true}`
  - **MQTT Status (`wirex/switches/status`):** `{"device_id": "wirex_21switch", "active_switch": 11, "base_deg": 1.0, "alpha_deg": 6.0, "actual_deg": 1.0}`
  - **HTTP Endpoints:** `GET /status`, `POST /switch?id=1..21`
- **Detailed Guide:** [docs/kpower_dual_servo_guide.md](docs/kpower_dual_servo_guide.md)
