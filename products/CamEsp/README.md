# CamEsp — ESP32-CAM (OV3660)

Preliminary hardware notes, pinout, and USB-to-TTL flashing setup for the **ESP32-CAM OV3660** camera module (ribbon cable marking: `OV3660`).

![ESP32-CAM OV3660 Board](./esp32_cam_board.jpg)

![ESP32-CAM Wiring Diagram](./wiring_diagram.jpg)

---

## 1. Pin Identification

Two rows of exposed header pins:

- **Top row (left to right):**
  `IO4` | `IO2` | `IO14` | `IO15` | `IO13` | `IO12` | `GND` | `5V`
- **Bottom row (left to right):**
  `3V3` | `IO16` | `IO0` | `GND` | `U0R` | `U0T` | `VCC` | `U0?` *(partially obscured — use clearly visible labels)*

---

## 2. USB-to-TTL Wiring

| USB-to-TTL | ESP32-CAM | Notes |
| :--- | :--- | :--- |
| **5V** | **5V** (top row) | Stable 5V supply required |
| **GND** | **GND** | Common ground |
| **TXD** | **U0R** (GPIO 3) | Crossed: TX → RX |
| **RXD** | **U0T** (GPIO 1) | Crossed: RX → TX |

> **Important:** `TXD` and `RXD` must be crossed (`TXD → U0R`, `RXD → U0T`).

---

## 3. Programming Mode

Connect one additional jumper **only while uploading firmware**:

- `IO0` → `GND`

---

## 4. Upload Procedure (Arduino IDE)

1. Connect `IO0` to `GND`.
2. Connect the USB-to-TTL converter to your computer.
3. Open **Arduino IDE**.
4. Select board: **AI Thinker ESP32-CAM** (compatible board variant).
5. Select the **COM / serial port**.
6. Set upload speed to **115200**.
7. Click **Upload**.
   - If it gets stuck at `Connecting...`, press **RESET** (if present) or briefly power-cycle the board.
8. After upload completes, **disconnect `IO0` from `GND`**.
9. Restart / power-cycle the board to run the firmware.

---

## 5. Pre-Power Voltage Check

Before connecting power, confirm your USB-to-TTL converter:
- **Converter chip:** CH340 / CP2102 / FT232 / Other
- **3.3V / 5V jumper:** Confirm voltage configuration

> **Caution:** The ESP32-CAM needs a **stable 5V supply**, while its **UART signals must use 3.3V logic**.


---

## 6. FarmServer Camera Keys
- **Shed Camera:** `ESP_CAM_SHED` (`192.168.0.54:81/stream`)
- **Main Door Camera:** `ESP_CAM_DOOR` (`192.168.0.55:81/stream`)
- **Room Camera:** `ESP_CAM_ROOM` (`192.168.0.56:81/stream`)
