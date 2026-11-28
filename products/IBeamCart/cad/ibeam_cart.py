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
    return _build_carriage_side(-1.0)


def build_right_carriage() -> Manifold:
    """Right (+Y) carriage with M4 vertical preload slots for the dual motor housing."""
    base = _build_carriage_side(+1.0)
    # Add central stiffening gusset plate on +Y face for motor housing mounting
    y_plate_in = CLEVIS_OUTER_Y - WALL_T
    y_plate_out = MOTOR_FACE_Y - 1.0  # 35.0 mm (leaves 1 mm shim/preload pad)
    plate = box_at(0.0, (y_plate_in + y_plate_out) / 2.0, 96.0, y_plate_out - y_plate_in, BRIDGE_Z_BOT, TOP_BEARING_Z + 2.0)

    # Cut center clearance window for the 2× TPU wheels & motor shafts
    window = box_at(0.0, (y_plate_in + y_plate_out) / 2.0, 74.0, y_plate_out - y_plate_in + 4.0, MOTOR_Z - 13.0, MOTOR_Z + 13.0)

    # 4× M3 vertical preload slots for bolting dual_motor_housing_pla.stl
    slots = []
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            mx = sx * 42.0
            mz = MOTOR_Z + sz * 15.0
            slots.append(slot_y_z(mx, y_plate_in - 1.0, y_plate_out + 1.0, mz, 4.0, M3_CLEAR))

    return (base + plate) - (window + Manifold.compose(slots))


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
        # 4× M3 NEMA 17 mounting holes
        for hx in (-1.0, 1.0):
            for hz in (-1.0, 1.0):
                cutouts.append(cyl_y(mx + hx * NEMA17_PITCH / 2.0, y0 - 1.0, y1 + 1.0, MOTOR_Z + hz * NEMA17_PITCH / 2.0, M3_CLEAR))

    # 4× M3 tap holes matching right_carriage preload slots
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cutouts.append(cyl_y(sx * 42.0, y0 - 1.0, y1 + 1.0, MOTOR_Z + sz * 15.0, M3_TAP))

    # 4× M3 cover mounting holes at outer rib ends
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cutouts.append(cyl_y(sx * 48.0, rib_y1 - 8.0, rib_y1 + 1.0, MOTOR_Z + sz * 17.0, M3_TAP))

    return body - Manifold.compose(cutouts)


def build_housing_cover() -> Manifold:
    """Protective ventilated rear cover for the dual NEMA 17 housing."""
    y0 = MOTOR_FACE_Y + 44.0
    y1 = y0 + 5.0
    plate = box_at(0.0, (y0 + y1) / 2.0, 100.0, 5.0, MOTOR_Z - 24.0, MOTOR_Z + 24.0)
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
    """TPU 95A high-friction sleeve (30 mm OD, 10 mm wide, ribbed tread)."""
    outer = Manifold.cylinder(WHEEL_W, WHEEL_OD / 2.0, WHEEL_OD / 2.0, CIRC_SEGMENTS)
    inner = cyl_z(0.0, 0.0, -1.0, WHEEL_W + 1.0, HUB_OD - 0.2)

    # Matching 12 internal spline pockets + 24 subtle outer grip grooves
    cuts = [inner]
    for i in range(12):
        a = i * (2.0 * math.pi / 12.0)
        cuts.append(cyl_z((HUB_OD / 2.0) * math.cos(a), (HUB_OD / 2.0) * math.sin(a), -1.0, WHEEL_W + 1.0, 2.1, 16))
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
    ax.add_patch(plt.Rectangle((-28, BRIDGE_Z_BOT - 6), 56, 6, facecolor="#475569", edgecolor="#0f172a", lw=1.2, alpha=0.85, label="Payload Bridge (M6 Mount)"))

    # Annotations
    ax.annotate("Top F624ZZ\n(carries hanging load)", xy=(-BEARING_Y, TOP_BEARING_Z + 6), xytext=(-54, 28),
                arrowprops=dict(arrowstyle="->", color="#1e293b"), fontsize=9, fontweight="bold")
    ax.annotate("TPU Wheel presses UP\nagainst flange underside", xy=(WHEEL_Y_CENTER, 0.0), xytext=(5, 22),
                arrowprops=dict(arrowstyle="->", color="#065f46"), fontsize=9, fontweight="bold", color="#065f46")
    ax.annotate("Single-Side Dual NEMA 17\nHousing (+Y side)", xy=(MOTOR_FACE_Y + 26, MOTOR_Z), xytext=(42, -45),
                arrowprops=dict(arrowstyle="->", color="#9a3412"), fontsize=9, fontweight="bold", color="#9a3412")

    ax.set_xlim(-60, 92)
    ax.set_ylim(-52, 56)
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
        "bearing_m3_sleeve_pla.stl": validate_and_export(build_bearing_m3_sleeve(), "bearing_m3_sleeve_pla.stl"),
    }
    render_assembly_images(exported)
    print("Done! All 8 STLs verified watertight & single-body.")


if __name__ == "__main__":
    main()

