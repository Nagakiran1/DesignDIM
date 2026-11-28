# IBeamCart (PRD-003)

**3D-Printable I-Beam Hanging Cart with Single-Side Dual NEMA 17 TPU Gripper Drive & Top/Bottom F624ZZ Bearings**

![IBeamCart Assembly Preview](images/assembly_isometric.png)

![IBeamCart Cross Section](images/drive_cross_section.png)

## Key Features
1. **Symmetric Top & Bottom F624ZZ Capture (`8×` Bearings)**:
   - 4× top `F624ZZ` flanged bearings carry the hanging payload on top of the I-beam's lower flange.
   - 4× bottom `F624ZZ` bearings (with `±1.5 mm` vertical preload slots) prevent tipping or twist from the single-sided motor mass.
   - Built-in `0.8 mm` axial standoffs clamp only the `4 mm` inner race so the outer race and flange spin freely.
2. **Single-Side Dual NEMA 17 (`17HS4401S`) Under-Flange Housing**:
   - Both `42 × 42 × 40 mm` stepper motors sit in-line on one side (`+Y`) below the lower flange, avoiding any collision with the I-beam web or upper flange.
   - Vertical `±2 mm` preload slots let you dial in upward TPU contact pressure against the underside of the flange.
3. **2-Piece TPU Gripper Drive Wheels**:
   - Rigid `PETG/PLA+` inner hub (`5 mm` D-shaft bore + `M3` set screw + 12 outer splines) prevents shaft slip.
   - Press-fit `TPU 95A` ribbed outer tyre (`30 mm` OD × `10 mm` wide) provides smooth, high-friction traction.
4. **Clamp-On 3-Piece Saddle**:
   - Bolts around the I-beam lower flange without requiring end-access to the beam, with a centered `M6` payload clevis underneath.

## Directory Layout
* [cad/ibeam_cart.py](cad/ibeam_cart.py) — Parametric `manifold3d` CAD generator & STL validator.
* [stl/](stl/) — Watertight, single-body STLs ready for slicing.
* [docs/bom.md](docs/bom.md) — Complete Bill of Materials.
* [docs/assembly_guide.md](docs/assembly_guide.md) — Step-by-step assembly & preload tuning guide.

