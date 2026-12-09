# `filter-esp` — RAS Tank Filtration Controller

Documentation for **`filter-esp`**, the **Recirculating Aquaculture System (RAS) Crab Farming** tank filtration control box built around the **EasyElectronics ESP32 8-Channel Relay Board** and the 3D-printed enclosure ([bottom_case.stl](../../stl/bottom_case.stl) & [top_lid.stl](../../stl/top_lid.stl)).

> **Network & Remote Control:** Refer to [RelayCircuit/README.md](../../README.md) and [FarmServer/README.md](../../../FarmServer/README.md) for Farm Wi-Fi static IP setup (`192.168.1.50`), Tailscale Subnet Routing, Tasmota `PowerOnState 0` safety commands, and **Tasmotrol** Android app registration.

---

## 1. Hardware Summary

| Component | Quantity | Notes |
| :--- | :---: | :--- |
| **ESP32 8-Channel Relay Board** | 1 | Built-in ESP32 + 8 relays (`120 × 100 mm`) |
| **Mini Rocker Switches (KCD1-101)** | 8 | `19.2 × 13.0 mm` panel cutout; 4 on left, 4 on right |
| **M3 Screws** | 4 | Fastens top lid to bottom case (`3.4 mm` lid holes, `3.0 mm` pilot bosses) |
| **5V DC Power Supply** | 1 | Connects via front barrel jack cutout (`14 × 12 mm`) |

---

## 2. Relay & Rocker Switch Channel Mapping

Each of the 8 relays is paired with a dedicated manual rocker switch on the top lid (4 along the left edge, 4 along the right edge) for flexible manual override alongside ESP32 automation.

| Relay / Switch | Side | Assigned Load | Quantity | Notes |
| :---: | :---: | :--- | :---: | :--- |
| **CH 1 (SW 1)** | Left | **UV Light 1** | 1 | Dedicated switch for UV sterilizer #1 |
| **CH 2 (SW 2)** | Left | **UV Light 2** | 1 | Dedicated switch for UV sterilizer #2 |
| **CH 3 (SW 3)** | Left | **Aerator** | 1 | Oxygenation / air pump |
| **CH 4 (SW 4)** | Left | **Submersible Motor (Water Pump)** | 1 | Pushes water to the crab boxes |
| **CH 5 (SW 5)** | Right | **Light 1** | 1 | Tank / area lighting #1 |
| **CH 6 (SW 6)** | Right | **Light 2** | 1 | Tank / area lighting #2 |
| **CH 7 (SW 7)** | Right | **Drum Cleaning** | 1 | Drum filter cleaning motor / flush |
| **CH 8 (SW 8)** | Right | **Submersible Motor 2 (Recirculation)** | 1 | Recirculation water pump |

---

## 3. Enclosure Dimensions & Print Reference

- **Outer Footprint**: `128.8 × 108.8 mm`
- **Assembled Height**: `62.8 mm` (`50.4 mm` bottom case + `12.4 mm` top lid)
- **Estimated Filament (PLA)**: `~164.4 g` at 100% infill (`~110–130 g` at 15–20% infill)
- **Generator Script**: [generate_enclosure.py](../../scripts/generate_enclosure.py)


---

## 4. FarmServer Device Keys
- **Board 1 (Filtration & Tank):** `ESP_FILTER_01` (`192.168.0.50`)
- **Board 2 (Freezer & Aux):** `ESP_AUX_02` (`192.168.0.53`)
