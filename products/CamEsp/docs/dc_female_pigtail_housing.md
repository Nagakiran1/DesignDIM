# Female DC 5.5 × 2.1 mm Pigtail Housing — CAD Reference

This document defines the standard mechanical dimensions and 3D-printed housing geometry for the **MAXXION 18 AWG DC Power Pigtail Female Plug (5.5 × 2.1 mm)** so it can be reused across multiple enclosures and STL files in this project.

## 1. Component Specifications
- **Connector Type**: Female DC barrel jack pigtail (5.5 mm outer barrel × 2.1 mm center pin)
- **Wire Gauge**: 18 AWG (red `+` / black `-`)
- **Measured Plug Body Diameter**: **11.0 mm**
- **Measured Plug Body Length**: **34.1 – 35.0 mm** (use **35.0 mm** nominal)

## 2. Housing & Clearance Parameters (FDM 3D Printing)
| Feature | Dimension | Notes |
|---|---|---|
| Inner channel width / bore | **11.6 mm** | 11.0 mm plug + 0.6 mm diametral clearance |
| Inner channel height | **12.0 mm** | Fits 11.0 mm plug + back-plate seating |
| Plug seating zone length | **35.0 mm** | Matches full female plug body |
| Rear wire-bend zone | **6.5 mm** | Space behind plug for 18 AWG wires to bend (flush with 43.5 mm ESP case) |
| Total internal cavity length | **41.5 mm** | `35.0 mm` plug + `6.5 mm` wire-bend space |
| Wall thickness | **2.0 mm** | Outer walls, top cover, and rear end-wall |
| Total external housing width | **13.6 mm** | `11.6 mm` inner + `2.0 mm` outer wall (shares `2.0 mm` inner separation wall) |
| Total external housing length | **43.5 mm** | `41.5 mm` cavity + `2.0 mm` rear wall (flush with ESP32-CAM case) |
| Total external housing height | **14.0 mm** | `12.0 mm` inner + `2.0 mm` top wall (ESP32-CAM case raised to match) |
| Front male plug entry hole | **Ø 7.4 mm** | `7.0 mm` nominal + `0.4 mm` clearance, centered in `2.0 mm` front wall |
| Outer M3 case/back-plate ears | **4 × (7 × 8 mm)** | 2 left + 2 right at `Y = 3..11 mm` & `30..38 mm`, Ø `3.4 mm` M3 hole (nut sits on top of `4 mm` case flange) |
| Side wall-mount ears | **2 × (7 × 8 mm)** | 1 left + 1 right at `Y = 16.5..24.5 mm` on back plate, Ø `4.2 mm` wall screw hole |
| ESP32-CAM top ventilation | **3 × (17 × 2.5 mm)** | Slices at `Y = 6..8.5`, `12..14.5`, `18..20.5 mm` (`X = 5..22 mm`), clear of camera lens |

## 3. Integration Guidelines for Other Enclosures
1. **External Entry**: Keep the front face (`35.0 mm` end) completely open flush with the outside of the enclosure so a male DC 5.5 × 2.1 mm plug can be inserted directly from outside.
2. **Compartment Separation**: Maintain a **2.0 mm** internal partition wall between the DC plug compartment and the main electronics (e.g., ESP32-CAM) compartment.
3. **Wire Pass-Through**: Route the 18 AWG red/black wires through the **10.0 mm** rear wire-bend zone into the electronics compartment.
4. **Back Cover**: Extend the enclosure's back plate over the DC compartment so the plug is captured cleanly from behind.

## 4. Reference Implementation
- Generator script: [add_dc_pigtail_housing.py](file:///Users/naga/Documents/projects/Sparks/Wirex/products/CamEsp/cad/add_dc_pigtail_housing.py)
- Updated case STL: [esp32-camera_case_with_dc_plug.stl](file:///Users/naga/Documents/projects/Sparks/Wirex/products/CamEsp/stl/esp32-camera_case_with_dc_plug.stl)
- Updated back plate STL: [esp32-back_plate_with_dc_plug.stl](file:///Users/naga/Documents/projects/Sparks/Wirex/products/CamEsp/stl/esp32-back_plate_with_dc_plug.stl)

