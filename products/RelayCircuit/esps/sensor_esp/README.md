# `sensor-esp` — RAS Water Quality & Servo Controller

Documentation for **`sensor-esp`**, the **Recirculating Aquaculture System (RAS) Crab Farming** water quality monitoring and sensor-cleaning ESP32 node.

> **Network & Remote Control:** Refer to [RelayCircuit/README.md](../../README.md) and [FarmServer/README.md](../../../FarmServer/README.md) for Farm Wi-Fi static IP setup (`192.168.1.52`), Tailscale Subnet Routing, and remote monitoring integration.

---

## 1. Hardware Summary

| Component | Quantity | Notes |
| :--- | :---: | :--- |
| **ESP32 Dev Board** | 1 | Reads water quality sensors & drives cleaning servo |
| **pH Sensor** | 1 | Analog / UART water pH probe |
| **Conductivity (EC) Sensor** | 1 | Salinity / electrical conductivity probe |
| **Ammonia (NH₃) Sensor** | 1 | Ammonia / ammonium monitoring |
| **Other Sensors** | — | Expandable (e.g., Water Temp DS18B20, Dissolved Oxygen) |
| **Servo Motor** | 1 | PWM-controlled cleaning / wiper actuator |

---

## 2. Folder Structure

- `scripts/`: Arduino/ESP32 sketches and calibration scripts for `sensor-esp`.


---

## 3. FarmServer Device Key
- **Water Quality & Cleaning Servo:** `ESP_SENSOR_01` (`192.168.0.52`)
