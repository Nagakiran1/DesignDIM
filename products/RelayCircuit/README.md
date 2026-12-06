# RelayCircuit — RAS Crab Farming ESP32 Nodes & Enclosure

Hardware, 3D-printable enclosure, and ESP32 node documentation for the **Recirculating Aquaculture System (RAS) Crab Farming** setup, built around the **EasyElectronics ESP32 8-Channel Relay Board** (ESP-WROOM-32, `JQC-3FC(T73)DC05V` relays).

## Network, Firmware & Remote Control (Start Here)

All ESP nodes in `esps/` connect to the **Farm Wi-Fi** and are controlled remotely via the **Raspberry Pi (`FarmServer`)** using **Tailscale** and **Tasmotrol**:

- **Farm Wi-Fi & Static IPs:** Reserve fixed DHCP IPs on your farm router for the Raspberry Pi (`192.168.1.10`) and each ESP node (`192.168.1.50`–`.52`).
- **Remote Access (Tailscale Subnet Router):** The Raspberry Pi runs Tailscale as a subnet router (`192.168.1.0/24`) so your phone can reach every ESP's local IP from anywhere. See [FarmServer/README.md](../FarmServer/README.md) for the Pi setup script.
- **Firmware & App Protocol:** Relay nodes run **Tasmota** and are controlled from Android via **Tasmotrol** (direct HTTP over Tailscale). Always apply `PowerOnState 0` in the Tasmota console so relays stay OFF after a power cut.

### ESP Nodes (`esps/`)

| Node | Folder | Suggested IP | Purpose |
| :--- | :--- | :--- | :--- |
| `filter_esp` | [esps/filter_esp](esps/filter_esp/README.md) | `192.168.1.50` | 8-channel tank filtration, UV, aerator, lights & pumps |
| `flush_esp` | [esps/flush_esp](esps/flush_esp/README.md) | `192.168.1.51` | Crab box water flushing (MG996R + feedback servo) |
| `sensor_esp` | [esps/sensor_esp](esps/sensor_esp/README.md) | `192.168.1.52` | Water quality monitoring (pH, EC, NH₃) & cleaning servo |

## Hardware Specifications

- **Brand / Manufacturer:** EasyElectronics
- **Model:** ESP32 8-Channel Relay Module (`ESP-WROOM-32` + `CP2102`)
- **ASIN:** `B0CG7BXC8P`
- **Product Dimensions:** `10 x 12 x 5 cm` (`120 mm x 100 mm` PCB footprint)
- **Weight:** `100 g`

## Relay-to-GPIO Pin Mapping

| Relay | ESP32 GPIO |
| :---: | :--------: |
| **1** | `19` |
| **2** | `18` |
| **3** | `5` |
| **4** | `17` |
| **5** | `32` |
| **6** | `33` |
| **7** | `25` |
| **8** | `14` |

## Repository Structure

```text
RelayCircuit/
├── README.md
├── scripts/
│   └── generate_enclosure.py   # Parameterized binary STL generator
└── stl/
    ├── bottom_case.stl         # Bottom enclosure with standoffs & cutouts
    └── top_lid.stl             # Top lid with alignment tabs
```

## Enclosure Design

- **Outer Dimensions:** `128.8 mm (W) x 108.8 mm (D) x 40.8 mm (H)` (assembled)
- **Inner Cavity:** `124.0 mm x 104.0 mm` (`2.0 mm` clearance around the `120 x 100 mm` PCB)
- **Wall / Plate Thickness:** `2.4 mm`
- **Bottom Case (`stl/bottom_case.stl`):**
  - 4 corner PCB standoffs (`4.0 mm` height)
  - Front (`-Y`) centered `14 mm x 12 mm` cutout for the DC `+5V` barrel jack
  - Left (`-X`) and Right (`+X`) `84 mm x 14 mm` cutouts for the `NO / C / NC` relay screw terminals
- **Top Lid (`stl/top_lid.stl`):**
  - `10.0 mm` side skirt with `3.0 mm` inner alignment tabs

## Regenerating the STL Files

```bash
python3 scripts/generate_enclosure.py
```

## Recommended 3D Print Settings

- **Material:** PLA or PETG
- **Layer Height:** `0.2 mm`
- **Infill:** `20%`
- **Supports:** None required (print `bottom_case.stl` flat on base, `top_lid.stl` upside-down on top face)

