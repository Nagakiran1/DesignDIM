# StereoToF: AR0144 Stereo USB Camera + VL53L5CX ToF Housing

A 3D-printable two-piece clamshell housing (`bottom_case.stl` + `top_case.stl`) designed to host the **Waveshare AR0144 2MP Stereo USB Camera (A)** with a **SmartElex VL53L5CX Time-of-Flight (ToF) Imager** centered between the two stereo lenses.

![StereoToF Assembly Preview](images/assembly_preview.png)

## Key Design Features

1. **Waveshare AR0144 Stereo Camera Bay (`66.00 × 30.00 mm`)**:
   - `0.5 mm` radial PCB clearance (`67.00 × 31.00 mm` inner cavity).
   - 4× M3 standoffs at `60.00 × 24.00 mm` pitch with `4.0 mm` rear clearance for the USB Type-C body and rear lens screws.
   - Dual `Ø14.8 mm` front lens bezels at `52.00 mm` stereo baseline (`0.4 mm` radial clearance).
   - Bottom-center **USB Type-C** cable exit slot (`14.0 mm` wide).

2. **Centered SmartElex VL53L5CX ToF Bay (`25.40 × 25.40 mm`)**:
   - Mounted on a raised front bridge between the two stereo lenses (`9.0 mm` clear above AR0144 center SMD components).
   - Flush `26.00 × 26.00 × 5.20 mm` front pocket so the `63°` FoV clears both lens barrels.
   - 4× M2.5 pilot tap bores (`20.32 × 20.32 mm` pitch) + rear Qwiic/I2C cable pass-through slot.

3. **Clamshell Alignment & Mounting**:
   - `1.5 mm` stepped perimeter alignment lip between `bottom_case` and `top_case`.
   - 4× M3 socket head cap screws (DIN 912) clamp Top + AR0144 PCB + Bottom together.
   - `100%` flat `Z = 0` base with 2× integrated M3 side mounting tabs (`±42.0 mm`).

## Directory Structure

```text
StereoToF/
├── cad/
│   └── stereo_tof_case.py   # Parametric Manifold3D/Trimesh CAD generator & visualizer
├── docs/
│   └── bom.md               # Bill of Materials & fastener specs
├── images/
│   └── assembly_preview.png # 3-panel exploded, assembled & cutaway preview
├── stl/
│   ├── bottom_case.stl      # Watertight rear housing
│   └── top_case.stl         # Watertight front bezel + VL53L5CX bay
└── README.md
```

## Quick Start: Regenerating STLs

```bash
/usr/bin/python3 cad/stereo_tof_case.py
```

### STL Mesh Validation Status

| Part File | Status | Faces | Vertices | Connected Bodies | Volume ($\text{mm}^3$) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `bottom_case.stl` | **Watertight Manifold** | 3,536 | 1,766 | 1 | 11,741.0 |
| `top_case.stl` | **Watertight Manifold** | 4,888 | 2,424 | 1 | 16,486.0 |

