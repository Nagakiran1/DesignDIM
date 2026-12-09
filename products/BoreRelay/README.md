# `BoreRelay` — 4-Channel Relay & ESP32 Controller

Documentation, 3D-printable enclosure files, and ESP32 firmware for the **`BoreRelay`** 4-channel relay controller powered by a Hi-Link buck converter.

---

## 1. Hardware Summary

| Component | Dimensions | Quantity | Notes |
| :--- | :---: | :---: | :--- |
| **4-Channel Relay Module** | `91 × 33 mm` | 1 | Mounted on 4× M3 nut-and-bolt standoffs |
| **Hi-Link Buck Converter** | `40 × 24 mm` | 1 | Mounted on raised cradle (`7 mm` under-pin clearance for soldering) |
| **ESP32-C3 Dev Board** | — | 1 | Controls `GPIO 4, 5, 6, 7` (Active-HIGH) + Wi-Fi HTTP API |
| **M3 Nuts & Bolts** | `M3` | 10 | 4× for Relay PCB, 4× for Top Lid, 2× for Wall Mount (`93 mm` spacing) |

---

## 2. Folder Structure

- `scripts/bore_relay_esp32/bore_relay_esp32.ino`: ESP32 Arduino sketch (Wi-Fi + HTTP REST API for 4 relays).
- `STL/back_case.stl`: 3D-printable bottom/back enclosure (`105.8 × 77.8 × 32.4 mm`) with filament-saving floor/wall cutouts and 2× internal `93.0 mm` M3 wall-mount holes.
- `STL/top_lid.stl`: 3D-printable ventilated top lid (`105.8 × 77.8 × 2.4 mm` + `3.0 mm` alignment lip).
- `generate_case.py`: Parametric Python script used to generate `back_case.stl` and `top_lid.stl`.

---

## 3. ESP32 Pinout & Wiring

### Relay Signal Connections (Confirmed ESP32-C3 Pinout)
| Relay Channel | ESP32-C3 GPIO | Startup Behavior | Notes |
| :---: | :---: | :--- | :--- |
| `IN1` | `GPIO 4` | **ON immediately** at power-up | Active-HIGH (`RELAY_ACTIVE_LOW = false`) |
| `IN2` | `GPIO 5` | **ON after 3 seconds** | Active-HIGH (`RELAY_ACTIVE_LOW = false`) |
| `IN3` | `GPIO 6` | OFF (unused) | Active-HIGH |
| `IN4` | `GPIO 7` | OFF (unused) | Active-HIGH |

### Power & Grounding
1. **Hi-Link Buck Converter** (`40 × 24 mm`): Solder input/output wires to the bottom pins in-house. The `back_case.stl` cradle provides `7.0 mm` of clearance underneath.
2. **5V Rail**: Connect Hi-Link `+5V` output to the Relay Module `VCC` and ESP32 `VIN` / `5V` pin.
3. **Common Ground**: Connect Hi-Link `GND`, Relay Module `GND`, and ESP32 `GND` together.

---

## 4. Firmware & HTTP API

Open `scripts/bore_relay_esp32/bore_relay_esp32.ino` in Arduino IDE, update `WIFI_SSID` and `WIFI_PASS`, and flash to your ESP32.

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/status` | `GET` | Returns JSON with device IP and current state of all 4 relays |
| `/relay?ch=1&state=on` | `GET` | Set channel `1`–`4` to `on`, `off`, or `toggle` |
| `/all?state=off` | `GET` | Turn all 4 relays `on` or `off` |

---

## 5. 3D-Printed Enclosure & Assembly

- **Material**: PETG or ABS recommended (PLA works for indoor/low-heat use).
- **Infill**: `20%`–`30%`, `0.2 mm` layer height.
- **Assembly**:
  1. Seat the `91 × 33 mm` relay PCB onto the 4× M3 standoffs and secure with M3 bolts and nuts.
  2. Solder the Hi-Link converter pins and seat it into the `40 × 24 mm` raised cradle.
  3. Route external wires through the front terminal cutout (`50 × 12 mm`) and right-side cable slot (`20 × 12 mm`).
  4. Place `STL/top_lid.stl` on top (viewing window over the relays, ventilation louvers over the Hi-Link) and secure with 4× short `M3 × 10–12 mm` bolts and nuts at the corners.

