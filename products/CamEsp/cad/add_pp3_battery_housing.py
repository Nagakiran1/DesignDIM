#!/usr/bin/env python3
"""
Compact stacked PP3 (9V) battery enclosure for the AI Thinker ESP32-CAM.
No buck converter bay and no DC barrel plug — only the PP3 battery stacked
directly behind the ESP32-CAM module.

Layout (2-part assembly, 4x M3 screws):
1. Front Case (`esp32-camera_case_pp3_battery.stl`):
   - ESP32-CAM case: X = -1.50 .. 29.00, Y = -1.50 .. 42.00, Z = -8.00 .. 6.00
   - 3 top ventilation slots (clear of camera lens)
   - 4 outer M3 screw/nut ears (2 left, 2 right) at Z = -8.00 .. -4.00

2. Back Plate + PP3 Battery Pocket (`esp32-back_plate_pp3_battery.stl`):
   - Partition plate at Z = -10.00 .. -8.00 (preserves ESP32-CAM pin-header cutout
     for direct battery wire routing) + 4 matching M3 ears
   - PP3 (9V) battery pocket directly behind ESP32-CAM (Z = -30.50 .. -10.00):
     - Inner cavity: 27.5 mm (X) x 53.5 mm (Y) x 18.5 mm (Z)
       (fits 48.5 x 26.5 x 17.5 mm PP3 battery + 1.0 mm clearance + 5.0 mm snap clip)
     - Outer bounds: X = -2.00 .. 29.50 (31.5 mm), Y = -1.50 .. 56.00 (57.5 mm)
     - 2 wall-mount screw ears at Z = -30.50 .. -28.50 (flush with back wall)
"""

import os
import struct
import numpy as np

# --- Parametric Dimensions (mm) ---
WALL_THICKNESS = 2.0

# Existing ESP32-CAM case bounds (from esp32-camera_case.stl)
CASE_X_MIN = -1.50
CASE_X_MAX = 29.00
CASE_Y_MIN = -1.50
CASE_Y_MAX = 42.00
CASE_Z_MIN = -8.00
CASE_Z_MAX = 4.00
CASE_TOP_Z = CASE_Z_MAX + 2.0  # 6.00 mm (14.0 mm tall)

# Back plate partition plane
BACK_Z_MIN = -10.00
BACK_Z_MAX = -8.00

# Stacked PP3 (9V) battery pocket directly behind ESP32-CAM (Z < -10.00)
PP3_BODY_LEN = 48.5
PP3_SNAP_SPACE = 5.0
PP3_INNER_LEN = PP3_BODY_LEN + PP3_SNAP_SPACE   # 53.5 mm
PP3_INNER_W = 27.5                              # 26.5 + 1.0 mm clearance
PP3_INNER_H = 18.5                              # 17.5 + 1.0 mm clearance

# Center X of PP3 pocket on ESP32-CAM case (center X = 13.75 mm)
CASE_CX = (CASE_X_MIN + CASE_X_MAX) / 2.0       # 13.75 mm
PP3_X_IN_MIN = CASE_CX - PP3_INNER_W / 2.0      #  0.00 mm
PP3_X_IN_MAX = CASE_CX + PP3_INNER_W / 2.0      # 27.50 mm
PP3_X_MIN = PP3_X_IN_MIN - WALL_THICKNESS       # -2.00 mm
PP3_X_MAX = PP3_X_IN_MAX + WALL_THICKNESS       # 29.50 mm

PP3_Y_MIN = CASE_Y_MIN                          # -1.50 mm (flush with camera front)
PP3_Y_IN_MIN = PP3_Y_MIN + WALL_THICKNESS       #  0.50 mm
PP3_Y_IN_MAX = PP3_Y_IN_MIN + PP3_INNER_LEN     # 54.00 mm
PP3_Y_MAX = PP3_Y_IN_MAX + WALL_THICKNESS       # 56.00 mm

PP3_Z_IN_MAX = BACK_Z_MIN                       # -10.00 mm (open to partition)
PP3_Z_IN_MIN = PP3_Z_IN_MAX - PP3_INNER_H       # -28.50 mm
PP3_Z_MIN = PP3_Z_IN_MIN - WALL_THICKNESS       # -30.50 mm (outer back wall)

# Outer mounting ear dimensions
EAR_WIDTH = 7.0
M3_HOLE_RADIUS = 1.70                           # 3.4 mm M3 clearance
WALL_HOLE_RADIUS = 2.10                         # 4.2 mm wall screw clearance
CASE_EAR_Z_MIN = CASE_Z_MIN                     # -8.00 mm
CASE_EAR_Z_MAX = -4.00                          # 4.0 mm thick flange

M3_EAR_Y_RANGES = [(3.0, 11.0), (30.0, 38.0)]
WALL_EAR_Y_RANGE = (16.5, 24.5)

# Top ventilation slices over ESP32-CAM (clear of camera lens hole at Y=28..36)
TOP_VENT_X_MIN = 5.0
TOP_VENT_X_MAX = 22.0
TOP_VENT_Y_RANGES = [(6.0, 8.5), (12.0, 14.5), (18.0, 20.5)]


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


def write_binary_stl(path: str, tris: np.ndarray, header_text: str = "CamEsp Stacked PP3 Battery") -> None:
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
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
    ], dtype=np.float32)
    faces = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (0, 4, 7), (0, 7, 3),
        (1, 2, 6), (1, 6, 5),
    ]
    return np.array([[v[a], v[b], v[c]] for a, b, c in faces], dtype=np.float32)


def make_box_with_hole(
    a0: float, a1: float, b0: float, b1: float, d0: float, d1: float,
    ca: float, cb: float, radius: float, axis: str = "z", segments: int = 28
) -> np.ndarray:
    """Build a watertight box with a circular through-hole along `axis` ('y' or 'z')."""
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

        tris.append([to_xyz(oa0, ob0, d0), to_xyz(ia0, ib0, d0), to_xyz(ia1, ib1, d0)])
        tris.append([to_xyz(oa0, ob0, d0), to_xyz(ia1, ib1, d0), to_xyz(oa1, ob1, d0)])
        tris.append([to_xyz(oa0, ob0, d1), to_xyz(ia1, ib1, d1), to_xyz(ia0, ib0, d1)])
        tris.append([to_xyz(oa0, ob0, d1), to_xyz(oa1, ob1, d1), to_xyz(ia1, ib1, d1)])
        tris.append([to_xyz(ia0, ib0, d0), to_xyz(ia0, ib0, d1), to_xyz(ia1, ib1, d1)])
        tris.append([to_xyz(ia0, ib0, d0), to_xyz(ia1, ib1, d1), to_xyz(ia1, ib1, d0)])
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


def cut_esp_top_vents(tris: np.ndarray) -> np.ndarray:
    """Cut 3 horizontal ventilation slots in the ESP32-CAM top wall (Z=0.0..6.0)."""
    current = list(tris)
    for y0, y1 in TOP_VENT_Y_RANGES:
        next_tris = []
        for tri in current:
            is_flat_top = np.all(np.abs(tri[:, 2] - 6.0) < 0.05) or np.all(np.abs(tri[:, 2] - 0.0) < 0.05)
            if is_flat_top:
                poly = list(tri)
                next_tris.extend(fan_triangulate(clip_polygon_axis(poly, 0, TOP_VENT_X_MIN, True)))
                next_tris.extend(fan_triangulate(clip_polygon_axis(poly, 0, TOP_VENT_X_MAX, False)))
                mid = clip_polygon_axis(poly, 0, TOP_VENT_X_MIN, False)
                mid = clip_polygon_axis(mid, 0, TOP_VENT_X_MAX, True)
                if len(mid) >= 3:
                    next_tris.extend(fan_triangulate(clip_polygon_axis(mid, 1, y0, True)))
                    next_tris.extend(fan_triangulate(clip_polygon_axis(mid, 1, y1, False)))
            else:
                next_tris.append(tri)
        current = next_tris

    x0, x1 = TOP_VENT_X_MIN, TOP_VENT_X_MAX
    z0, z1 = 0.0, 6.0
    for y0, y1 in TOP_VENT_Y_RANGES:
        wall_quads = [
            ([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]),
            ([x1, y1, z0], [x0, y1, z0], [x0, y1, z1], [x1, y1, z1]),
            ([x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1]),
            ([x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]),
        ]
        for a, b, c, d in wall_quads:
            current.append(np.array([a, b, c], dtype=np.float32))
            current.append(np.array([a, c, d], dtype=np.float32))

    return np.array(current, dtype=np.float32)


def build_pp3_back_pocket() -> list[np.ndarray]:
    """Build the PP3 (9V) battery pocket directly behind the back plate (Z = -30.5 .. -10.0)."""
    return [
        # Outer back wall (Z = -30.5 .. -28.5, flat on print bed)
        make_box(PP3_X_MIN, PP3_X_MAX, PP3_Y_MIN, PP3_Y_MAX, PP3_Z_MIN, PP3_Z_IN_MIN),
        # Left wall
        make_box(PP3_X_MIN, PP3_X_IN_MIN, PP3_Y_MIN, PP3_Y_MAX, PP3_Z_IN_MIN, PP3_Z_IN_MAX),
        # Right wall
        make_box(PP3_X_IN_MAX, PP3_X_MAX, PP3_Y_MIN, PP3_Y_MAX, PP3_Z_IN_MIN, PP3_Z_IN_MAX),
        # Front wall (Y = -1.5 .. 0.5)
        make_box(PP3_X_IN_MIN, PP3_X_IN_MAX, PP3_Y_MIN, PP3_Y_IN_MIN, PP3_Z_IN_MIN, PP3_Z_IN_MAX),
        # Rear wall (Y = 54.0 .. 56.0)
        make_box(PP3_X_IN_MIN, PP3_X_IN_MAX, PP3_Y_IN_MAX, PP3_Y_MAX, PP3_Z_IN_MIN, PP3_Z_IN_MAX),
        # Partition ledge behind ESP32-CAM back plate (Y = 42.0 .. 56.0, Z = -10.0 .. -8.0)
        # closes the top of the rear battery extension against the ESP32-CAM case rear
        make_box(PP3_X_MIN, PP3_X_MAX, CASE_Y_MAX, PP3_Y_MAX, BACK_Z_MIN, BACK_Z_MAX),
    ]


def build_m3_ears(z0: float, z1: float) -> list[np.ndarray]:
    """Build 4 outer M3 screw/nut ears on left and right sides of the ESP32-CAM case."""
    ears = []
    left_x0, left_x1 = CASE_X_MIN - EAR_WIDTH, CASE_X_MIN + 0.5
    right_x0, right_x1 = CASE_X_MAX - 0.5, CASE_X_MAX + EAR_WIDTH
    left_cx = CASE_X_MIN - EAR_WIDTH / 2.0
    right_cx = CASE_X_MAX + EAR_WIDTH / 2.0

    for y0, y1 in M3_EAR_Y_RANGES:
        cy = (y0 + y1) / 2.0
        ears.append(make_box_with_hole(left_x0, left_x1, y0, y1, z0, z1, left_cx, cy, M3_HOLE_RADIUS, axis="z"))
        ears.append(make_box_with_hole(right_x0, right_x1, y0, y1, z0, z1, right_cx, cy, M3_HOLE_RADIUS, axis="z"))

    return ears


def build_wall_mount_ears(z0: float, z1: float) -> list[np.ndarray]:
    """Build 2 outer wall-mount screw ears flush with the back of the PP3 battery pocket."""
    left_x0, left_x1 = PP3_X_MIN - EAR_WIDTH, PP3_X_MIN + 0.5
    right_x0, right_x1 = PP3_X_MAX - 0.5, PP3_X_MAX + EAR_WIDTH
    left_cx = PP3_X_MIN - EAR_WIDTH / 2.0
    right_cx = PP3_X_MAX + EAR_WIDTH / 2.0

    wy0, wy1 = WALL_EAR_Y_RANGE
    wcy = (wy0 + wy1) / 2.0
    return [
        make_box_with_hole(left_x0, left_x1, wy0, wy1, z0, z1, left_cx, wcy, WALL_HOLE_RADIUS, axis="z"),
        make_box_with_hole(right_x0, right_x1, wy0, wy1, z0, z1, right_cx, wcy, WALL_HOLE_RADIUS, axis="z"),
    ]


def main() -> None:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    stl_dir = os.path.join(base_dir, "stl")

    case_in = os.path.join(stl_dir, "esp32-camera_case.stl")
    back_in = os.path.join(stl_dir, "esp32-back_plate.stl")

    case_out = os.path.join(stl_dir, "esp32-camera_case_pp3_battery.stl")
    back_out = os.path.join(stl_dir, "esp32-back_plate_pp3_battery.stl")

    # 1. Front ESP32-CAM case (compact footprint, top vents, 4 M3 ears)
    case_tris = read_binary_stl(case_in)
    case_tris[case_tris[:, :, 2] >= 3.9, 2] += 2.0
    case_tris = cut_esp_top_vents(case_tris)
    case_parts = [case_tris] + build_m3_ears(CASE_EAR_Z_MIN, CASE_EAR_Z_MAX)
    combined_case = np.concatenate(case_parts, axis=0)
    write_binary_stl(case_out, combined_case, "ESP32-CAM Case + Vents + M3 Ears")

    # 2. Back Plate + Stacked PP3 Battery Pocket (with M3 ears + rear wall-mount ears)
    back_tris = read_binary_stl(back_in)
    combined_back = np.concatenate(
        [back_tris]
        + build_pp3_back_pocket()
        + build_m3_ears(BACK_Z_MIN, BACK_Z_MAX)
        + build_wall_mount_ears(PP3_Z_MIN, PP3_Z_IN_MIN),
        axis=0,
    )
    write_binary_stl(back_out, combined_back, "ESP32-CAM Back Plate + Stacked PP3 Battery Pocket")

    print(f"Wrote {case_out} ({len(combined_case)} triangles)")
    print(f"Wrote {back_out} ({len(combined_back)} triangles)")


if __name__ == "__main__":
    main()
