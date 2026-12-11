#!/usr/bin/env python3
"""
Add a right-side Female DC 5.5 x 2.1 mm Pigtail Plug housing, ESP32-CAM top
ventilation slots, outer M3 case-to-backplate screw/nut ears, and side
wall-mount ears to the AI Thinker ESP32-CAM case and back plate STLs.

Target plug: MAXXION 18AWG DC Power Pigtail Female Plug (5.5 x 2.1 mm)
- Plug body diameter: 11.0 mm (housing inner width: 11.6 mm)
- Plug body length:   35.0 mm
- Wire bend space:     6.5 mm behind plug (flush with 43.5 mm ESP32-CAM case)
- Wall thickness:      2.0 mm
"""

import os
import struct
import numpy as np

# --- Parametric Dimensions (mm) ---
PLUG_DIAMETER = 11.0
PLUG_CLEARANCE = 0.6          # 11.6 mm inner channel width
CHANNEL_WIDTH = PLUG_DIAMETER + PLUG_CLEARANCE  # 11.6 mm
WALL_THICKNESS = 2.0

# Existing ESP32-CAM case bounds (from esp32-camera_case.stl) expanded by +1.0 mm on all 4 sides
ESP_WALL_GAP = 1.0
CASE_X_MIN = -1.50 - ESP_WALL_GAP                               # -2.50 mm
CASE_X_MAX = 29.00 + ESP_WALL_GAP                               # 30.00 mm
CASE_Y_MIN = -1.50 - ESP_WALL_GAP                               # -2.50 mm
CASE_Y_MAX = 42.00 + ESP_WALL_GAP                               # 43.00 mm
CASE_Z_MIN = -8.00
CASE_Z_MAX = 4.00

# Derived DC housing bounds (overlap 2.5 mm into right wall at X=29.00 so it's solidly connected)
HOUSING_X_MIN = CASE_X_MAX - 2.5                                # 26.50 mm
HOUSING_X_MAX = CASE_X_MAX + CHANNEL_WIDTH + WALL_THICKNESS     # 42.60 mm
HOUSING_Y_MIN = CASE_Y_MIN                                      # -1.50 mm (front entry)
HOUSING_Y_MAX = CASE_Y_MAX                                      # 42.00 mm (flush with ESP case)
HOUSING_Z_MIN = CASE_Z_MIN                                      # -8.00 mm (open to back plate)
HOUSING_Z_MAX = CASE_Z_MAX + 2.0                                #  6.00 mm (14.0 mm total height)

# Back plate bounds
BACK_Z_MIN = -10.00
BACK_Z_MAX = -8.00

# Outer mounting ear dimensions
EAR_WIDTH = 7.0                                                 # protrudes 7.0 mm outward
EAR_LENGTH = 8.0                                                # 8.0 mm along Y
M3_HOLE_RADIUS = 1.70                                           # 3.4 mm M3 clearance
WALL_HOLE_RADIUS = 2.10                                         # 4.2 mm wall screw clearance
CASE_EAR_Z_MIN = CASE_Z_MIN                                     # -8.00 mm
CASE_EAR_Z_MAX = -4.00                                          # 4.0 mm thick flange (nut sits above)

# Y positions for ears: 2 corner M3 ears + 1 center wall-mount ear per side
M3_EAR_Y_RANGES = [(3.0, 11.0), (30.0, 38.0)]
WALL_EAR_Y_RANGE = (16.5, 24.5)

# Top ventilation slices over ESP32-CAM (clear of camera lens hole at Y=24.25..32.75)
TOP_VENT_X_MIN = 5.0
TOP_VENT_X_MAX = 22.0
TOP_VENT_Y_RANGES = [(6.0, 8.5), (12.0, 14.5), (18.0, 20.5)]
CAMERA_HOLE_Y_SHIFT = -4.0                                      # move camera hole 4 mm toward vents


def read_binary_stl(path: str) -> np.ndarray:
    """Return (N, 3, 3) float32 array of triangles from a binary STL."""
    with open(path, "rb") as f:
        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]
        tris = np.zeros((count, 3, 3), dtype=np.float32)
        for i in range(count):
            data = struct.unpack("<12fH", f.read(50))
            tris[i, 0] = data[3:6]
            tris[i, 1] = data[6:9]
            tris[i, 2] = data[9:12]
    return tris


def write_binary_stl(path: str, tris: np.ndarray, header_text: str = "CamEsp DC Pigtail Housing") -> None:
    """Write (N, 3, 3) float32 triangles to a binary STL with computed normals."""
    header = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    v0 = tris[:, 0]
    v1 = tris[:, 1]
    v2 = tris[:, 2]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    normals = (normals / norms).astype(np.float32)

    with open(path, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris)))
        for i in range(len(tris)):
            f.write(struct.pack(
                "<12fH",
                *normals[i],
                *tris[i, 0],
                *tris[i, 1],
                *tris[i, 2],
                0,
            ))


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> np.ndarray:
    """Return 12 triangles (2 per face) for an axis-aligned box with outward normals."""
    v = np.array([
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],  # 0..3 bottom (z0)
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],  # 4..7 top    (z1)
    ], dtype=np.float32)
    faces = [
        (0, 2, 1), (0, 3, 2),  # bottom (-Z)
        (4, 5, 6), (4, 6, 7),  # top    (+Z)
        (0, 1, 5), (0, 5, 4),  # front  (-Y)
        (2, 3, 7), (2, 7, 6),  # back   (+Y)
        (0, 4, 7), (0, 7, 3),  # left   (-X)
        (1, 2, 6), (1, 6, 5),  # right  (+X)
    ]
    return np.array([[v[a], v[b], v[c]] for a, b, c in faces], dtype=np.float32)


def make_box_with_hole(
    a0: float, a1: float, b0: float, b1: float, d0: float, d1: float,
    ca: float, cb: float, radius: float, axis: str = "z", segments: int = 28
) -> np.ndarray:
    """
    Build a watertight box with a circular through-hole along `axis` ('y' or 'z').
    For axis='y': (a, b, d) = (X, Z, Y).
    For axis='z': (a, b, d) = (X, Y, Z).
    """
    def to_xyz(a: float, b: float, d: float) -> list[float]:
        return [a, d, b] if axis == "y" else [a, b, d]

    angles = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    inner_pts = [(ca + radius * np.cos(ang), cb + radius * np.sin(ang)) for ang in angles]

    def ray_to_rect(da: float, db: float) -> tuple[float, float]:
        ta = (a1 - ca) / da if da > 1e-9 else ((a0 - ca) / da if da < -1e-9 else 1e9)
        tb = (b1 - cb) / db if db > 1e-9 else ((b0 - cb) / db if db < -1e-9 else 1e9)
        t = min(ta, tb)
        return (ca + t * da, cb + t * db)

    outer_pts = [ray_to_rect(np.cos(ang), np.sin(ang)) for ang in angles]
    tris = []
    for i in range(segments):
        j = (i + 1) % segments
        ia0, ib0 = inner_pts[i]
        ia1, ib1 = inner_pts[j]
        oa0, ob0 = outer_pts[i]
        oa1, ob1 = outer_pts[j]

        # Face at d0
        tris.append([to_xyz(oa0, ob0, d0), to_xyz(ia0, ib0, d0), to_xyz(ia1, ib1, d0)])
        tris.append([to_xyz(oa0, ob0, d0), to_xyz(ia1, ib1, d0), to_xyz(oa1, ob1, d0)])
        # Face at d1
        tris.append([to_xyz(oa0, ob0, d1), to_xyz(ia1, ib1, d1), to_xyz(ia0, ib0, d1)])
        tris.append([to_xyz(oa0, ob0, d1), to_xyz(oa1, ob1, d1), to_xyz(ia1, ib1, d1)])
        # Inner hole wall
        tris.append([to_xyz(ia0, ib0, d0), to_xyz(ia0, ib0, d1), to_xyz(ia1, ib1, d1)])
        tris.append([to_xyz(ia0, ib0, d0), to_xyz(ia1, ib1, d1), to_xyz(ia1, ib1, d0)])
        # Outer perimeter wall
        tris.append([to_xyz(oa0, ob0, d0), to_xyz(oa1, ob1, d1), to_xyz(oa0, ob0, d1)])
        tris.append([to_xyz(oa0, ob0, d0), to_xyz(oa1, ob1, d0), to_xyz(oa1, ob1, d1)])

    return np.array(tris, dtype=np.float32)


def clip_polygon_axis(poly: list[np.ndarray], axis: int, plane: float, keep_less: bool) -> list[np.ndarray]:
    """Clip a 3D polygon against coord[axis] <= plane (keep_less=True) or >= plane."""
    if not poly:
        return []
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        a_in = (a[axis] <= plane) if keep_less else (a[axis] >= plane)
        b_in = (b[axis] <= plane) if keep_less else (b[axis] >= plane)
        if a_in and b_in:
            out.append(b)
        elif a_in and not b_in:
            t = (plane - a[axis]) / (b[axis] - a[axis])
            out.append(a + t * (b - a))
        elif not a_in and b_in:
            t = (plane - a[axis]) / (b[axis] - a[axis])
            out.append(a + t * (b - a))
            out.append(b)
    return out


def fan_triangulate(poly: list[np.ndarray]) -> list[np.ndarray]:
    """Convert a convex 3D polygon into non-degenerate triangles."""
    tris = []
    for k in range(1, len(poly) - 1):
        tri = np.array([poly[0], poly[k], poly[k + 1]], dtype=np.float32)
        if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 1e-6:
            tris.append(tri)
    return tris


def expand_esp_walls(tris: np.ndarray, gap: float = ESP_WALL_GAP) -> np.ndarray:
    """Expand the 4 ESP32-CAM perimeter walls outward by `gap` mm per side."""
    out = tris.copy()
    x_left = out[:, :, 0] <= 1.0
    x_right = out[:, :, 0] >= 26.5
    y_front = out[:, :, 1] <= 1.0
    y_back = out[:, :, 1] >= 39.5
    out[x_left, 0] -= gap
    out[x_right, 0] += gap
    out[y_front, 1] -= gap
    out[y_back, 1] += gap
    return out


def shift_camera_hole(tris: np.ndarray, dy: float = CAMERA_HOLE_Y_SHIFT) -> np.ndarray:
    """Shift the ESP32-CAM lens hole vertices along Y (negative = toward ventilation slots)."""
    out = tris.copy()
    mask = (
        (out[:, :, 0] >= 9.0) & (out[:, :, 0] <= 18.5)
        & (out[:, :, 1] >= 28.0) & (out[:, :, 1] <= 37.0)
        & (out[:, :, 2] >= -0.05)
    )
    out[mask, 1] += dy
    return out


def cut_wire_slot_in_wall(tris: np.ndarray, x_min: float = 26.8, y0: float = 33.5, y1: float = 40.0, z_max: float = 0.0) -> np.ndarray:
    """Split right-wall triangles (X >= x_min, Z <= z_max) around [y0, y1] for wire routing."""
    kept = []
    for tri in tris:
        if np.all(tri[:, 0] >= x_min) and np.all(tri[:, 2] <= z_max):
            kept.extend(fan_triangulate(clip_polygon_axis(list(tri), 1, y0, keep_less=True)))
            kept.extend(fan_triangulate(clip_polygon_axis(list(tri), 1, y1, keep_less=False)))
        else:
            kept.append(tri)
    return np.array(kept, dtype=np.float32)


def cut_esp_top_vents(tris: np.ndarray, top_z: float = CASE_Z_MAX) -> np.ndarray:
    """
    Cut 3 horizontal ventilation slots in the ESP32-CAM top wall (both Z=0.0 inner ceiling
    and Z=top_z outer face) across X=[TOP_VENT_X_MIN, TOP_VENT_X_MAX], Y in TOP_VENT_Y_RANGES,
    and close each slot with vertical inner walls for a watertight mesh.
    """
    current = list(tris)
    for y0, y1 in TOP_VENT_Y_RANGES:
        next_tris = []
        for tri in current:
            is_flat_top = np.all(np.abs(tri[:, 2] - top_z) < 0.05) or np.all(np.abs(tri[:, 2] - 0.0) < 0.05)
            if is_flat_top:
                # Keep pieces outside [TOP_VENT_X_MIN, TOP_VENT_X_MAX] x [y0, y1]
                poly = list(tri)
                # Left of slot (X <= TOP_VENT_X_MIN)
                next_tris.extend(fan_triangulate(clip_polygon_axis(poly, 0, TOP_VENT_X_MIN, True)))
                # Right of slot (X >= TOP_VENT_X_MAX)
                next_tris.extend(fan_triangulate(clip_polygon_axis(poly, 0, TOP_VENT_X_MAX, False)))
                # Middle X strip clipped below y0 and above y1
                mid = clip_polygon_axis(poly, 0, TOP_VENT_X_MIN, False)
                mid = clip_polygon_axis(mid, 0, TOP_VENT_X_MAX, True)
                if len(mid) >= 3:
                    next_tris.extend(fan_triangulate(clip_polygon_axis(mid, 1, y0, True)))
                    next_tris.extend(fan_triangulate(clip_polygon_axis(mid, 1, y1, False)))
            else:
                next_tris.append(tri)
        current = next_tris

    # Add watertight vertical walls around each cut slot (Z = 0.0 .. top_z)
    x0, x1 = TOP_VENT_X_MIN, TOP_VENT_X_MAX
    z0, z1 = 0.0, top_z
    for y0, y1 in TOP_VENT_Y_RANGES:
        wall_quads = [
            ([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]),  # front inner face
            ([x1, y1, z0], [x0, y1, z0], [x0, y1, z1], [x1, y1, z1]),  # back inner face
            ([x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1]),  # left inner face
            ([x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]),  # right inner face
        ]
        for a, b, c, d in wall_quads:
            current.append(np.array([a, b, c], dtype=np.float32))
            current.append(np.array([a, c, d], dtype=np.float32))

    return np.array(current, dtype=np.float32)


def build_dc_housing_boxes() -> list[np.ndarray]:
    """Build the right-side DC female plug compartment with 7.4 mm front entry hole."""
    x_in_min = HOUSING_X_MIN
    x_in_max = HOUSING_X_MAX - WALL_THICKNESS
    y_in_max = HOUSING_Y_MAX - WALL_THICKNESS
    z_in_max = HOUSING_Z_MAX - WALL_THICKNESS

    cx = CASE_X_MAX + CHANNEL_WIDTH / 2.0        # 34.80 mm
    cz = (HOUSING_Z_MIN + z_in_max) / 2.0        # -2.00 mm

    return [
        # Solid top cover over the DC compartment
        make_box(HOUSING_X_MIN, HOUSING_X_MAX, HOUSING_Y_MIN, HOUSING_Y_MAX, z_in_max, HOUSING_Z_MAX),
        # Right outer wall
        make_box(x_in_max, HOUSING_X_MAX, HOUSING_Y_MIN, HOUSING_Y_MAX, HOUSING_Z_MIN, z_in_max),
        # Back wall (behind the rear wire bend space)
        make_box(x_in_min, x_in_max, y_in_max, HOUSING_Y_MAX, HOUSING_Z_MIN, z_in_max),
        # Front wall with 7.4 mm circular opening (7 mm male plug + 0.4 mm clearance)
        make_box_with_hole(
            x_in_min, x_in_max, HOUSING_Z_MIN, z_in_max, HOUSING_Y_MIN, HOUSING_Y_MIN + WALL_THICKNESS,
            cx, cz, radius=3.70, axis="y", segments=32
        ),
    ]


def build_mounting_ears(z0: float, z1: float, include_wall_mounts: bool) -> list[np.ndarray]:
    """
    Build outer M3 screw/nut ears on both left (X <= CASE_X_MIN) and right (X >= HOUSING_X_MAX)
    sides, plus optional center wall-mount screw ears on both sides.
    """
    ears = []
    left_x0, left_x1 = CASE_X_MIN - EAR_WIDTH, CASE_X_MIN + 0.5   # 0.5 mm overlap into left wall
    right_x0, right_x1 = HOUSING_X_MAX - 0.5, HOUSING_X_MAX + EAR_WIDTH
    left_cx = CASE_X_MIN - EAR_WIDTH / 2.0
    right_cx = HOUSING_X_MAX + EAR_WIDTH / 2.0

    for y0, y1 in M3_EAR_Y_RANGES:
        cy = (y0 + y1) / 2.0
        ears.append(make_box_with_hole(left_x0, left_x1, y0, y1, z0, z1, left_cx, cy, M3_HOLE_RADIUS, axis="z"))
        ears.append(make_box_with_hole(right_x0, right_x1, y0, y1, z0, z1, right_cx, cy, M3_HOLE_RADIUS, axis="z"))

    if include_wall_mounts:
        wy0, wy1 = WALL_EAR_Y_RANGE
        wcy = (wy0 + wy1) / 2.0
        ears.append(make_box_with_hole(left_x0, left_x1, wy0, wy1, z0, z1, left_cx, wcy, WALL_HOLE_RADIUS, axis="z"))
        ears.append(make_box_with_hole(right_x0, right_x1, wy0, wy1, z0, z1, right_cx, wcy, WALL_HOLE_RADIUS, axis="z"))

    return ears


def main() -> None:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    stl_dir = os.path.join(base_dir, "stl")

    case_in = os.path.join(stl_dir, "esp32-camera_case.stl")
    back_in = os.path.join(stl_dir, "esp32-back_plate.stl")

    case_out = os.path.join(stl_dir, "esp32-camera_case_with_dc_plug.stl")
    back_out = os.path.join(stl_dir, "esp32-back_plate_with_dc_plug.stl")

    # 1. Update main case:
    #    - Shift camera lens hole 4.0 mm toward ventilation slots (Y=24.25..32.75)
    #    - Expand all 4 ESP32-CAM walls outward by +1.0 mm per side for clean PCB fit
    #    - Keep ESP32-CAM top face at Z=4.0 (so camera lens protrudes cleanly)
    #    - Cut wire pass-through slot in right wall (Y=34.5..41.0, Z<=0.0)
    #    - Cut 3 horizontal ventilation slices through ESP32-CAM top wall (Z=0.0..4.0)
    #    - Add DC housing + 4 outer M3 screw/nut ears
    case_tris = read_binary_stl(case_in)
    case_tris = shift_camera_hole(case_tris, CAMERA_HOLE_Y_SHIFT)
    case_tris = expand_esp_walls(case_tris, ESP_WALL_GAP)
    case_tris = cut_wire_slot_in_wall(case_tris, x_min=CASE_X_MAX - 2.2, y0=34.5, y1=41.0, z_max=0.0)
    case_tris = cut_esp_top_vents(case_tris, top_z=CASE_Z_MAX)
    case_parts = [case_tris] + build_dc_housing_boxes() + build_mounting_ears(CASE_EAR_Z_MIN, CASE_EAR_Z_MAX, include_wall_mounts=False)
    combined_case = np.concatenate(case_parts, axis=0)
    write_binary_stl(case_out, combined_case, "ESP32-CAM Case + DC Housing + Vents + M3 Ears")

    # 2. Update back plate:
    #    - Expand outer perimeter by +1.0 mm per side to match expanded case
    #    - Add DC cover with wire pass-through gap (X=28.0..32.0, Y=34.5..41.0)
    #    - Add 4 matching outer M3 ears + 2 center wall-mount ears
    back_tris = expand_esp_walls(read_binary_stl(back_in), ESP_WALL_GAP)
    z0, z1 = BACK_Z_MIN, BACK_Z_MAX
    back_parts = [
        back_tris,
        make_box(CASE_X_MAX - 2.0, HOUSING_X_MAX, HOUSING_Y_MIN, 34.50, z0, z1),
        make_box(CASE_X_MAX - 2.0, HOUSING_X_MAX, 41.00, HOUSING_Y_MAX, z0, z1),
        make_box(CASE_X_MAX + 2.0, HOUSING_X_MAX, 34.50, 41.00, z0, z1),
    ] + build_mounting_ears(z0, z1, include_wall_mounts=True)
    combined_back = np.concatenate(back_parts, axis=0)
    write_binary_stl(back_out, combined_back, "ESP32-CAM Back Plate + DC Cover + M3 & Wall Ears")

    print(f"Wrote {case_out} ({len(combined_case)} triangles)")
    print(f"Wrote {back_out} ({len(combined_back)} triangles)")


if __name__ == "__main__":
    main()
