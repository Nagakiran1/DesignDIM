# IBeamCart — Assembly Guide

## 1. Pre-Assembly Prep
* **Verify I-Beam Dimensions**: Default CAD parameters target a **`55 mm` wide × `6 mm` thick** lower I-beam flange. If your beam differs, update `IBEAM_FLANGE_W`, `IBEAM_FLANGE_T`, and `IBEAM_WEB_T` in `cad/ibeam_cart.py` and re-run `python3 products/IBeamCart/cad/ibeam_cart.py`.
* **Test-Fit Bearings**: Ensure `M4 × 25 mm` bolts slide smoothly through the `4 mm` inner race of all **8× F624ZZ** bearings.

## 2. Assemble the 2-Piece TPU Drive Wheels (2×)
1. Press each `tpu_gripper_tyre_tpu.stl` (**TPU**) over `drive_wheel_hub_pla.stl` (**PLA+/PETG**), aligning the 12 internal splines. *(Optional: add a drop of cyanoacrylate glue on the splines for heavy loads.)*
2. Thread an `M3 × 6 mm` set screw into the radial hub hole.
3. Slide each wheel onto a `17HS4401S` `5 mm` D-shaft (`~12 mm` from the motor faceplate) and tighten the `M3` set screw firmly against the D-flat.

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
4. Bolt `dual_motor_housing_pla.stl` onto the `+Y` face of `right_carriage_pla.stl` using **4× M3 × 16 mm** screws + washers in the vertical preload slots. Press the housing upward so both **TPU gripper tyres** make firm, even contact with the underside of the I-beam flange, then tighten all 4 bolts.

## 6. Electrical Sync Check
* Connect both `17HS4401S` steppers to synchronized drivers (or parallel/mirrored stepper outputs) and verify both wheels rotate in the **same direction** before running under load.

