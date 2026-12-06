# Wirex Dual Servo Control Guide (KPOWER Serial Bus + MG996R PWM on ESP32-C3)

This guide documents the dual-servo hardware wiring, ESP32-C3 firmware, and FastAPI control application for Wirex, with frozen calibration defaults:
- **Starting / Base Angle (`base_deg`, Groove `#11`):** `1.0°`
- **Step Size (`alpha` / `step_size_deg`):** `6.0°`

---

## 1. Hardware Wiring & Pinout (ESP32-C3)

![ESP32-C3 KPOWER Serial Servo Wiring](kpower_esp32c3_wiring.jpg)

| Device | Wire / Signal | ESP32-C3 Pin | Power Supply | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **KPOWER 4-Wire Serial Servo (ID 1)** | White (`Servo TX`) | **`GPIO 4`** (`Serial1 RX`) | — | `115200` baud UART (direct if idle `≤ 3.6 V`; `1 kΩ + 2.2 kΩ` divider if `4.3–5 V`) |
| | Yellow (`Servo RX`) | **`GPIO 5`** (`Serial1 TX`) | — | Direct `3.3 V` TX connection |
| | Red (`+5V`) | — | **External 5 V PSU `(+)`** (`≥ 2 A`) | Add `470–1000 µF` + `100 nF` cap across Red/Black; **never** exceed `5.5 V` |
| | Black (`GND`) | **`GND`** | **External PSU `(-)`** | Common ground required |
| **MG996R 3-Wire Servo** | Orange/Yellow (`PWM`) | **`GPIO 6`** | — | `50 Hz`, 14-bit LEDC PWM (`500–2500 µs`) |
| | Red (`VCC`) | — | **External 5 V PSU `(+)`** | Total PSU `≥ 3 A` when running both servos |
| | Brown/Black (`GND`) | **`GND`** | **External PSU `(-)`** | Common ground required |

> [!WARNING]
> Never power either servo from the ESP32-C3 `3.3V` or USB `5V` pin, and always tie the external PSU `(-)` to ESP32-C3 `GND`.

---

## 2. Firmware (`Wirex_KServoBus_ESP32C3.ino`)

- **File:** `products/Wirex/firmware/Wirex_KServoBus_ESP32C3/Wirex_KServoBus_ESP32C3.ino`
- **Protocol:** Dynamixel-1.0 / AX-12 style UART (`115200` baud, `Serial1` on `GPIO 4 RX / GPIO 5 TX`, factory `ID 1`).
- **Travel & Encoder Mapping:**
  - Valid raw encoder range: `100 … 1279` (`0.1754°` per unit, `POS_MID = 689` = `0.0°`).
  - Position feedback is read live from register `0x24` via `status 1` (returns `goal`, `pos`, angle in degrees, `load`, voltage `V`, and temperature `°C`).
  - Note: The KPOWER servo auto-releases torque ~10 s after the last `WRITE`; `holdTick()` re-sends held goals every 3 s.
- **MG996R PWM (`GPIO 6`):**
  - `pwm <0..180>` maps `0..180` across `500–2500 µs` at `50 Hz` (`14-bit` LEDC).

---

## 3. Actuation Formula & 20-Step Absolute Grid (`3.2° + k × 5.9°`)

To prevent deadband/lag errors (`±0.3°–0.5°`) from accumulating across consecutive steps, every step index `k` (`-10` to `+10`) computes an **exact absolute target angle** first and only rounds when converting to raw motor encoder units:

$$\text{expected\_deg}(k) = 3.2 + k \times 5.9$$

$$\text{raw\_pos}(k) = \operatorname{clamp}\!\left(\operatorname{round}\!\left(689 + \frac{\text{expected\_deg}(k)}{0.1754}\right),\, 100,\, 1279\right)$$

### Step Table (`Base = 3.2°`, `α = 5.9°`)

| Step `k` | Expected Angle (`°`) | Raw Goal (`pos`) | Step `k` | Expected Angle (`°`) | Raw Goal (`pos`) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **`-10`** | `-55.80°` | `371` | **`+1`** | `+9.10°` | `741` |
| **`-9`** | `-49.90°` | `404` | **`+2`** | `+15.00°` | `775` |
| **`-8`** | `-44.00°` | `438` | **`+3`** | `+20.90°` | `808` |
| **`-7`** | `-38.10°` | `472` | **`+4`** | `+26.80°` | `842` |
| **`-6`** | `-32.20°` | `505` | **`+5`** | `+32.70°` | `875` |
| **`-5`** | `-26.30°` | `539` | **`+6`** | `+38.60°` | `909` |
| **`-4`** | `-20.40°` | `573` | **`+7`** | `+44.50°` | `943` |
| **`-3`** | `-14.50°` | `606` | **`+8`** | `+50.40°` | `976` |
| **`-2`** | `-8.60°` | `640` | **`+9`** | `+56.30°` | `1010` |
| **`-1`** | `-2.70°` | `674` | **`+10`** | `+62.20°` | `1044` |
| **`0` (Base)** | **`+3.20°`** | **`707`** | | | |

---

## 4. Running the FastAPI Control App

- **App File:** `products/Wirex/software/kservo_fastapi_app.py`
- **Start Command:**
  ```bash
  /Users/naga/Documents/projects/Sparks/Wirex/products/Wirex/software/.venv/bin/python \
    /Users/naga/Documents/projects/Sparks/Wirex/products/Wirex/software/kservo_fastapi_app.py
  ```
- **Localhost UI:** `http://localhost:8002/` (API docs at `http://localhost:8002/docs`)
- **Features:**
  - **21 Numbered Groove Buttons (`#1` to `#21`, left to right):** `Groove #11` is the `3.20°` base; `#1` is `−55.80°` and `#21` is `+62.20°` (`3.2 + (Groove − 11) × 5.9`).
  - **Automated 2-Servo Push Cycle (on by default):** Clicking any Groove `#1–#21` rotates **Servo 1 (KPOWER ID 1)** to that groove, pushes **Servo 2 (MG996R on GPIO 6)** to **180°**, waits **2.0 s**, and pulls **Servo 2** back to **0°**.
  - Live editable **Base (`3.2°`)** and **Alpha (`5.9°`)** inputs, `◀ Prev Groove` / `Next Groove ▶`, and custom angle move.
  - **Live Step Error & Average Correction Log:** Records `Groove`, `Expected`, `Actual` (from `0x24`), `Deviation (Expected − Actual)`, `Avg Correction`, `Avg Abs Deviation`, `Max Deviation`, and `Push Rack` status.

