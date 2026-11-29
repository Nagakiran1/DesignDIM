# IBeamCart — Bill of Materials (BOM)

## Actuators & Drive
1. **2× NEMA 17 Stepper Motor (`17HS4401S`)** — `42 × 42 × 40 mm`, `5 mm` D-shaft, `1.8°` step, `1.5–1.7 A`, `~42–43 N·cm` holding torque, 4-wire bipolar.
2. **Stepper Driver(s)** — `2× TMC2209` / `DRV8825` / `A4988` (wired in sync for dual-motor drive) + controller (Arduino/ESP32) + `12–24 V` DC power supply.

## Bearings
3. **8× F624ZZ Flanged Ball Bearings** — `4 mm` ID (`M4`), `13–15 mm` OD (`15 mm` flange), `5 mm` width (4× Top load-bearing + 4× Bottom anti-tip).

## 3D Printed Parts
*Rigid parts (`_pla.stl`): **PLA+** or **PETG** (`0.2 mm` layer height, `35–40%` gyroid infill, `4` perimeters).*
1. `stl/left_carriage_pla.stl` (1×) — Idler-side bearing saddle.
2. `stl/right_carriage_pla.stl` (1×) — Motor-side bearing saddle with preload slots.
3. `stl/center_payload_bridge_pla.stl` (1×) — Under-beam structural bridge + M6 payload clevis.
4. `stl/dual_motor_housing_pla.stl` (1×) — Single-side dual NEMA 17 enclosure.
5. `stl/housing_cover_pla.stl` (1×) — Ventilated rear motor cover.
6. `stl/drive_wheel_hub_pla.stl` (2×) — Rigid `5 mm` D-shaft hub with 12 outer splines.
7. `stl/bearing_m3_sleeve_pla.stl` (8×) — `M3`-to-`4 mm` bushing sleeve for F624ZZ bearings.

*Flexible gripper parts (`_tpu.stl`): **TPU 95A** (or 85A, `0.2 mm` layer height, `100%` infill or `4` perimeters).*
8. `stl/tpu_gripper_tyre_tpu.stl` (2×) — `26 mm` OD ribbed high-friction tyre sleeve.

## Fasteners & Hardware (100% M3 Screws!)
1. **8× M3 × 25 mm** Socket Head Cap Screws + **8× M3 Locknuts** — F624ZZ bearing axles (with `bearing_m3_sleeve_pla.stl`).
2. **8× M3 × 16 mm** Socket Head Cap Screws — Bolting `left_carriage_pla` & `right_carriage_pla` to `center_payload_bridge_pla`.
3. **4× M3 × 16 mm** Socket Head Cap Screws + **4× M3 Washers + 4× M3 Locknuts** — Guide pins in `right_carriage_pla` `±3 mm` float slots (leave slightly loose so `dual_motor_housing_pla` floats on the springs).
4. **2× M3 × 25 mm (or M3 × 30 mm) Steel Screws** + **2× M3 Steel Hex Nuts** + **2× M3 Washers** + **2× Heavy-Duty Die Springs (`10 × 25 mm` or `12 × 25 mm`, Red/Medium-Heavy or Green/Heavy)** — Adjustable upward spring preload under `dual_motor_housing_pla` (rated for `10 kg+` compression; steel M3 nuts sit in the hex traps on `right_carriage_pla`).
5. **8× M3 × 10 mm** Socket Head Cap Screws — Mounting 2× NEMA 17 motors to `dual_motor_housing_pla`.
6. **4× M3 × 10 mm** Socket Head Cap Screws — Attaching `housing_cover_pla`.
7. **2× M3 × 6 mm** Set Screws (or M3 × 6 mm Socket Head) — Locking `drive_wheel_hub_pla` onto `5 mm` motor D-shafts.
8. **Payload & Counterweight Mounts**: `6.4 mm` center clevis on `center_payload_bridge_pla` + `3.4 mm` (`M3`) counterweight lugs on both `left_carriage_pla` (`-Y`) and `right_carriage_pla` (`+Y`).

