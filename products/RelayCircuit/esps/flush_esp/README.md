# `flush_esp` — RAS Box Water Flushing Controller

Documentation for **`flush_esp`**, the **Recirculating Aquaculture System (RAS) Crab Farming** ESP32 node responsible for flushing water from the crab boxes.

> **Network & Remote Control:** Refer to [RelayCircuit/README.md](../../README.md) and [FarmServer/README.md](../../../FarmServer/README.md) for Farm Wi-Fi static IP setup (`192.168.1.51`), Tailscale Subnet Routing, and remote control integration.

---

## 1. Hardware Summary

| Component | Quantity | Notes |
| :--- | :---: | :--- |
| **ESP32 Dev Board** | 1 | Drives flush valve servos & reads position feedback |
| **MG996R Servo Motor** | 1 | High-torque PWM servo for main flush/drain actuation |
| **Feedback Servo Motor** | 1 | Servo with analog/position feedback for closed-loop verification |

---

## 2. Folder Structure

- `scripts/`: Arduino/ESP32 sketches and servo calibration scripts for `flush_esp`.

