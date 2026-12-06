# CamEsp — Release v1.0

**Status:** Verified & Frozen (`2026-12-06`)  
**Hardware:** ESP32-CAM (`ESP32-D0WD-V3`, rev v3.1) + **OV3660** camera module  
**MAC:** `70:4b:ca:46:68:b4`  

---

## 1. What's Included in v1.0

- **Streaming Firmware:** [CamEsp_Stream.ino](firmware/CamEsp_Stream/CamEsp_Stream.ino)
  - Board FQBN: `esp32:esp32:esp32cam`
  - Camera config: `20 MHz` XCLK, `FRAMESIZE_QVGA`, `fb_count = 1`, `CAMERA_FB_IN_DRAM`
  - HTTP endpoints (port `80`):
    - `GET /stream` — MJPEG live stream
    - `GET /capture` — Single JPEG snapshot
    - `GET /status` — JSON health (`device`, `sensor`, `ip`, `rssi`)
  - **OTA Updates:** `ArduinoOTA` enabled (hostname: `camesp`, port `3232`)
- **Camera Test Firmware:** [CamEsp_Test.ino](firmware/CamEsp_Test/CamEsp_Test.ino)
- **FastAPI Uplift Service:** [cam_server.py](software/cam_server.py)
  - Endpoints: `GET /` (viewer), `GET /stream`, `GET /snapshot`, `GET /health`
- **Frozen Binaries:** `releases/v1.0/`
  - `CamEsp_Stream.ino.bootloader.bin`
  - `CamEsp_Stream.ino.partitions.bin`
  - `boot_app0.bin`
  - `CamEsp_Stream.ino.bin`

---

## 2. Power & Wiring Notes

- **Power:** Use a **dedicated 5V supply** on the **`5V`** pin (top row) and **`GND`**. Do **not** power Wi-Fi + camera solely from the CH340's `5V` pin (causes brownout).
- **Common Ground:** Share `GND` between the 5V supply, ESP32-CAM, and CH340 when using serial.
- **UART (for serial flashing / logs):** `TXD → U0R`, `RXD → U0T` (crossed).
- **Programming Mode:** Connect `IO0 → GND` and press **RESET** before flashing; **disconnect `IO0` from `GND`** and press **RESET** to run.

---

## 3. Recovery / Re-Flash v1.0 Anytime

### Option A: Flash Frozen Binaries via Serial (`115200` baud)
1. Connect `IO0 → GND` and press **RESET** on the ESP32-CAM.
2. Run:
```bash
PORT=$(ls /dev/cu.usbserial-* | head -n 1)
esptool.py --chip esp32 --port "$PORT" --baud 115200 write_flash -z \
  --flash_mode dio --flash_freq 80m --flash_size 4MB \
  0x1000  products/CamEsp/releases/v1.0/CamEsp_Stream.ino.bootloader.bin \
  0x8000  products/CamEsp/releases/v1.0/CamEsp_Stream.ino.partitions.bin \
  0xe000  products/CamEsp/releases/v1.0/boot_app0.bin \
  0x10000 products/CamEsp/releases/v1.0/CamEsp_Stream.ino.bin
```
3. Disconnect `IO0` from `GND` and press **RESET**.

### Option B: Run FastAPI Uplift Server
```bash
cd products/CamEsp/software
CAM_ESP_URL=http://192.168.0.235 uvicorn cam_server:app --host 0.0.0.0 --port 8011
```
Open **http://localhost:8011** in your browser.

