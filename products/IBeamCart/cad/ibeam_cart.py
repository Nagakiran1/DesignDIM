"""
IBeamCart (PRD-003): Parametric I-Beam Hanging Cart with
Single-Side Dual NEMA 17 (17HS4401S) TPU Gripper Drive & Top/Bottom F624ZZ Bearings.

Coordinate System (Assembly Frame):
- X: Along the I-beam length (X = 0 is cart center).
- Y: Across the I-beam width (Y = 0 is I-beam web center; +Y is motor side, -Y is idler side).
- Z: Vertical (Z = 0 is underside of I-beam lower flange; +Z is up, -Z is down).

All parts are exported in print-ready orientations or assembly-verified watertight STLs.
"""

import math
import os
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

# -----------------------------------------------------------------------------
# PATHS
# -----------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STL_DIR = os.path.join(BASE_DIR, "stl")
IMG_DIR = os.path.join(BASE_DIR, "images")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(IMG_DIR, exist_ok=True)

# -----------------------------------------------------------------------------
# I-BEAM PARAMETERS (mm) — Adjust to match your exact I-beam and re-run
# Default: Standard 55 mm lower flange (e.g. IPE 100 class)
# -----------------------------------------------------------------------------
IBEAM_FLANGE_W = 55.00          # Total width of lower I-beam flange
IBEAM_FLANGE_T = 6.00           # Thickness of lower I-beam flange
IBEAM_WEB_T = 5.00              # Thickness of vertical web

# -----------------------------------------------------------------------------
# F624ZZ FLANGED BALL BEARING PARAMETERS (mm)
# -----------------------------------------------------------------------------
BEARING_ID = 4.00               # M4 axle bore
BEARING_OD = 13.00              # Outer race diameter (set 15.00 if your batch is 15mm OD)
BEARING_FLANGE_OD = 15.00       # Flange outer diameter
BEARING_W = 5.00                # Bearing width
BEARING_STANDOFF = 0.80         # Axial boss standoff per side so outer race spins freely

# Bearing placement (4 Top + 4 Bottom = 8 bearings total)
WHEELBASE_X = 116.00            # X = ±58.0 mm (clears central TPU drive wheels)
BEARING_X = WHEELBASE_X / 2.0
BEARING_Y = IBEAM_FLANGE_W / 2.0 - BEARING_W / 2.0 - 0.5  # ±24.5 mm (flange rides outer edge)
TOP_BEARING_Z = IBEAM_FLANGE_T + BEARING_OD / 2.0         # 12.5 mm
BOT_BEARING_Z = -BEARING_OD / 2.0                         # -6.5 mm

# -----------------------------------------------------------------------------
# DUAL NEMA 17 (17HS4401S) & TPU GRIPPER WHEEL PARAMETERS (mm)
# -----------------------------------------------------------------------------
NEMA17_FRAME = 42.00
NEMA17_LEN = 40.00
NEMA17_PITCH = 31.00            # M3 mounting pattern (±15.5 mm)
NEMA17_PILOT_DIA = 22.40        # 22.0 mm boss + 0.4 mm clearance
SHAFT_DIA = 5.20                # 5.0 mm shaft + 0.2 mm print clearance
SHAFT_FLAT_OFFSET = 2.10        # D-shaft flat depth from center

MOTOR_SPACING_X = 50.00         # X = ±25.0 mm (8 mm gap between 42 mm motor bodies)
MOTOR_X = MOTOR_SPACING_X / 2.0
WHEEL_OD = 26.00                # TPU gripper outer diameter (clears payload bridge)
WHEEL_W = 10.00                 # TPU gripper width
HUB_OD = 18.00                  # Rigid PETG/PLA+ inner hub OD
WHEEL_Y_CENTER = 20.00          # Under +Y flange (Y: 15.0 -> 25.0 mm)
MOTOR_Z = -WHEEL_OD / 2.0 + 0.3 # -12.7 mm (0.3 mm light TPU preload against Z = 0)
MOTOR_FACE_Y = 36.00            # +Y mounting face of NEMA 17 (clears flange + carriage wall)

# -----------------------------------------------------------------------------
# CARRIAGE & HARDWARE PARAMETERS (mm)
# -----------------------------------------------------------------------------
CART_LEN_X = 136.00             # X: -68.0 -> +68.0 mm
WALL_T = 6.00
CLEVIS_OUTER_Y = BEARING_Y + BEARING_W / 2.0 + BEARING_STANDOFF + WALL_T  # ~33.8 mm
CLEVIS_INNER_Y = BEARING_Y - BEARING_W / 2.0 - BEARING_STANDOFF           # ~21.2 mm
BRIDGE_Z_TOP = -28.00
BRIDGE_Z_BOT = -34.00

M4_CLEAR = 4.30
M4_TAP = 3.50
M3_CLEAR = 3.30
M3_TAP = 2.70
CIRC_SEGMENTS = 48


# -----------------------------------------------------------------------------
# GEOMETRY HELPERS
# -----------------------------------------------------------------------------
def rounded_rect_cs(w: float, h: float, r: float, segments: int = 32) -> CrossSection:
    r = min(r, w / 2.0 - 1e-4, h / 2.0 - 1e-4)
    if r <= 0:
        return CrossSection.square([w, h], center=True)
    dx, dy = w / 2.0 - r, h / 2.0 - r
    pts = []
    segs = max(4, segments // 4)
    for cx, cy, a0 in [(dx, dy, 0.0), (-dx, dy, math.pi / 2), (-dx, -dy, math.pi), (dx, -dy, 3 * math.pi / 2)]:
        for i in range(segs + 1):
            a = a0 + (math.pi / 2) * (i / segs)
            pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return CrossSection([pts])


def box_at(cx: float, cy: float, w: float, h: float, z0: float, z1: float) -> Manifold:
    return Manifold.cube([w, h, z1 - z0], center=True).translate([cx, cy, (z0 + z1) / 2.0])


def cyl_z(x: float, y: float, z0: float, z1: float, dia: float, segments: int = CIRC_SEGMENTS) -> Manifold:
    return Manifold.cylinder(z1 - z0, dia / 2.0, dia / 2.0, segments).translate([x, y, z0])


def cyl_y(x: float, y0: float, y1: float, z: float, dia: float, segments: int = CIRC_SEGMENTS) -> Manifold:
    """Cylinder along +Y from y0 to y1 at (x, z)."""
    return Manifold.cylinder(y1 - y0, dia / 2.0, dia / 2.0, segments).rotate([-90, 0, 0]).translate([x, y0, z])


def slot_y_z(x: float, y0: float, y1: float, z_center: float, travel: float, dia: float) -> Manifold:
    """Vertical slot along Z (length = travel + dia) oriented along Y."""
    c1 = cyl_y(x, y0, y1, z_center - travel / 2.0, dia)
    c2 = cyl_y(x, y0, y1, z_center + travel / 2.0, dia)
    mid = box_at(x, (y0 + y1) / 2.0, dia, y1 - y0, z_center - travel / 2.0, z_center + travel / 2.0)
    return c1 + c2 + mid


def manifold_to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=False)


def validate_and_export(m: Manifold, filename: str) -> trimesh.Trimesh:
    tm = manifold_to_trimesh(m)
    path = os.path.join(STL_DIR, filename)
    tm.export(path)
    bodies = len(tm.split(only_watertight=False))
    status = "WATERTIGHT" if tm.is_watertight else "NON-WATERTIGHT"
    print(f"  [{status}] {filename}: {len(tm.faces)} faces, {bodies} body, vol={tm.volume:.1f} mm^3")
    assert tm.is_watertight, f"{filename} is not watertight!"
    assert bodies == 1, f"{filename} has {bodies} disconnected bodies!"
    return tm


# -----------------------------------------------------------------------------
# CARRIAGE SIDE BUILDER (SHARED LOGIC FOR LEFT & RIGHT)
# -----------------------------------------------------------------------------
def _build_carriage_side(side_sign: float) -> Manifold:
    """
    Build one side carriage (side_sign = -1.0 for -Y idler, +1.0 for +Y motor side).
    Includes outer spine, top/bottom F624ZZ clevis forks with 0.8mm standoffs,
    and lower mounting foot for the center payload bridge.
    """
    y_out = side_sign * CLEVIS_OUTER_Y
    y_spine_in = side_sign * (CLEVIS_OUTER_Y - WALL_T)
    y_clevis_in = side_sign * CLEVIS_INNER_Y
    y_clevis_in_wall = side_sign * (CLEVIS_INNER_Y - 4.0)

    def y_span(ya, yb):
        return min(ya, yb), max(ya, yb)

    ys0, ys1 = y_span(y_spine_in, y_out)
    # Main vertical outer spine connecting top & bottom bearings + lower foot
    top_z_max = TOP_BEARING_Z + BEARING_FLANGE_OD / 2.0 + 5.0   # 25.0 mm (clears 15mm flange + 4mm tie bar)
    bot_tie_z = BOT_BEARING_Z - BEARING_FLANGE_OD / 2.0 - 2.5   # -16.5 mm (clears 15mm flange + slot travel)
    parts = [box_at(0.0, (ys0 + ys1) / 2.0, CART_LEN_X, ys1 - ys0, BRIDGE_Z_BOT, top_z_max)]

    # Lower horizontal mounting foot extending inward under the bridge
    y_foot_in = side_sign * 10.0
    yf0, yf1 = y_span(y_foot_in, y_out)
    parts.append(box_at(0.0, (yf0 + yf1) / 2.0, CART_LEN_X, yf1 - yf0, BRIDGE_Z_BOT, BRIDGE_Z_TOP))

    # Bearing clevis forks at X = ±BEARING_X (top & bottom)
    yc0, yc1 = y_span(y_clevis_in_wall, y_clevis_in)
    y_b_center = side_sign * BEARING_Y
    y_b_min = y_b_center - BEARING_W / 2.0
    y_b_max = y_b_center + BEARING_W / 2.0

    # Top bridge arm linking outer spine to inner clevis cheek above flange
    for sx in (-1.0, 1.0):
        bx = sx * BEARING_X
        # Top inner cheek + top tie bar above bearing (clears 15mm flange)
        parts.append(box_at(bx, (yc0 + yc1) / 2.0, 18.0, yc1 - yc0, TOP_BEARING_Z - 4.0, top_z_max))
        yt0, yt1 = y_span(y_clevis_in_wall, y_out)
        parts.append(box_at(bx, (yt0 + yt1) / 2.0, 18.0, yt1 - yt0, top_z_max - 4.0, top_z_max))

        # Bottom inner cheek + bottom tie bar below bearing (clears 15mm flange + slot travel)
        parts.append(box_at(bx, (yc0 + yc1) / 2.0, 18.0, yc1 - yc0, BRIDGE_Z_BOT, BOT_BEARING_Z + 4.0))
        parts.append(box_at(bx, (yt0 + yt1) / 2.0, 18.0, yt1 - yt0, BRIDGE_Z_BOT, bot_tie_z))

        # 0.8 mm axial standoffs on inner & outer walls for F624ZZ inner race
        ys_in0, ys_in1 = y_span(y_clevis_in, y_b_min if side_sign > 0 else y_b_max)
        ys_out0, ys_out1 = y_span(y_b_max if side_sign > 0 else y_b_min, y_spine_in)
        for bz in (TOP_BEARING_Z, BOT_BEARING_Z):
            parts.append(cyl_y(bx, ys_in0, ys_in1, bz, 7.2))
            parts.append(cyl_y(bx, ys_out0, ys_out1, bz, 7.2))

    body = Manifold.compose(parts)

    # Subtract M3 bearing axle holes (top: fixed; bottom: ±1.5mm vertical preload slot)
    # Uses printable M3-to-4mm sleeves (bearing_m3_sleeve_pla.stl) inside the F624ZZ 4mm bore
    holes = []
    ya0, ya1 = y_span(y_clevis_in_wall - 1.0, y_out + 1.0)
    for sx in (-1.0, 1.0):
        bx = sx * BEARING_X
        holes.append(cyl_y(bx, ya0, ya1, TOP_BEARING_Z, M3_CLEAR))
        holes.append(slot_y_z(bx, ya0, ya1, BOT_BEARING_Z, 3.0, M3_CLEAR))

    # Subtract 4× M3 bridge mounting holes in lower foot
    y_bolt = side_sign * 20.0
    for sx in (-1.0, 1.0):
        for dx in (20.0, 56.0):
            holes.append(cyl_z(sx * dx, y_bolt, BRIDGE_Z_BOT - 1.0, BRIDGE_Z_TOP + 1.0, M3_CLEAR))

    return body - Manifold.compose(holes)


def build_left_carriage() -> Manifold:
    base = _build_carriage_side(-1.0)
    # Add centered (-Y) counterweight / balance mount lug underneath
    cw_lug = box_at(0.0, -CLEVIS_OUTER_Y + 6.0, 20.0, 12.0, BRIDGE_Z_BOT - 12.0, BRIDGE_Z_BOT + 1.0)
    cw_hole = Manifold.cylinder(24.0, 1.7, 1.7, 24).rotate([0, 90, 0]).translate([-12.0, -CLEVIS_OUTER_Y + 6.0, BRIDGE_Z_BOT - 7.0])
    # Truss lightening windows in outer spine (preserves top/bottom rails & bearing columns)
    y_sp_mid = -(CLEVIS_OUTER_Y - WALL_T / 2.0)
    win_l = box_at(-26.0, y_sp_mid, 30.0, WALL_T + 4.0, -20.0, +10.0)
    win_r = box_at(+26.0, y_sp_mid, 30.0, WALL_T + 4.0, -20.0, +10.0)
    return (base + cw_lug) - (cw_hole + win_l + win_r)


def build_right_carriage() -> Manifold:
    """Right (+Y) carriage with ±3mm float slots, adjustable M3 spring-tensioner shelf, and counterweight lug."""
    base = _build_carriage_side(+1.0)
    # Add central stiffening gusset plate on +Y face for motor housing mounting (Z = -40.0 to +14.5 for thick slot margin)
    y_plate_in = CLEVIS_OUTER_Y - WALL_T
    y_plate_out = MOTOR_FACE_Y - 1.0  # 35.0 mm (leaves 1 mm shim/preload pad)
    plate = box_at(0.0, (y_plate_in + y_plate_out) / 2.0, 96.0, y_plate_out - y_plate_in, -40.0, TOP_BEARING_Z + 2.0)

    # Lower heavy-duty adjustable spring-tensioner shelf (Z = -66..-58 mm, 8mm thick, 112mm wide)
    # + 2× Sleek triangular ramp gussets at X = ±53.0 mm (6mm thick, outside ±50 mm motor housing)
    shelf_z0, shelf_z1 = -66.0, -58.0
    shelf = box_at(0.0, 45.5, 112.0, 25.0, shelf_z0, shelf_z1)
    ramp_pts = list(reversed([
        [27.8, -40.0],
        [27.8, -14.0],
        [35.0, -14.0],
        [58.0, -58.0],
        [58.0, -66.0],
        [33.0, -66.0],
        [33.0, -58.0],
    ]))
    ramp_cs = CrossSection([ramp_pts])
    ramp_y_z = Manifold.extrude(ramp_cs, 6.0).rotate([90, 0, 0]).rotate([0, 0, 90])
    gusset_l = ramp_y_z.translate([-56.0, 0.0, 0.0])
    gusset_r = ramp_y_z.translate([+50.0, 0.0, 0.0])
    # Centered (+Y) counterweight / aux mount lug under the spring shelf
    cw_lug = box_at(0.0, 48.0, 20.0, 14.0, shelf_z0 - 11.0, shelf_z0 + 1.0)

    # Cut center clearance window for the 2× TPU wheels & motor shafts
    window = box_at(0.0, (y_plate_in + y_plate_out) / 2.0, 74.0, y_plate_out - y_plate_in + 4.0, MOTOR_Z - 13.0, MOTOR_Z + 13.0)

    # 4× M3 vertical float/preload slots (±3 mm travel = 6.0 mm slot) for bolting dual_motor_housing_pla.stl
    slots = []
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            mx = sx * 42.0
            mz = MOTOR_Z + sz * 15.0
            slots.append(slot_y_z(mx, y_plate_in - 1.0, y_plate_out + 1.0, mz, 6.0, M3_CLEAR))

    # 2× Vertical M3 clearance holes + M3 steel hex nut traps (5.7mm AF, 3.0mm deep) on top of shelf
    for sx in (-1.0, 1.0):
        slots.append(cyl_z(sx * 32.0, 48.0, shelf_z0 - 1.0, shelf_z1 + 1.0, M3_CLEAR))
        hex_nut = Manifold.cylinder(3.5, 5.7 / math.sqrt(3), 5.7 / math.sqrt(3), 6).translate([sx * 32.0, 48.0, shelf_z1 - 3.0])
        slots.append(hex_nut)

    # Counterweight lug M3 hole
    slots.append(Manifold.cylinder(24.0, 1.7, 1.7, 24).rotate([0, 90, 0]).translate([-12.0, 48.0, shelf_z0 - 6.0]))

    return (base + plate + shelf + gusset_l + gusset_r + cw_lug) - (window + Manifold.compose(slots))


# -----------------------------------------------------------------------------
# CENTER PAYLOAD BRIDGE
# -----------------------------------------------------------------------------
def build_center_payload_bridge() -> Manifold:
    """Connects left and right carriages below the beam with a centered M6 payload mount."""
    plate = box_at(0.0, 0.0, CART_LEN_X, 56.0, BRIDGE_Z_BOT - 6.0, BRIDGE_Z_BOT)
    # Centered hanging clevis lug under X=0, Y=0
    lug = box_at(0.0, 0.0, 26.0, 22.0, BRIDGE_Z_BOT - 24.0, BRIDGE_Z_BOT - 5.0)
    body = plate + lug

    holes = [
        # M6 payload eye hole along X
        Manifold.cylinder(30.0, 3.2, 3.2, CIRC_SEGMENTS).rotate([0, 90, 0]).translate([-15.0, 0.0, BRIDGE_Z_BOT - 16.0]),
        # Truss lightening cutouts in low-stress zones (keeps full rib around M3 bolts & center lug)
        box_at(-38.0, 0.0, 20.0, 22.0, BRIDGE_Z_BOT - 7.0, BRIDGE_Z_BOT + 1.0),
        box_at(+38.0, 0.0, 20.0, 22.0, BRIDGE_Z_BOT - 7.0, BRIDGE_Z_BOT + 1.0),
    ]
    # 8× M3 holes matching left & right carriage lower feet
    for sy in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            for dx in (20.0, 56.0):
                holes.append(cyl_z(sx * dx, sy * 20.0, BRIDGE_Z_BOT - 7.0, BRIDGE_Z_BOT + 1.0, M3_TAP))

    return body - Manifold.compose(holes)


# -----------------------------------------------------------------------------
# SINGLE-SIDE DUAL NEMA 17 HOUSING & COVER
# -----------------------------------------------------------------------------
def build_dual_motor_housing() -> Manifold:
    """Single-side housing holding 2× NEMA 17 (17HS4401S) in-line at X = ±25 mm."""
    y0 = MOTOR_FACE_Y
    y1 = y0 + 6.0  # 6 mm front motor mounting faceplate
    plate_w = 100.0
    plate_h = 48.0

    faceplate = box_at(0.0, (y0 + y1) / 2.0, plate_w, y1 - y0, MOTOR_Z - plate_h / 2.0, MOTOR_Z + plate_h / 2.0)

    # Side & center stiffening ribs wrapping the 40 mm motor bodies (Y: y1 -> y1 + 38 mm)
    rib_y1 = y1 + 38.0
    ribs = [
        box_at(-48.0, (y1 + rib_y1) / 2.0, 4.0, rib_y1 - y1, MOTOR_Z - 22.0, MOTOR_Z + 22.0),
        box_at(0.0, (y1 + rib_y1) / 2.0, 4.0, rib_y1 - y1, MOTOR_Z - 22.0, MOTOR_Z + 22.0),
        box_at(+48.0, (y1 + rib_y1) / 2.0, 4.0, rib_y1 - y1, MOTOR_Z - 22.0, MOTOR_Z + 22.0),
        box_at(0.0, (y1 + rib_y1) / 2.0, plate_w, rib_y1 - y1, MOTOR_Z - 24.0, MOTOR_Z - 20.0),
    ]
    body = faceplate + Manifold.compose(ribs)

    cutouts = []
    for sx in (-1.0, 1.0):
        mx = sx * MOTOR_X
        # 22.4 mm pilot bore
        cutouts.append(cyl_y(mx, y0 - 1.0, y1 + 1.0, MOTOR_Z, NEMA17_PILOT_DIA))
        # 4× M3 NEMA 17 mounting holes + 6.2 mm × 3.2 mm flush counterbores on -Y face (clears right_carriage)
        for hx in (-1.0, 1.0):
            for hz in (-1.0, 1.0):
                px = mx + hx * NEMA17_PITCH / 2.0
                pz = MOTOR_Z + hz * NEMA17_PITCH / 2.0
                cutouts.append(cyl_y(px, y0 - 1.0, y1 + 1.0, pz, M3_CLEAR))
                cutouts.append(cyl_y(px, y0 - 0.5, y0 + 3.2, pz, 6.2))

    # 4× M3 tap holes matching right_carriage preload slots
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cutouts.append(cyl_y(sx * 42.0, y0 - 1.0, y1 + 1.0, MOTOR_Z + sz * 15.0, M3_TAP))

    # 4× M3 cover mounting holes at outer rib ends
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cutouts.append(cyl_y(sx * 48.0, rib_y1 - 8.0, rib_y1 + 1.0, MOTOR_Z + sz * 17.0, M3_TAP))

    # 2× Stepped bottom spring-centering pockets at X = ±32, Y = 48 mm:
    # - Outer 12.8 mm pocket (2.0 mm deep) fits 10–12 mm OD heavy-duty die springs
    # - Inner 8.6 mm pocket (3.5 mm deep) centers common 8 × 25 mm bed/die springs with zero wobble
    for sx in (-1.0, 1.0):
        cutouts.append(cyl_z(sx * 32.0, 48.0, MOTOR_Z - 25.0, MOTOR_Z - 22.0, 12.8, 32))
        cutouts.append(cyl_z(sx * 32.0, 48.0, MOTOR_Z - 25.0, MOTOR_Z - 20.5, 8.6, 32))

    # Cooling & lightening windows in side/center ribs
    for rx in (-48.0, 0.0, +48.0):
        cutouts.append(box_at(rx, y1 + 19.0, 8.0, 20.0, MOTOR_Z - 11.0, MOTOR_Z + 11.0))

    return body - Manifold.compose(cutouts)


def build_housing_cover() -> Manifold:
    """Protective ventilated rear cover (3.5 mm thick) for the dual NEMA 17 housing."""
    y0 = MOTOR_FACE_Y + 44.0
    y1 = y0 + 3.5
    plate = box_at(0.0, (y0 + y1) / 2.0, 100.0, 3.5, MOTOR_Z - 24.0, MOTOR_Z + 24.0)
    holes = []
    # Ventilation / cable slots behind each motor
    for sx in (-1.0, 1.0):
        holes.append(box_at(sx * MOTOR_X, (y0 + y1) / 2.0, 22.0, 7.0, MOTOR_Z - 12.0, MOTOR_Z + 12.0))
    # 4× M3 cover screw holes
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            holes.append(cyl_y(sx * 48.0, y0 - 1.0, y1 + 1.0, MOTOR_Z + sz * 17.0, M3_CLEAR))
    return plate - Manifold.compose(holes)


# -----------------------------------------------------------------------------
# 2-PIECE TPU DRIVE WHEEL (RIGID HUB + TPU GRIPPER TYRE)
# -----------------------------------------------------------------------------
def build_drive_wheel_hub() -> Manifold:
    """Rigid PETG/PLA+ hub (5 mm D-shaft bore + M3 set screw + 12 splines)."""
    hub = Manifold.cylinder(WHEEL_W, HUB_OD / 2.0, HUB_OD / 2.0, CIRC_SEGMENTS)
    # 12 axial splines to lock TPU sleeve rotationally
    splines = []
    for i in range(12):
        a = i * (2.0 * math.pi / 12.0)
        sx = (HUB_OD / 2.0) * math.cos(a)
        sy = (HUB_OD / 2.0) * math.sin(a)
        splines.append(cyl_z(sx, sy, 0.0, WHEEL_W, 2.0, 16))
    body = hub + Manifold.compose(splines)

    # 5.2 mm shaft bore with D-flat
    shaft_cyl = cyl_z(0.0, 0.0, -1.0, WHEEL_W + 1.0, SHAFT_DIA)
    flat_blocker = box_at(SHAFT_DIA / 2.0 + SHAFT_FLAT_OFFSET - 0.1, 0.0, SHAFT_DIA, SHAFT_DIA, -1.0, WHEEL_W + 1.0)
    d_bore = shaft_cyl - flat_blocker

    # Radial M3 set-screw hole
    set_screw = Manifold.cylinder(HUB_OD / 2.0 + 2.0, M3_TAP / 2.0, M3_TAP / 2.0, 24).rotate([0, 90, 0]).translate([0.0, 0.0, WHEEL_W / 2.0])

    return body - (d_bore + set_screw)


def build_tpu_gripper_tyre() -> Manifold:
    """TPU 95A compliant spoked gripper sleeve (26 mm OD, 10 mm wide) that flexes over minor bumps."""
    outer = Manifold.cylinder(WHEEL_W, WHEEL_OD / 2.0, WHEEL_OD / 2.0, CIRC_SEGMENTS)
    inner = cyl_z(0.0, 0.0, -1.0, WHEEL_W + 1.0, HUB_OD - 0.2)

    # Matching 12 internal spline pockets + 24 outer grip grooves + 12 compliant flexure holes
    cuts = [inner]
    for i in range(12):
        a = i * (2.0 * math.pi / 12.0)
        cuts.append(cyl_z((HUB_OD / 2.0) * math.cos(a), (HUB_OD / 2.0) * math.sin(a), -1.0, WHEEL_W + 1.0, 2.1, 16))
        # Compliant radial cushion holes mid-wall so tread squishes 1-1.5 mm over bumps
        r_mid = (HUB_OD / 2.0 + WHEEL_OD / 2.0) / 2.0 + 0.3
        cuts.append(cyl_z(r_mid * math.cos(a + math.pi / 12.0), r_mid * math.sin(a + math.pi / 12.0), -1.0, WHEEL_W + 1.0, 2.2, 14))
    for i in range(24):
        a = i * (2.0 * math.pi / 24.0)
        cuts.append(cyl_z((WHEEL_OD / 2.0) * math.cos(a), (WHEEL_OD / 2.0) * math.sin(a), -1.0, WHEEL_W + 1.0, 1.2, 12))

    return outer - Manifold.compose(cuts)


# -----------------------------------------------------------------------------
# ASSEMBLY PREVIEW RENDERS (SHADED CAD VIEWS)
# -----------------------------------------------------------------------------
def _shade_tris(ax, tris, base_rgb, alpha=1.0, light_dir=np.array([0.4, -0.6, 0.7])):
    """Render triangle mesh with simple directional Lambertian shading (no wireframe clutter)."""
    light = light_dir / np.linalg.norm(light_dir)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    normals = normals / norms
    intensity = np.clip(0.45 + 0.55 * np.abs(normals @ light), 0.25, 1.0)
    rgba = np.zeros((len(tris), 4))
    rgba[:, :3] = np.outer(intensity, base_rgb)
    rgba[:, 3] = alpha
    poly = Poly3DCollection(tris, facecolors=rgba, edgecolors="none", antialiased=False)
    ax.add_collection3d(poly)


def _reference_ibeam_manifold() -> Manifold:
    """Reference I-beam segment (X: -95..+95) for visualization only."""
    bot_flange = box_at(0.0, 0.0, 190.0, IBEAM_FLANGE_W, 0.0, IBEAM_FLANGE_T)
    web = box_at(0.0, 0.0, 190.0, IBEAM_WEB_T, IBEAM_FLANGE_T, 48.0)
    top_flange = box_at(0.0, 0.0, 190.0, IBEAM_FLANGE_W, 48.0, 48.0 + IBEAM_FLANGE_T)
    return bot_flange + web + top_flange


def _reference_bearings_manifold() -> Manifold:
    """8× F624ZZ bearings at exact assembly positions for visualization."""
    items = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for bz in (TOP_BEARING_Z, BOT_BEARING_Z):
                by = sy * BEARING_Y
                y0, y1 = by - BEARING_W / 2.0, by + BEARING_W / 2.0
                items.append(cyl_y(sx * BEARING_X, y0, y1, bz, BEARING_OD, 24))
                # Outer flange
                fy0 = y1 - 1.0 if sy > 0 else y0
                items.append(cyl_y(sx * BEARING_X, fy0, fy0 + 1.0, bz, BEARING_FLANGE_OD, 24))
    return Manifold.compose(items)


def _reference_motors_manifold() -> Manifold:
    """2× NEMA 17 (17HS4401S) bodies + shafts for visualization."""
    items = []
    for sx in (-1.0, 1.0):
        mx = sx * MOTOR_X
        items.append(box_at(mx, MOTOR_FACE_Y + 6.0 + NEMA17_LEN / 2.0, NEMA17_FRAME, NEMA17_LEN, MOTOR_Z - 21.0, MOTOR_Z + 21.0))
        items.append(cyl_y(mx, WHEEL_Y_CENTER - WHEEL_W / 2.0 - 2.0, MOTOR_FACE_Y + 6.0, MOTOR_Z, 5.0, 20))
    return Manifold.compose(items)


def render_assembly_images(parts: dict):
    # 1. Isometric Shaded Assembly View
    fig = plt.figure(figsize=(11, 8))
    ax = fig.add_subplot(111, projection="3d")
    palette = {
        "left_carriage_pla.stl": (np.array([0.23, 0.51, 0.96]), 0.92),
        "right_carriage_pla.stl": (np.array([0.15, 0.39, 0.92]), 0.92),
        "center_payload_bridge_pla.stl": (np.array([0.39, 0.45, 0.55]), 0.95),
        "dual_motor_housing_pla.stl": (np.array([0.98, 0.45, 0.09]), 0.88),
        "housing_cover_pla.stl": (np.array([0.92, 0.35, 0.05]), 0.78),
    }
    for name, (rgb, alpha) in palette.items():
        tm = parts[name]
        _shade_tris(ax, tm.vertices[tm.faces], rgb, alpha=alpha)

    # Add 2× wheels in assembly positions (oriented along Y)
    for sx in (-1.0, 1.0):
        mx = sx * MOTOR_X
        y_wheel_start = WHEEL_Y_CENTER - WHEEL_W / 2.0
        hub_m = build_drive_wheel_hub().rotate([-90, 0, 0]).translate([mx, y_wheel_start, MOTOR_Z])
        tyre_m = build_tpu_gripper_tyre().rotate([-90, 0, 0]).translate([mx, y_wheel_start, MOTOR_Z])
        _shade_tris(ax, manifold_to_trimesh(hub_m).vertices[manifold_to_trimesh(hub_m).faces], np.array([0.85, 0.85, 0.88]), 0.95)
        _shade_tris(ax, manifold_to_trimesh(tyre_m).vertices[manifold_to_trimesh(tyre_m).faces], np.array([0.06, 0.72, 0.51]), 0.95)

    # Reference I-beam (translucent steel), 8× F624ZZ (silver), 2× NEMA 17 (dark slate)
    tm_beam = manifold_to_trimesh(_reference_ibeam_manifold())
    _shade_tris(ax, tm_beam.vertices[tm_beam.faces], np.array([0.55, 0.62, 0.70]), alpha=0.22)
    tm_brg = manifold_to_trimesh(_reference_bearings_manifold())
    _shade_tris(ax, tm_brg.vertices[tm_brg.faces], np.array([0.80, 0.84, 0.88]), alpha=0.98)
    tm_mot = manifold_to_trimesh(_reference_motors_manifold())
    _shade_tris(ax, tm_mot.vertices[tm_mot.faces], np.array([0.18, 0.20, 0.24]), alpha=0.90)

    ax.set_xlim(-95, 95)
    ax.set_ylim(-55, 105)
    ax.set_zlim(-55, 65)
    ax.set_box_aspect([190, 160, 120])
    ax.set_xlabel("X — Beam Length (mm)")
    ax.set_ylabel("Y — +Motor Side (mm)")
    ax.set_zlabel("Z — Vertical (mm)")
    ax.set_title("IBeamCart — Full Assembly (Blue: Carriages | Orange: Dual NEMA 17 | Green: TPU Wheels | Silver: 8× F624ZZ)", fontsize=10)
    ax.view_init(elev=22, azim=-46)
    plt.tight_layout()
    iso_path = os.path.join(IMG_DIR, "assembly_isometric.png")
    plt.savefig(iso_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {iso_path}")

    # 2. Y-Z Cross-Section Diagram (Looking along the I-beam to show Top/Bottom Bearings + Underside TPU Drive)
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.set_aspect("equal")
    # Draw I-beam cross-section
    fw, ft, wt = IBEAM_FLANGE_W, IBEAM_FLANGE_T, IBEAM_WEB_T
    ax.add_patch(plt.Rectangle((-fw / 2, 0), fw, ft, facecolor="#94a3b8", edgecolor="#334155", lw=1.5, label="I-Beam Lower Flange"))
    ax.add_patch(plt.Rectangle((-wt / 2, ft), wt, 38, facecolor="#94a3b8", edgecolor="#334155", lw=1.5))
    ax.add_patch(plt.Rectangle((-fw / 2, ft + 38), fw, ft, facecolor="#94a3b8", edgecolor="#334155", lw=1.5))

    # Top & Bottom F624ZZ bearings
    for sy in (-1, 1):
        by = sy * BEARING_Y
        for bz, lbl in [(TOP_BEARING_Z, "Top F624ZZ (Load)" if sy == -1 else None), (BOT_BEARING_Z, "Bottom F624ZZ (Anti-Tip)" if sy == -1 else None)]:
            ax.add_patch(plt.Rectangle((by - BEARING_W / 2, bz - BEARING_OD / 2), BEARING_W, BEARING_OD, facecolor="#e2e8f0", edgecolor="#0f172a", lw=1.2, label=lbl))
            # Flange
            fy = by + BEARING_W / 2 - 1.0 if sy > 0 else by - BEARING_W / 2
            ax.add_patch(plt.Rectangle((fy, bz - BEARING_FLANGE_OD / 2), 1.0, BEARING_FLANGE_OD, facecolor="#cbd5e1", edgecolor="#0f172a", lw=1.0))

    # TPU Drive Wheel + Rigid Hub pressing UPWARD against Z = 0
    ax.add_patch(plt.Rectangle((WHEEL_Y_CENTER - WHEEL_W / 2, MOTOR_Z - WHEEL_OD / 2), WHEEL_W, WHEEL_OD, facecolor="#10b981", edgecolor="#064e3b", lw=1.5, label="TPU Gripper Tyre (30 mm OD)"))
    ax.add_patch(plt.Rectangle((WHEEL_Y_CENTER - WHEEL_W / 2, MOTOR_Z - HUB_OD / 2), WHEEL_W, HUB_OD, facecolor="#cbd5e1", edgecolor="#334155", lw=1.0, label="Rigid PLA/PETG Hub (5 mm D-bore)"))

    # NEMA 17 Motor on +Y side
    ax.add_patch(plt.Rectangle((MOTOR_FACE_Y + 6.0, MOTOR_Z - 21.0), NEMA17_LEN, NEMA17_FRAME, facecolor="#334155", edgecolor="#0f172a", lw=1.5, label="2× NEMA 17 (One Side)"))
    ax.add_patch(plt.Rectangle((WHEEL_Y_CENTER - WHEEL_W / 2 - 2.0, MOTOR_Z - 2.5), MOTOR_FACE_Y + 6.0 - (WHEEL_Y_CENTER - WHEEL_W / 2 - 2.0), 5.0, facecolor="#64748b", edgecolor="#0f172a", lw=1.0))

    # Center Payload Bridge
    ax.add_patch(plt.Rectangle((-28, BRIDGE_Z_BOT - 6), 56, 6, facecolor="#475569", edgecolor="#0f172a", lw=1.2, alpha=0.85, label="Payload Bridge (M6/M3 Mount)"))

    # Adjustable Spring-Preload Shelf + Compression Spring + M3 Adjuster Screw + Counterweight Lugs
    ax.add_patch(plt.Rectangle((33, -66), 25, 8, facecolor="#2563eb", edgecolor="#0f172a", lw=1.2, alpha=0.9, label="Heavy-Duty Spring Shelf (8mm + M3 Steel Nut)"))
    ax.add_patch(plt.Rectangle((42, -58), 12, 21.3, facecolor="#dc2626", edgecolor="#7f1d1d", lw=1.2, hatch="///", alpha=0.85, label="Heavy Die Spring (10–12×25 mm)"))
    ax.add_patch(plt.Rectangle((46.5, -72), 3, 18, facecolor="#64748b", edgecolor="#0f172a", lw=1.0))
    ax.add_patch(plt.Rectangle((41, -77), 14, 11, facecolor="#1d4ed8", edgecolor="#0f172a", lw=1.0, alpha=0.85, label="Counterweight Lugs (±Y)"))
    ax.add_patch(plt.Rectangle((-33.8, -46), 12, 12, facecolor="#1d4ed8", edgecolor="#0f172a", lw=1.0, alpha=0.85))

    # Annotations
    ax.annotate("Top F624ZZ\n(carries hanging load)", xy=(-BEARING_Y, TOP_BEARING_Z + 6), xytext=(-56, 28),
                arrowprops=dict(arrowstyle="->", color="#1e293b"), fontsize=9, fontweight="bold")
    ax.annotate("TPU Wheel presses UP\nagainst flange underside", xy=(WHEEL_Y_CENTER, 0.0), xytext=(5, 22),
                arrowprops=dict(arrowstyle="->", color="#065f46"), fontsize=9, fontweight="bold", color="#065f46")
    ax.annotate("Single-Side Dual NEMA 17\nHousing (Floats ±3mm)", xy=(MOTOR_FACE_Y + 26, MOTOR_Z), xytext=(46, -24),
                arrowprops=dict(arrowstyle="->", color="#9a3412"), fontsize=9, fontweight="bold", color="#9a3412")
    ax.annotate("Steel M3 Screw + Captive M3 Nut\ncompresses 10–12mm Die Spring", xy=(48, -62), xytext=(54, -74),
                arrowprops=dict(arrowstyle="->", color="#991b1b"), fontsize=8.5, fontweight="bold", color="#991b1b")

    ax.set_xlim(-60, 98)
    ax.set_ylim(-82, 56)
    ax.set_xlabel("Y — Across I-Beam Width (mm)")
    ax.set_ylabel("Z — Vertical Height (mm)")
    ax.set_title("IBeamCart — Drive & Bearing Cross-Section (Looking Along Beam)", fontsize=11)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower left", fontsize=8, framealpha=0.92)
    plt.tight_layout()
    sec_path = os.path.join(IMG_DIR, "drive_cross_section.png")
    plt.savefig(sec_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {sec_path}")

    # 3. 2-Piece Drive Wheel Exploded View
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    tm_hub = parts["drive_wheel_hub_pla.stl"]
    tm_tyre = manifold_to_trimesh(build_tpu_gripper_tyre().translate([0.0, 0.0, 16.0]))
    _shade_tris(ax, tm_hub.vertices[tm_hub.faces], np.array([0.23, 0.51, 0.96]), 0.95)
    _shade_tris(ax, tm_tyre.vertices[tm_tyre.faces], np.array([0.06, 0.72, 0.51]), 0.95)
    ax.set_xlim(-20, 20)
    ax.set_ylim(-20, 20)
    ax.set_zlim(-2, 28)
    ax.set_box_aspect([40, 40, 30])
    ax.set_title("2-Piece Drive Wheel: Rigid Hub (PLA/PETG) + Gripper Tyre (TPU)", fontsize=10)
    ax.view_init(elev=28, azim=-40)
    plt.tight_layout()
    whl_path = os.path.join(IMG_DIR, "drive_wheel_exploded.png")
    plt.savefig(whl_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {whl_path}")

    # 4. Close-up of Bearing Clevis Pocket + M3 Sleeve + F624ZZ
    fig = plt.figure(figsize=(8.5, 6.5))
    ax = fig.add_subplot(111, projection="3d")
    tm_left = parts["left_carriage_pla.stl"]
    _shade_tris(ax, tm_left.vertices[tm_left.faces], np.array([0.23, 0.51, 0.96]), 0.45)

    # Show top & bottom F624ZZ bearings + M3 sleeves + M3x25mm bolts at X = +BEARING_X, Y = -BEARING_Y
    for bz in (TOP_BEARING_Z, BOT_BEARING_Z):
        y0 = -BEARING_Y - BEARING_W / 2.0
        y1 = -BEARING_Y + BEARING_W / 2.0
        brg = cyl_y(BEARING_X, y0, y1, bz, BEARING_OD, 32)
        flg = cyl_y(BEARING_X, y0, y0 + 1.0, bz, BEARING_FLANGE_OD, 32)
        slv = cyl_y(BEARING_X, y0, y1, bz, 3.95, 24)
        blt = cyl_y(BEARING_X, -CLEVIS_OUTER_Y - 2.0, -CLEVIS_INNER_Y + 6.0, bz, 3.0, 20)
        _shade_tris(ax, manifold_to_trimesh(brg + flg).vertices[manifold_to_trimesh(brg + flg).faces], np.array([0.82, 0.85, 0.90]), 0.95)
        _shade_tris(ax, manifold_to_trimesh(slv).vertices[manifold_to_trimesh(slv).faces], np.array([0.98, 0.45, 0.09]), 0.98)
        _shade_tris(ax, manifold_to_trimesh(blt).vertices[manifold_to_trimesh(blt).faces], np.array([0.25, 0.28, 0.33]), 0.98)

    ax.set_xlim(BEARING_X - 18, BEARING_X + 18)
    ax.set_ylim(-CLEVIS_OUTER_Y - 4, -CLEVIS_INNER_Y + 8)
    ax.set_zlim(BOT_BEARING_Z - 14, TOP_BEARING_Z + 16)
    ax.set_box_aspect([36, 26, 49])
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.set_title("Close-Up: F624ZZ (Silver) + M3 Sleeve (Orange) + M3 Bolt inside Carriage Clevis (Blue)", fontsize=9.5)
    ax.view_init(elev=18, azim=-38)
    plt.tight_layout()
    brg_path = os.path.join(IMG_DIR, "bearing_pocket_detail.png")
    plt.savefig(brg_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {brg_path}")

    # 5. Close-up of Spring-Preload Shelf, Compression Springs, M3 Tightening Screws & Float Slots
    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")
    _shade_tris(ax, parts["right_carriage_pla.stl"].vertices[parts["right_carriage_pla.stl"].faces], np.array([0.15, 0.39, 0.92]), 0.42)
    _shade_tris(ax, parts["dual_motor_housing_pla.stl"].vertices[parts["dual_motor_housing_pla.stl"].faces], np.array([0.98, 0.45, 0.09]), 0.38)

    # 2× Compression Springs (red heavy-duty 12x25mm) + 2× M3 Tightening Screws (dark steel) at X = ±32, Y = 48
    for sx in (-1.0, 1.0):
        spr = cyl_z(sx * 32.0, 48.0, -58.0, -35.0, 12.0, 24)
        scr = cyl_z(sx * 32.0, 48.0, -70.0, -53.0, 3.0, 16)
        hd = cyl_z(sx * 32.0, 48.0, -73.0, -70.0, 5.5, 16)
        _shade_tris(ax, manifold_to_trimesh(spr).vertices[manifold_to_trimesh(spr).faces], np.array([0.86, 0.15, 0.15]), 0.95)
        _shade_tris(ax, manifold_to_trimesh(scr + hd).vertices[manifold_to_trimesh(scr + hd).faces], np.array([0.20, 0.24, 0.29]), 0.98)

    # 4× M3 Float-Slot Guide Screws
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            gpin = cyl_y(sx * 42.0, 26.0, 44.0, MOTOR_Z + sz * 15.0, 3.0, 16)
            _shade_tris(ax, manifold_to_trimesh(gpin).vertices[manifold_to_trimesh(gpin).faces], np.array([0.20, 0.24, 0.29]), 0.98)

    ax.set_xlim(-55, 55)
    ax.set_ylim(20, 70)
    ax.set_zlim(-75, 5)
    ax.set_box_aspect([110, 50, 80])
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (+Motor Side, mm)")
    ax.set_zlabel("Z (mm)")
    ax.set_title("Spring Suspension Detail: Gold Springs + M3 Tightening Screws + ±3mm Float Guide Pins", fontsize=9.5)
    ax.view_init(elev=16, azim=-42)
    plt.tight_layout()
    spr_path = os.path.join(IMG_DIR, "spring_suspension_detail.png")
    plt.savefig(spr_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {spr_path}")

    # 6. Side-by-Side Cutaway: Exact M3x30mm Screw + Captive Nut + Washer + Spring Tightening Guide
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.8), sharey=True)
    for idx, (ax, title, screw_rise, force_lbl) in enumerate([
        (axes[0], "A. Resting / Light Preload (0 mm tighten)", 0.0, "Light upward push\n(for <3 kg load)"),
        (axes[1], "B. Tightened (+6 mm upward turn)", 6.0, "Strong upward grip\n(for 5–10 kg load\n+ still absorbs bumps)"),
    ]):
        ax.set_aspect("equal")
        # Motor housing bottom + stepped pocket (orange)
        # Housing spans Z = -36.7 upward; outer pocket 12.8mm to -34.7, inner 8.6mm to -33.2
        housing_poly = plt.Polygon([
            (-16, -24), (16, -24), (16, -36.7), (6.4, -36.7), (6.4, -34.7),
            (4.3, -34.7), (4.3, -33.2), (-4.3, -33.2), (-4.3, -34.7), (-6.4, -34.7),
            (-6.4, -36.7), (-16, -36.7)
        ], facecolor="#fb923c", edgecolor="#9a3412", lw=1.5, alpha=0.85, label="Motor Housing Pocket")
        ax.add_patch(housing_poly)

        # 8mm Shelf with captive M3 hex nut trap (blue)
        shelf_l = plt.Polygon([(-16, -66), (-1.7, -66), (-1.7, -61), (-3.2, -61), (-3.2, -58), (-16, -58)],
                              facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85, label="8 mm Shelf (right_carriage)")
        shelf_r = plt.Polygon([(1.7, -66), (16, -66), (16, -58), (3.2, -58), (3.2, -61), (1.7, -61)],
                              facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85)
        ax.add_patch(shelf_l)
        ax.add_patch(shelf_r)

        # Captive M3 Steel Hex Nut in trap (Z = -61 to -58.6)
        ax.add_patch(plt.Rectangle((-2.85, -61.0), 5.7, 2.4, facecolor="#475569", edgecolor="#0f172a", lw=1.2, label="Captive M3 Steel Nut"))

        # M3 x 30mm Screw (threads upward from below shelf)
        tip_z = -58.0 + screw_rise
        head_z0 = tip_z - 33.0
        ax.add_patch(plt.Rectangle((-1.5, tip_z - 30.0), 3.0, 30.0, facecolor="#94a3b8", edgecolor="#1e293b", lw=1.2, label="M3 × 30 mm Steel Screw"))
        ax.add_patch(plt.Rectangle((-2.75, head_z0), 5.5, 3.0, facecolor="#64748b", edgecolor="#0f172a", lw=1.2))

        # Wide M3 Washer on screw tip (pushes bottom of spring!)
        washer_z0 = tip_z
        washer_z1 = washer_z0 + 1.2
        ax.add_patch(plt.Rectangle((-5.0, washer_z0), 10.0, 1.2, facecolor="#e2e8f0", edgecolor="#0f172a", lw=1.2, label="Wide M3 Steel Washer"))

        # 25 mm Die Spring (from washer_z1 up to pocket roof -33.2)
        spr_bot = washer_z1
        spr_top = -33.2
        # Draw zig-zag coils inside spring envelope
        ax.add_patch(plt.Rectangle((-4.0, spr_bot), 8.0, spr_top - spr_bot, facecolor="#fecaca", edgecolor="#dc2626", lw=1.2, alpha=0.55, label="8×25 mm Die Spring"))
        coils = 6
        ys = np.linspace(spr_bot + 0.5, spr_top - 0.5, coils * 2 + 1)
        xs = [(-3.6 if i % 2 == 0 else 3.6) for i in range(len(ys))]
        ax.plot(xs, ys, color="#b91c1c", lw=2.0)

        # Arrows & Callouts
        ax.annotate("", xy=(0, spr_top + 6.5), xytext=(0, spr_top + 0.5),
                    arrowprops=dict(arrowstyle="->", color="#065f46", lw=2.5))
        ax.text(0, -25.8, force_lbl, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#065f46")

        if idx == 1:
            ax.annotate("Turn clockwise\nfrom below (+6 mm)", xy=(0, head_z0), xytext=(6.5, head_z0 - 2),
                        arrowprops=dict(arrowstyle="->", color="#1e293b", lw=1.5), fontsize=8.5, fontweight="bold")
        else:
            ax.annotate("Captive M3 Nut\n(stops plastic strip)", xy=(2.85, -59.8), xytext=(6.0, -56.5),
                        arrowprops=dict(arrowstyle="->", color="#1e3a8a", lw=1.2), fontsize=8, fontweight="bold", color="#1e3a8a")
            ax.annotate("Wide M3 Washer\n(pushes spring evenly)", xy=(5.0, washer_z0 + 0.6), xytext=(6.5, -49.0),
                        arrowprops=dict(arrowstyle="->", color="#334155", lw=1.2), fontsize=8, fontweight="bold", color="#334155")

        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_xlim(-18, 22)
        ax.set_ylim(-94, -20)
        ax.set_xlabel("X (mm)")
        ax.grid(True, linestyle="--", alpha=0.35)

    axes[0].set_ylabel("Z — Vertical Height (mm)")
    axes[0].legend(loc="lower left", fontsize=7.5, framealpha=0.92)
    plt.suptitle("How to Assemble & Tighten the M3 × 30 mm Spring Preload", fontsize=12, fontweight="bold")
    plt.tight_layout()
    t_path = os.path.join(IMG_DIR, "spring_tightening_diagram.png")
    plt.savefig(t_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {t_path}")

    # 7. Clear Cutaway Diagram: How F624ZZ Bearings are Hosted on M3 Bolt + Sleeve + Standoffs
    fig, ax = plt.subplots(figsize=(10, 6.8))
    ax.set_aspect("equal")

    # I-Beam Lower Flange (left side, Y = 0..27.5, Z = 0..6)
    ax.add_patch(plt.Rectangle((0, 0), 27.5, 6.0, facecolor="#94a3b8", edgecolor="#334155", lw=1.5, label="I-Beam Lower Flange"))
    ax.add_patch(plt.Rectangle((0, 6.0), 2.5, 22.0, facecolor="#94a3b8", edgecolor="#334155", lw=1.5))

    # Carriage Outer Spine (Y = 27.8..33.8) + Top/Bottom Tie Bars & Inner Cheeks (Y = 17.2..21.2)
    ax.add_patch(plt.Rectangle((27.8, -20.0), 6.0, 45.0, facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85, label="Carriage Outer Spine & Cheek"))
    ax.add_patch(plt.Rectangle((17.2, 21.0), 16.6, 4.0, facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85))
    ax.add_patch(plt.Rectangle((17.2, 8.5), 4.0, 16.5, facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85))
    ax.add_patch(plt.Rectangle((17.2, -20.0), 16.6, 3.5, facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85))
    ax.add_patch(plt.Rectangle((17.2, -20.0), 4.0, 17.5, facecolor="#3b82f6", edgecolor="#1e3a8a", lw=1.5, alpha=0.85))

    # Draw Top (Z = 12.5) and Bottom (Z = -6.5) F624ZZ + 0.8mm Standoffs + M3 Sleeve + M3x25mm Bolt + Locknut
    for bz, lbl_suffix in [(TOP_BEARING_Z, "Top (Fixed Hole)"), (BOT_BEARING_Z, "Bottom (±1.5mm Slot)")]:
        # 0.8 mm Standoffs (Y = 21.2..22.0 and 27.0..27.8, dia = 7.2 -> R = 3.6)
        ax.add_patch(plt.Rectangle((21.2, bz - 3.6), 0.8, 7.2, facecolor="#60a5fa", edgecolor="#1e3a8a", lw=1.0, label="0.8mm Standoff Boss" if bz > 0 else None))
        ax.add_patch(plt.Rectangle((27.0, bz - 3.6), 0.8, 7.2, facecolor="#60a5fa", edgecolor="#1e3a8a", lw=1.0))

        # F624ZZ Outer Ring (Y = 22.0..27.0, OD = 13 -> R = 6.5) + Flange (Y = 26.0..27.0, OD = 15 -> R = 7.5)
        ax.add_patch(plt.Rectangle((22.0, bz - 6.5), 5.0, 13.0, facecolor="#e2e8f0", edgecolor="#0f172a", lw=1.4, label="F624ZZ Bearing (4×13×5 mm)" if bz > 0 else None))
        ax.add_patch(plt.Rectangle((26.0, bz - 7.5), 1.0, 15.0, facecolor="#cbd5e1", edgecolor="#0f172a", lw=1.2))

        # Bearing M3 Sleeve (Y = 22.0..27.0, OD = 3.95 -> R = 1.98)
        ax.add_patch(plt.Rectangle((22.0, bz - 2.0), 5.0, 4.0, facecolor="#f97316", edgecolor="#9a3412", lw=1.2, label="bearing_m3_sleeve_pla (4mm→M3)" if bz > 0 else None))

        # M3 x 25mm Screw (Y = 14.2..36.8, dia = 3.0) + Head (Y = 33.8..36.8) + Locknut (Y = 14.2..17.2)
        ax.add_patch(plt.Rectangle((14.2, bz - 1.5), 19.6, 3.0, facecolor="#64748b", edgecolor="#0f172a", lw=1.1, label="M3 × 25 mm Screw + Locknut" if bz > 0 else None))
        ax.add_patch(plt.Rectangle((33.8, bz - 2.75), 3.0, 5.5, facecolor="#475569", edgecolor="#0f172a", lw=1.2))
        ax.add_patch(plt.Rectangle((14.2, bz - 2.85), 3.0, 5.7, facecolor="#475569", edgecolor="#0f172a", lw=1.2))

    # Callout Annotations
    ax.annotate("M3 × 25 mm Screw\nfrom outside", xy=(36.8, TOP_BEARING_Z), xytext=(38.5, 16.0),
                arrowprops=dict(arrowstyle="->", color="#1e293b", lw=1.4), fontsize=8.5, fontweight="bold")
    ax.annotate("0.8 mm Standoffs clamp\nONLY the inner race\n(outer race spins free!)", xy=(21.6, TOP_BEARING_Z + 2.5), xytext=(6.0, 23.0),
                arrowprops=dict(arrowstyle="->", color="#1e3a8a", lw=1.4), fontsize=8.5, fontweight="bold", color="#1e3a8a")
    ax.annotate("Orange M3 Sleeve fills\n4 mm bearing bore", xy=(24.5, TOP_BEARING_Z - 1.8), xytext=(5.0, 12.5),
                arrowprops=dict(arrowstyle="->", color="#c2410c", lw=1.4), fontsize=8.5, fontweight="bold", color="#c2410c")
    ax.annotate("M3 Locknut\non inside cheek", xy=(14.2, BOT_BEARING_Z), xytext=(2.5, -13.0),
                arrowprops=dict(arrowstyle="->", color="#1e293b", lw=1.4), fontsize=8.5, fontweight="bold")
    ax.annotate("Flange guides along\nouter edge of I-beam", xy=(26.5, -13.5), xytext=(37.5, -15.5),
                arrowprops=dict(arrowstyle="->", color="#334155", lw=1.4), fontsize=8.5, fontweight="bold")

    ax.set_xlim(-2, 54)
    ax.set_ylim(-23, 30)
    ax.set_xlabel("Y — Across Flange Edge (mm)")
    ax.set_ylabel("Z — Vertical Height (mm)")
    ax.set_title("How F624ZZ Bearings Are Hosted Inside Carriage Clevis (M3 Bolt + Sleeve + Standoffs)", fontsize=10.5, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower left", fontsize=7.5, framealpha=0.92)
    plt.tight_layout()
    bdiag_path = os.path.join(IMG_DIR, "bearing_mounting_diagram.png")
    plt.savefig(bdiag_path, dpi=200)
    plt.close()
    print(f"  [RENDER] Saved {bdiag_path}")


def build_tpu_gt2_pulley_sleeve() -> Manifold:
    """TPU 95A compliant tyre (26 mm OD, 7.5 mm wide, 12.4 mm ID) that snaps onto a standard 20T aluminum GT2 pulley."""
    w = 7.5
    outer = Manifold.cylinder(w, WHEEL_OD / 2.0, WHEEL_OD / 2.0, CIRC_SEGMENTS)
    inner = cyl_z(0.0, 0.0, -1.0, w + 1.0, 12.4)
    cuts = [inner]
    for i in range(12):
        a = i * (2.0 * math.pi / 12.0)
        r_mid = (12.4 / 2.0 + WHEEL_OD / 2.0) / 2.0 + 0.4
        cuts.append(cyl_z(r_mid * math.cos(a), r_mid * math.sin(a), -1.0, w + 1.0, 2.4, 14))
    for i in range(24):
        a = i * (2.0 * math.pi / 24.0)
        cuts.append(cyl_z((WHEEL_OD / 2.0) * math.cos(a), (WHEEL_OD / 2.0) * math.sin(a), -1.0, w + 1.0, 1.2, 12))
    return outer - Manifold.compose(cuts)


def build_bearing_m3_sleeve() -> Manifold:
    """Printable M3-to-4mm bushing sleeve (8×) so M3 bolts fit F624ZZ 4mm bores with zero slop."""
    outer = cyl_z(0.0, 0.0, 0.0, BEARING_W, 3.95, 32)
    inner = cyl_z(0.0, 0.0, -0.5, BEARING_W + 0.5, 3.15, 32)
    return outer - inner


def main():
    print("Building IBeamCart (PRD-003) watertight STLs...")
    exported = {
        "left_carriage_pla.stl": validate_and_export(build_left_carriage(), "left_carriage_pla.stl"),
        "right_carriage_pla.stl": validate_and_export(build_right_carriage(), "right_carriage_pla.stl"),
        "center_payload_bridge_pla.stl": validate_and_export(build_center_payload_bridge(), "center_payload_bridge_pla.stl"),
        "dual_motor_housing_pla.stl": validate_and_export(build_dual_motor_housing(), "dual_motor_housing_pla.stl"),
        "housing_cover_pla.stl": validate_and_export(build_housing_cover(), "housing_cover_pla.stl"),
        "drive_wheel_hub_pla.stl": validate_and_export(build_drive_wheel_hub(), "drive_wheel_hub_pla.stl"),
        "tpu_gripper_tyre_tpu.stl": validate_and_export(build_tpu_gripper_tyre(), "tpu_gripper_tyre_tpu.stl"),
        "tpu_gt2_pulley_sleeve_tpu.stl": validate_and_export(build_tpu_gt2_pulley_sleeve(), "tpu_gt2_pulley_sleeve_tpu.stl"),
        "bearing_m3_sleeve_pla.stl": validate_and_export(build_bearing_m3_sleeve(), "bearing_m3_sleeve_pla.stl"),
    }
    render_assembly_images(exported)
    print("Done! All 9 STLs verified watertight & single-body.")


if __name__ == "__main__":
    main()

