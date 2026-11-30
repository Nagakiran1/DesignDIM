"""
StereoToF (PRD-002): 3D-Printable Clamshell Housing for
Waveshare AR0144 2MP Stereo USB Camera + SmartElex VL53L5CX ToF Imager

Coordinate System:
- Origin (0, 0, 0) in X-Y is the optical/PCB center of the AR0144 stereo camera.
- Z = 0 is the flat bottom face of `bottom_case.stl` (flush tabletop/bracket mount).
- Lenses and ToF sensor face +Z (forward).
- USB Type-C connector exits at -Y (bottom edge of the AR0144 PCB).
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
# WAVESHARE AR0144 STEREO USB CAMERA (A) PARAMETERS (mm)
# Verified from official Waveshare outline drawing
# -----------------------------------------------------------------------------
CAM_PCB_W = 66.00
CAM_PCB_H = 30.00
CAM_PCB_T = 1.60
CAM_PCB_CORNER_R = 2.00

CAM_HOLE_PITCH_X = 60.00        # ±30.00 mm
CAM_HOLE_PITCH_Y = 24.00        # ±12.00 mm
CAM_HOLE_DIA = 3.20             # M3 mounting holes

CAM_BASELINE = 52.00            # Lens center-to-center (±26.00 mm)
CAM_LENS_DIA = 14.00            # Lens barrel OD
CAM_LENS_HOLDER_SIZE = 13.10    # Square lens holder base
CAM_LENS_PROTRUSION = 17.72     # Front of PCB to lens tip

# -----------------------------------------------------------------------------
# SMARTELEX TOF IMAGER VL53L5CX PARAMETERS (mm)
# (Verify against physical board; adjust if needed and re-run)
# -----------------------------------------------------------------------------
TOF_PCB_W = 25.40               # 1.0 inch
TOF_PCB_H = 25.40               # 1.0 inch
TOF_TOTAL_T = 5.00              # PCB + sensor module height
TOF_HOLE_PITCH_X = 20.32        # 0.8 inch (±10.16 mm)
TOF_HOLE_PITCH_Y = 20.32        # 0.8 inch (±10.16 mm)
TOF_MOUNT_TAP_DIA = 2.10        # M2.5 self-tapping pilot bore

# -----------------------------------------------------------------------------
# HOUSING & PRINT TOLERANCE PARAMETERS (mm)
# -----------------------------------------------------------------------------
PCB_XY_CLEARANCE = 0.50         # Radial clearance around AR0144 PCB
WALL_T = 3.00                   # Outer perimeter wall thickness
OUTER_CORNER_R = 5.50
CIRC_SEGMENTS = 48

CAVITY_W = CAM_PCB_W + 2 * PCB_XY_CLEARANCE   # 67.00 mm
CAVITY_H = CAM_PCB_H + 2 * PCB_XY_CLEARANCE   # 31.00 mm
OUTER_W = CAVITY_W + 2 * WALL_T               # 73.00 mm
OUTER_H = CAVITY_H + 2 * WALL_T               # 37.00 mm

# Z-Stackup
BOTTOM_FLOOR_T = 2.40           # Z: 0.0 -> 2.4 mm
REAR_CAVITY_H = 4.00            # Z: 2.4 -> 6.4 mm (USB-C body + lens screws)
PCB_Z_BOT = BOTTOM_FLOOR_T + REAR_CAVITY_H    # 6.40 mm
PCB_Z_TOP = PCB_Z_BOT + CAM_PCB_T             # 8.00 mm
SPLIT_Z = 8.20                  # Clamshell parting plane
LIP_H = 1.50                    # Alignment lip height
LIP_T = 1.40                    # Alignment lip wall thickness

TOP_Z = 25.00                   # Front lens bezel face (lenses sit ~0.7mm proud)
FRONT_WALL_T = 3.20             # Front bezel thickness around lenses

# Fasteners & Cutouts
M3_TAP_DIA = 2.70               # M3 direct-tap pilot bore in bottom standoffs
M3_CLEAR_DIA = 3.40             # M3 clearance bore in top case
M3_CBORE_DIA = 6.20             # M3 socket head counterbore (DIN 912)
M3_CBORE_DEPTH = 5.00           # 5.0 mm deep from TOP_Z (screw seats at Z = 20.0 mm)
STANDOFF_OD = 5.60              # Slim standoff matching Ø5.0 mm PCB pad (clears SMD parts)
TOP_BOSS_OD = 8.20              # Upper boss around 5.0 mm deep counterbore seat

LENS_CUTOUT_DIA = CAM_LENS_DIA + 0.80         # 14.80 mm (0.4 mm radial clearance)
TOF_POCKET_W = TOF_PCB_W + 0.60               # 26.00 mm
TOF_POCKET_H = TOF_PCB_H + 0.60               # 26.00 mm
TOF_POCKET_DEPTH = 5.20                       # Pocket depth for VL53L5CX PCB + Qwiic
TOF_FRONT_Z = 34.00                           # Raised center ToF bezel face (+9mm forward)
TOF_BRIDGE_BOT_Z = 26.00                      # Gives 20.8mm total depth behind ToF PCB for pins + DuPont!

# Bottom-Edge 6-DOF Hand Mounting Plate (15 x 30 mm, on -Y wire-exit side of bottom_case)
MOUNT_PLATE_W = 30.00           # 30 mm along X
MOUNT_PLATE_D = 15.00           # Extends 15 mm out from -Y side of bottom_case
MOUNT_PLATE_T = 5.00            # 5 mm thick, flush at Z = 0
MOUNT_HOLE_PITCH_X = 21.00      # 21.0 mm between the 2x M3 screws (±10.5 mm in X)
MOUNT_HOLE_OFFSET_Y = 7.50      # Center of 15 mm plate depth (7.5 mm from -Y wall)


# -----------------------------------------------------------------------------
# GEOMETRY HELPERS
# -----------------------------------------------------------------------------
def rounded_rect_cs(w: float, h: float, r: float, segments: int = 32) -> CrossSection:
    """Create a 2D rounded rectangle CrossSection centered at (0, 0)."""
    r = min(r, w / 2.0 - 1e-4, h / 2.0 - 1e-4)
    if r <= 0:
        return CrossSection.square([w, h], center=True)
    inner_w = w - 2.0 * r
    inner_h = h - 2.0 * r
    base = CrossSection.square([inner_w, inner_h], center=True)
    return base.offset(r, join_type=0, circular_segments=segments) if hasattr(base, "offset") else _rounded_rect_hull(w, h, r, segments)


def _rounded_rect_hull(w: float, h: float, r: float, segments: int = 32) -> CrossSection:
    """Fallback rounded rectangle using union of 4 corner circles + hull."""
    dx = w / 2.0 - r
    dy = h / 2.0 - r
    pts = []
    segs_per_corner = max(4, segments // 4)
    corners = [(dx, dy, 0.0), (-dx, dy, math.pi / 2), (-dx, -dy, math.pi), (dx, -dy, 3 * math.pi / 2)]
    for cx, cy, start_a in corners:
        for i in range(segs_per_corner + 1):
            a = start_a + (math.pi / 2) * (i / segs_per_corner)
            pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return CrossSection([pts])


def rounded_box(w: float, h: float, z0: float, z1: float, r: float, segments: int = CIRC_SEGMENTS) -> Manifold:
    """Extrude a rounded rectangle centered at (0, 0) from z0 to z1."""
    cs = _rounded_rect_hull(w, h, r, segments)
    return Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def cyl_at(x: float, y: float, z0: float, z1: float, dia: float, segments: int = CIRC_SEGMENTS) -> Manifold:
    """Vertical cylinder from z0 to z1 at (x, y)."""
    return Manifold.cylinder(z1 - z0, dia / 2.0, dia / 2.0, segments).translate([x, y, z0])


def box_at(cx: float, cy: float, w: float, h: float, z0: float, z1: float) -> Manifold:
    """Axis-aligned box centered at (cx, cy) from z0 to z1."""
    return Manifold.cube([w, h, z1 - z0], center=True).translate([cx, cy, (z0 + z1) / 2.0])


def manifold_to_trimesh(m: Manifold) -> trimesh.Trimesh:
    """Convert a Manifold3D object to a Trimesh object."""
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=False)


def validate_and_export(m: Manifold, filename: str) -> trimesh.Trimesh:
    """Verify watertightness & single connected body, then export STL."""
    tm = manifold_to_trimesh(m)
    path = os.path.join(STL_DIR, filename)
    tm.export(path)
    bodies = len(tm.split(only_watertight=False))
    status = "WATERTIGHT" if tm.is_watertight else "NON-WATERTIGHT"
    print(f"  [{status}] {filename}: {len(tm.faces)} faces, {len(tm.vertices)} verts, {bodies} body, vol={tm.volume:.1f} mm^3")
    assert tm.is_watertight, f"{filename} is not watertight!"
    assert bodies == 1, f"{filename} has {bodies} disconnected bodies!"
    return tm


# -----------------------------------------------------------------------------
# PART 1: BOTTOM CASE
# -----------------------------------------------------------------------------
def build_bottom_case() -> Manifold:
    """Build monolithic flat-bottom rear housing with AR0144 standoffs, alignment lip & USB-C slot."""
    # Outer shell Z: 0 -> SPLIT_Z
    shell = rounded_box(OUTER_W, OUTER_H, 0.0, SPLIT_Z, OUTER_CORNER_R)

    # Inner cavity Z: BOTTOM_FLOOR_T -> SPLIT_Z
    cavity = rounded_box(CAVITY_W, CAVITY_H, BOTTOM_FLOOR_T, SPLIT_Z + 0.1, 2.5)
    body = shell - cavity

    # Perimeter alignment lip (stepped tongue) Z: SPLIT_Z -> SPLIT_Z + LIP_H
    lip_outer = rounded_box(CAVITY_W + 2 * LIP_T, CAVITY_H + 2 * LIP_T, SPLIT_Z, SPLIT_Z + LIP_H, 3.5)
    lip_inner = rounded_box(CAVITY_W, CAVITY_H, SPLIT_Z - 0.1, SPLIT_Z + LIP_H + 0.1, 2.5)
    body = body + (lip_outer - lip_inner)

    # 4x AR0144 PCB corner standoffs + M3 pilot tap bores
    hx = CAM_HOLE_PITCH_X / 2.0
    hy = CAM_HOLE_PITCH_Y / 2.0
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            boss = cyl_at(sx, sy, BOTTOM_FLOOR_T - 0.2, PCB_Z_BOT, STANDOFF_OD)
            bore = cyl_at(sx, sy, 1.0, PCB_Z_BOT + 0.2, M3_TAP_DIA)
            body = (body + boss) - bore

    # Bottom-edge (-Y) 15x30mm mounting plate (flush at Z = 0, below the wire exit)
    # Overlaps 3mm into the -Y wall for a solid manifold fusion
    plate_cy = -OUTER_H / 2.0 - MOUNT_PLATE_D / 2.0 + 1.5
    plate = rounded_box(MOUNT_PLATE_W, MOUNT_PLATE_D + 3.0, 0.0, MOUNT_PLATE_T, 3.0).translate([0.0, plate_cy, 0.0])
    body = body + plate

    # 2x M3 mounting holes spaced 21.0 mm apart (X = ±10.5 mm), centered at Y = -26.0 mm
    hy_plate = -OUTER_H / 2.0 - MOUNT_HOLE_OFFSET_Y
    for sx in (-MOUNT_HOLE_PITCH_X / 2.0, MOUNT_HOLE_PITCH_X / 2.0):
        hole = cyl_at(sx, hy_plate, -0.2, MOUNT_PLATE_T + 0.2, M3_CLEAR_DIA)
        cbore = cyl_at(sx, hy_plate, MOUNT_PLATE_T - 2.4, MOUNT_PLATE_T + 0.2, M3_CBORE_DIA)
        body = body - hole - cbore

    # Wire pass-through hole in the 15x30mm plate to route USB-C & I2C wires to the back side (-Z)
    wire_pass = box_at(0.0, -OUTER_H / 2.0 - 4.0, 12.0, 7.5, -0.2, MOUNT_PLATE_T + 0.2)
    body = body - wire_pass

    # USB Type-C bottom-center cable exit slot (Y = -OUTER_H/2)
    usbc_slot = box_at(0.0, -OUTER_H / 2.0, 14.0, WALL_T + 4.0, BOTTOM_FLOOR_T, SPLIT_Z + LIP_H + 0.2)
    # Left-side I2C wire exit slot (aligned under VL53L5CX left-side GND/3V3/SDA/SCL pins)
    i2c_slot = box_at(-12.5, -OUTER_H / 2.0, 8.0, WALL_T + 4.0, BOTTOM_FLOOR_T + 1.0, SPLIT_Z + LIP_H + 0.2)

    body = body - usbc_slot - i2c_slot

    return body


# -----------------------------------------------------------------------------
# PART 2: TOP CASE (FRONT BEZEL + CENTRAL VL53L5CX BAY)
# -----------------------------------------------------------------------------
def build_top_case() -> Manifold:
    """Build front clamshell cover with dual lens bezels and central VL53L5CX ToF bay."""
    # Outer shell Z: SPLIT_Z -> TOP_Z
    shell = rounded_box(OUTER_W, OUTER_H, SPLIT_Z, TOP_Z, OUTER_CORNER_R)

    # Inner cavity Z: SPLIT_Z -> TOP_Z - FRONT_WALL_T
    cavity_top = TOP_Z - FRONT_WALL_T
    cavity = rounded_box(CAVITY_W, CAVITY_H, SPLIT_Z - 0.1, cavity_top, 2.5)
    body = shell - cavity

    # Mating alignment groove for bottom_case lip (0.25 mm radial clearance)
    groove = rounded_box(CAVITY_W + 2 * LIP_T + 0.50, CAVITY_H + 2 * LIP_T + 0.50, SPLIT_Z - 0.1, SPLIT_Z + LIP_H + 0.25, 3.8)
    body = body - groove

    # 4x Corner M3 screw bosses protruding 5.0 mm deep inside from cavity_top (Z=21.8 -> 16.8 mm)
    hx = CAM_HOLE_PITCH_X / 2.0
    hy = CAM_HOLE_PITCH_Y / 2.0
    cbore_seat_z = TOP_Z - M3_CBORE_DEPTH
    boss_bot_z = cavity_top - 5.00
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            boss = cyl_at(sx, sy, boss_bot_z, cavity_top + 0.2, TOP_BOSS_OD)
            body = body + boss

    # Central VL53L5CX ToF bridge block (raised forward to TOF_FRONT_Z = 34.0 mm)
    # Also cut a matching 26x26mm interior riser shaft from cavity_top (21.8mm) up to TOF_BRIDGE_BOT_Z (26.0mm)
    bridge_w = TOF_POCKET_W + 3.4   # 29.4 mm
    bridge_h = TOF_POCKET_H + 3.4   # 29.4 mm
    bridge = rounded_box(bridge_w, bridge_h, cavity_top - 0.5, TOF_FRONT_Z, 2.5)
    body = body + bridge

    # Hollow out the underside of the ToF riser up to TOF_BRIDGE_BOT_Z so pins/DuPont have 20.8mm depth
    riser_hollow = rounded_box(TOF_POCKET_W - 1.0, TOF_POCKET_H - 1.0, cavity_top - 0.6, TOF_BRIDGE_BOT_Z, 1.5)
    body = body - riser_hollow

    # Cut 4x M3 clearance + counterbore holes AFTER adding bosses
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            clear_hole = cyl_at(sx, sy, boss_bot_z - 0.2, TOP_Z + 0.2, M3_CLEAR_DIA)
            cbore = cyl_at(sx, sy, TOP_Z - M3_CBORE_DEPTH, TOP_Z + 0.2, M3_CBORE_DIA)
            body = body - clear_hole - cbore

    # Cut 2x circular lens bezels at X = ±26.0 mm
    for lx in (-CAM_BASELINE / 2.0, CAM_BASELINE / 2.0):
        lens_hole = cyl_at(lx, 0.0, cavity_top - 0.2, TOP_Z + 0.2, LENS_CUTOUT_DIA)
        body = body - lens_hole

    # Cut central VL53L5CX ToF pocket from front (Z: TOF_FRONT_Z - TOF_POCKET_DEPTH -> TOF_FRONT_Z)
    pocket_floor_z = TOF_FRONT_Z - TOF_POCKET_DEPTH
    tof_pocket = rounded_box(TOF_POCKET_W, TOF_POCKET_H, pocket_floor_z, TOF_FRONT_Z + 0.2, 1.0)
    body = body - tof_pocket

    # Cut 4x M2.5 pilot tap holes for VL53L5CX in the pocket floor
    thx = TOF_HOLE_PITCH_X / 2.0
    thy = TOF_HOLE_PITCH_Y / 2.0
    for sx in (-thx, thx):
        for sy in (-thy, thy):
            tof_hole = cyl_at(sx, sy, TOF_BRIDGE_BOT_Z - 0.2, pocket_floor_z + 0.2, TOF_MOUNT_TAP_DIA)
            body = body - tof_hole

    # Cut left-side 6-pin header clearance slot (GND, 3V3, SDA, SCL, INT, RST; 6*2.54 = 15.24mm)
    # 4.6 x 16.2 mm slot gives full clearance for soldered pins + female DuPont connectors (20.8mm depth to AR0144 PCB)
    left_pin_slot = box_at(-10.6, 0.0, 4.6, 16.2, TOF_BRIDGE_BOT_Z - 0.2, pocket_floor_z + 0.2)
    # Cut right-side 3-pin header clearance slot (3*2.54 = 7.62mm)
    right_pin_slot = box_at(10.6, 0.0, 3.8, 9.6, TOF_BRIDGE_BOT_Z - 0.2, pocket_floor_z + 0.2)
    # Cut bottom Qwiic connector / cable pass-through slot in ToF pocket floor
    tof_cable_slot = box_at(0.0, -10.5, 10.0, 5.0, TOF_BRIDGE_BOT_Z - 0.2, pocket_floor_z + 0.2)
    body = body - left_pin_slot - right_pin_slot - tof_cable_slot

    # Matching upper half of USB-C & left-side I2C cable exit notches on bottom wall
    usbc_top = box_at(0.0, -OUTER_H / 2.0, 14.0, WALL_T + 4.0, SPLIT_Z - 0.2, SPLIT_Z + LIP_H + 1.5)
    i2c_top = box_at(-12.5, -OUTER_H / 2.0, 8.0, WALL_T + 4.0, SPLIT_Z - 0.2, SPLIT_Z + LIP_H + 1.5)
    body = body - usbc_top - i2c_top

    return body


# -----------------------------------------------------------------------------
# MOCK ELECTRONICS (FOR VISUALIZATION ONLY)
# -----------------------------------------------------------------------------
def build_mock_ar0144() -> tuple[Manifold, Manifold]:
    """Return (pcb_and_usbc, dual_lenses) manifolds at their assembled Z positions."""
    pcb = rounded_box(CAM_PCB_W, CAM_PCB_H, PCB_Z_BOT, PCB_Z_TOP, CAM_PCB_CORNER_R)
    usbc = box_at(0.0, -CAM_PCB_H / 2.0 + 3.0, 9.0, 7.5, PCB_Z_BOT - 3.2, PCB_Z_BOT)
    pcb_assy = pcb + usbc

    lenses = None
    for lx in (-CAM_BASELINE / 2.0, CAM_BASELINE / 2.0):
        holder = box_at(lx, 0.0, CAM_LENS_HOLDER_SIZE, CAM_LENS_HOLDER_SIZE, PCB_Z_TOP, PCB_Z_TOP + 3.5)
        barrel = cyl_at(lx, 0.0, PCB_Z_TOP + 3.5, PCB_Z_TOP + CAM_LENS_PROTRUSION, CAM_LENS_DIA)
        unit = holder + barrel
        lenses = unit if lenses is None else (lenses + unit)
    return pcb_assy, lenses


def build_mock_vl53l5cx() -> Manifold:
    """Return mock VL53L5CX ToF board seated inside the raised front pocket, with 11.5mm pins."""
    pocket_floor_z = TOF_FRONT_Z - TOF_POCKET_DEPTH
    pcb = box_at(0.0, 0.0, TOF_PCB_W, TOF_PCB_H, pocket_floor_z, pocket_floor_z + 1.6)
    sensor = box_at(0.0, 0.0, 6.4, 3.0, pocket_floor_z + 1.6, pocket_floor_z + 3.2)
    qwiic_bot = box_at(0.0, -10.5, 6.0, 4.2, pocket_floor_z + 1.6, pocket_floor_z + 4.8)
    qwiic_top = box_at(0.0, 10.5, 6.0, 4.2, pocket_floor_z + 1.6, pocket_floor_z + 4.8)
    left_pins = box_at(-10.6, 0.0, 2.54, 15.24, pocket_floor_z - 11.5, pocket_floor_z)
    return pcb + sensor + qwiic_bot + qwiic_top + left_pins


# -----------------------------------------------------------------------------
# VISUALIZATION
# -----------------------------------------------------------------------------
def shade(hex_color: str, normal: np.ndarray, alpha: float = 1.0) -> tuple:
    h = hex_color.lstrip("#")
    rgb = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)
    intensity = 0.42 + 0.58 * max(0.0, float(np.dot(normal, light)))
    return tuple(np.clip(rgb * intensity, 0.0, 1.0)) + (alpha,)


def render_preview(bottom_tm, top_tm, cam_pcb_tm, cam_lens_tm, tof_tm):
    """Generate 3-panel assembly preview PNG."""
    fig = plt.figure(figsize=(18, 6.5), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle(
        "StereoToF (PRD-002): AR0144 Stereo USB Camera + SmartElex VL53L5CX Clamshell Housing",
        fontsize=14, weight="bold", y=0.98, color="#1A1A1A"
    )

    panels = [
        {"idx": 1, "mode": "exploded", "elev": 26, "azim": -52,
         "title": "(A) Exploded Stackup (Z-Axis)",
         "desc": "Bottom Case -> AR0144 (66x30mm) -> Top Case -> VL53L5CX (25.4x25.4mm)"},
        {"idx": 2, "mode": "assembled", "elev": 28, "azim": -45,
         "title": "(B) Assembled Front Isometric",
         "desc": "52mm Stereo Baseline | VL53L5CX Centered Between Lenses | 4x M3 Clamping"},
        {"idx": 3, "mode": "cutaway", "elev": 18, "azim": -82,
         "title": "(C) Bottom/Rear Cable & Tab Detail",
         "desc": "USB-C + I2C Cable Exit Slots | Flat Z=0 Base with 2x M3 Mounting Tabs"},
    ]

    for p in panels:
        ax = fig.add_subplot(1, 3, p["idx"], projection="3d")
        ax.set_facecolor("#FFFFFF")
        all_pts = []

        def draw_tm(tm, color, offset=(0, 0, 0), alpha=1.0):
            verts = tm.vertices.copy() + np.array(offset)
            fc = [shade(color, n, alpha) for n in tm.face_normals]
            coll = Poly3DCollection(verts[tm.faces], facecolor=fc, edgecolor="none", linewidths=0.0)
            ax.add_collection3d(coll)
            all_pts.append(verts)

        if p["mode"] == "exploded":
            draw_tm(bottom_tm, "#37474F", offset=(0, 0, -14.0), alpha=0.95)
            draw_tm(cam_pcb_tm, "#1B5E20", offset=(0, 0, 0.0), alpha=0.98)
            draw_tm(cam_lens_tm, "#212121", offset=(0, 0, 0.0), alpha=0.98)
            draw_tm(top_tm, "#1565C0", offset=(0, 0, 18.0), alpha=0.88)
            draw_tm(tof_tm, "#C62828", offset=(0, 0, 34.0), alpha=0.98)
        elif p["mode"] == "assembled":
            draw_tm(bottom_tm, "#37474F", alpha=0.95)
            draw_tm(top_tm, "#1565C0", alpha=0.90)
            draw_tm(cam_lens_tm, "#212121", alpha=0.98)
            draw_tm(tof_tm, "#C62828", alpha=0.98)
        elif p["mode"] == "cutaway":
            draw_tm(bottom_tm, "#37474F", alpha=0.95)
            draw_tm(top_tm, "#1565C0", alpha=0.45)
            draw_tm(cam_pcb_tm, "#1B5E20", alpha=0.95)
            draw_tm(cam_lens_tm, "#212121", alpha=0.95)
            draw_tm(tof_tm, "#C62828", alpha=0.95)

        pts = np.concatenate(all_pts, axis=0)
        mins, maxs = pts.min(axis=0), pts.max(axis=0)
        centers = (mins + maxs) / 2.0
        span = (maxs - mins).max() / 2.0 * 1.08
        ax.set_xlim(centers[0] - span, centers[0] + span)
        ax.set_ylim(centers[1] - span, centers[1] + span)
        ax.set_zlim(centers[2] - span, centers[2] + span)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=p["elev"], azim=p["azim"])
        ax.set_axis_off()
        ax.set_title(p["title"], fontsize=11, weight="bold", pad=10, color="#1A1A1A")
        ax.text2D(0.5, -0.04, p["desc"], transform=ax.transAxes, fontsize=8.5, ha="center", color="#555555")

    out_path = os.path.join(IMG_DIR, "assembly_preview.png")
    fig.savefig(out_path, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved assembly preview: {out_path}")


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------
def build_all():
    print("Building StereoToF (PRD-002) CAD meshes...")
    bottom = build_bottom_case()
    top = build_top_case()

    bottom_tm = validate_and_export(bottom, "bottom_case.stl")
    top_tm = validate_and_export(top, "top_case.stl")

    cam_pcb_m, cam_lens_m = build_mock_ar0144()
    tof_m = build_mock_vl53l5cx()

    render_preview(
        bottom_tm,
        top_tm,
        manifold_to_trimesh(cam_pcb_m),
        manifold_to_trimesh(cam_lens_m),
        manifold_to_trimesh(tof_m),
    )
    print("Done.")


if __name__ == "__main__":
    build_all()

