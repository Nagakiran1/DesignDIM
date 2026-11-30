# IBeamCart — Assembly Guide

## 1. Pre-Assembly Prep
* **Verify I-Beam Dimensions**: Default CAD parameters target a **`55 mm` wide × `6 mm` thick** lower I-beam flange. If your beam differs, update `IBEAM_FLANGE_W`, `IBEAM_FLANGE_T`, and `IBEAM_WEB_T` in `cad/ibeam_cart.py` and re-run `python3 products/IBeamCart/cad/ibeam_cart.py`.
* **Test-Fit Bearings**: Ensure `M4 × 25 mm` bolts slide smoothly through the `4 mm` inner race of all **8× F624ZZ** bearings.

## 2. Assemble the GT2 Pulley + TPU Gripper Wheels (2×)
1. Stretch each `tpu_gt2_pulley_sleeve_tpu.stl` (**TPU**) over the flange of your aluminum GT2 pulley so it snaps into the toothed groove. *(Optional: add 2 drops of cyanoacrylate glue in the groove for `10 kg` loads.)*
2. Slide each pulley onto a `17HS4401S` `5 mm` D-shaft (`~12–16 mm` from the motor faceplate so the TPU ring aligns under the I-beam flange) and tighten the pulley's grub screws onto the `5 mm` D-flat.

## 3. Mount Motors into Single-Side Housing
1. Insert both **NEMA 17 (`17HS4401S`)** motors into `dual_motor_housing_pla.stl` with their `5 mm` shafts + TPU wheels pointing through the `22.4 mm` pilot bores.
2. Orient both motors identically (cables exiting toward the rear/bottom) so they rotate in the **same direction** to drive the cart.
3. Secure each motor with **4× M3 × 10 mm** screws.
4. Route the 4-wire harnesses through the rear slots and attach `housing_cover_pla.stl` with **4× M3 × 10 mm** screws.

## 4. Install F624ZZ Bearings on Left & Right Carriages
1. Press one `bearing_m3_sleeve_pla.stl` into the `4 mm` bore of each **F624ZZ** bearing (8× total) so `M3 × 25 mm` screws fit with zero radial play.
2. Insert **4× F624ZZ** into `left_carriage_pla.stl` (2× top fixed holes, 2× bottom slotted holes) with the **bearing flange facing outward** (`±Y` outer edge of the I-beam flange).
3. The `0.8 mm` axial bosses keep the outer race free—tighten `M3 × 25 mm` bolts + locknuts just enough to clamp the inner race while the bearing spins freely. Leave the bottom slotted bearings slightly loose for final beam adjustment.
4. Repeat for `right_carriage_pla.stl`.

## 5. Clamp onto the I-Beam & Set Preload
1. Hold `left_carriage_pla.stl` and `right_carriage_pla.stl` around the I-beam's lower flange so the 4 top bearings rest on top of the flange.
2. Bolt `center_payload_bridge_pla.stl` underneath both carriages using **8× M3 × 16 mm** screws.
3. Slide the 4 bottom F624ZZ bearings upward in their slots until they lightly contact the underside of the I-beam flange with zero wobble, then tighten their `M3` locknuts.
4. **Install Floating Motor Housing & Adjustable Springs:**
   * Bolt `dual_motor_housing_pla.stl` onto the `+Y` face of `right_carriage_pla.stl` using **4× M3 × 16 mm** screws + washers + **locknuts** in the `±3 mm` vertical float slots. **Do not over-tighten** — leave the locknuts just snug enough that the housing can slide `±3 mm` vertically on the slots.
   * Drop **2× M3 steel hex nuts** into the hex nut traps on top of the `8 mm` spring-preload shelf of `right_carriage_pla.stl` (`X = ±32 mm`).
   * Thread **2× M3 × 25/30 mm** steel screws upward from underneath through the captive `M3` nuts. Place a large `M3` washer (or `M3` + `M5` washer stack) and a **`10 × 25 mm` or `12 × 25 mm` Red/Green die spring** on each screw so the top of each spring seats into the `12.8 mm` circular pockets under `dual_motor_housing_pla.stl`.
   * **Tune tension for your load:** Tighten both bottom `M3` screws to compress the springs until the TPU wheels grip firmly without slipping, while still leaving `~2 mm` of spring travel to absorb beam bumps.
   * *(Optional)* Attach a counterweight to the `M3` lug on `left_carriage_pla.stl` (`-Y`) or under the spring shelf (`+Y`) to balance an off-center payload.

## 6. Electrical Sync Check
* Connect both `17HS4401S` steppers to synchronized drivers (or parallel/mirrored stepper outputs) and verify both wheels rotate in the **same direction** before running under load.

