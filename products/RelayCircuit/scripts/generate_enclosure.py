#!/usr/bin/env python3
"""
Parameterized Binary STL Generator for EasyElectronics ESP32 8-Channel Relay Board
(ASIN: B0CG7BXC8P, Product Dimensions: 10 x 12 x 5 cm).

Generates:
  - stl/bottom_case.stl
  - stl/top_lid.stl
"""

import os
import struct

# ==============================================================================
# Enclosure Parameters (millimeters)
# ==============================================================================
PCB_W = 120.0          # X: 12 cm
PCB_D = 100.0          # Y: 10 cm
CLEARANCE = 2.0        # Clearance around PCB on all sides
WALL = 2.4             # Wall thickness
BASE_T = 2.4           # Bottom/top plate thickness

INNER_W = PCB_W + 2 * CLEARANCE                # 124.0 mm
INNER_D = PCB_D + 2 * CLEARANCE                # 104.0 mm
OUTER_W = INNER_W + 2 * WALL                   # 128.8 mm (original board footprint)
OUTER_D = INNER_D + 2 * WALL                   # 108.8 mm

BOTTOM_H = 48.0        # Increased inner wall height so top-mounted switches clear the relays
TOP_SKIRT_H = 10.0     # Top lid skirt height
STANDOFF_H = 4.0       # PCB standoff height

# Rocker switch parameters (millimeters) - horizontal orientation, 2 columns x 4 rows
SW_W = 19.2            # Standard mini rocker switch cutout width (X, horizontal)
SW_D = 13.0            # Standard mini rocker switch cutout depth (Y)
SW_PER_SIDE = 4        # 4 switches per side = 8 switches total (1 per relay)


def add_box(tris, x0, y0, z0, x1, y1, z1):
    """Append 12 triangles forming an axis-aligned box [x0,x1] x [y0,y1] x [z0,z1]."""
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),  # bottom 0..3
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),  # top    4..7
    ]
    faces = [
        # Bottom (-Z)
        (0, 2, 1), (0, 3, 2),
        # Top (+Z)
        (4, 5, 6), (4, 6, 7),
        # Front (-Y)
        (0, 1, 5), (0, 5, 4),
        # Back (+Y)
        (3, 7, 6), (3, 6, 2),
        # Left (-X)
        (0, 4, 7), (0, 7, 3),
        # Right (+X)
        (1, 2, 6), (1, 6, 5),
    ]
    for a, b, c in faces:
        tris.append((v[a], v[b], v[c]))


def compute_normal(p1, p2, p3):
    ux, uy, uz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    vx, vy, vz = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    length = (nx * nx + ny * ny + nz * nz) ** 0.5
    if length == 0:
        return (0.0, 0.0, 0.0)
    return (nx / length, ny / length, nz / length)


def write_binary_stl(filepath, tris, header_text="RelayCircuit Enclosure"):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    header = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\0")
    with open(filepath, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris)))
        for p1, p2, p3 in tris:
            n = compute_normal(p1, p2, p3)
            f.write(struct.pack("<3f", *n))
            f.write(struct.pack("<3f", *p1))
            f.write(struct.pack("<3f", *p2))
            f.write(struct.pack("<3f", *p3))
            f.write(struct.pack("<H", 0))


def build_bottom_case():
    tris = []
    # 1. Base plate
    add_box(tris, 0, 0, 0, OUTER_W, OUTER_D, BASE_T)

    z_top = BASE_T + BOTTOM_H

    # 2. Back wall (+Y, solid)
    add_box(tris, 0, OUTER_D - WALL, BASE_T, OUTER_W, OUTER_D, z_top)

    # 3. Front wall (-Y) with centered DC 5V barrel jack cutout (14 mm wide, 12 mm tall)
    cut_w = 14.0
    cut_h = 12.0
    cut_x0 = (OUTER_W - cut_w) / 2.0
    cut_x1 = (OUTER_W + cut_w) / 2.0
    cut_z0 = BASE_T + STANDOFF_H + 1.5
    cut_z1 = cut_z0 + cut_h
    add_box(tris, 0, 0, BASE_T, cut_x0, WALL, z_top)
    add_box(tris, cut_x1, 0, BASE_T, OUTER_W, WALL, z_top)
    add_box(tris, cut_x0, 0, BASE_T, cut_x1, WALL, cut_z0)
    add_box(tris, cut_x0, 0, cut_z1, cut_x1, WALL, z_top)

    # 4. Left (-X) & Right (+X) walls with 84 mm x 14 mm terminal-block cutouts
    term_d = 84.0
    term_h = 14.0
    ty0 = (OUTER_D - term_d) / 2.0
    ty1 = (OUTER_D + term_d) / 2.0
    tz0 = BASE_T + STANDOFF_H + 2.0
    tz1 = tz0 + term_h

    for x0, x1 in [(0, WALL), (OUTER_W - WALL, OUTER_W)]:
        add_box(tris, x0, WALL, BASE_T, x1, ty0, z_top)
        add_box(tris, x0, ty1, BASE_T, x1, OUTER_D - WALL, z_top)
        add_box(tris, x0, ty0, BASE_T, x1, ty1, tz0)
        add_box(tris, x0, ty0, tz1, x1, ty1, z_top)

    # 5. Four corner PCB standoffs (6 mm x 6 mm)
    st = 6.0
    inset = WALL + 2.0
    for sx, sy in [
        (inset, inset),
        (OUTER_W - inset - st, inset),
        (inset, OUTER_D - inset - st),
        (OUTER_W - inset - st, OUTER_D - inset - st),
    ]:
        add_box(tris, sx, sy, BASE_T, sx + st, sy + st, BASE_T + STANDOFF_H)

    # 6. Four M3 screw bosses on front/back walls (clear of switches & barrel jack)
    boss = 8.0
    hole = 3.0  # M3 pilot hole
    for bx in [30.0, OUTER_W - 30.0 - boss]:
        for by in [WALL, OUTER_D - WALL - boss]:
            hx0 = bx + (boss - hole) / 2.0
            hx1 = hx0 + hole
            hy0 = by + (boss - hole) / 2.0
            hy1 = hy0 + hole
            add_box(tris, bx, by, BASE_T, bx + boss, hy0, z_top)
            add_box(tris, bx, hy1, BASE_T, bx + boss, by + boss, z_top)
            add_box(tris, bx, hy0, BASE_T, hx0, hy1, z_top)
            add_box(tris, hx1, hy0, BASE_T, bx + boss, hy1, z_top)

    return tris


def _add_switch_wing(tris, wing_x0, wing_x1, z0, z1, left_margin=None, right_margin=None):
    """Add a side wing plate [wing_x0, wing_x1] x [0, OUTER_D] with SW_PER_SIDE rocker switch cutouts."""
    if left_margin is not None:
        sw_x0 = wing_x0 + left_margin
    elif right_margin is not None:
        sw_x0 = wing_x1 - right_margin - SW_W
    else:
        sw_x0 = (wing_x0 + wing_x1 - SW_W) / 2.0
    sw_x1 = sw_x0 + SW_W

    # Evenly distribute SW_PER_SIDE cutouts along Y with equal margins/gaps
    gap = (OUTER_D - SW_PER_SIDE * SW_D) / (SW_PER_SIDE + 1)
    y_cursor = 0.0
    for i in range(SW_PER_SIDE):
        sy0 = gap + i * (SW_D + gap)
        sy1 = sy0 + SW_D
        # Solid Y-band before this switch
        add_box(tris, wing_x0, y_cursor, z0, wing_x1, sy0, z1)
        # Left & right strips around this switch cutout
        add_box(tris, wing_x0, sy0, z0, sw_x0, sy1, z1)
        add_box(tris, sw_x1, sy0, z0, wing_x1, sy1, z1)
        y_cursor = sy1
    # Final solid Y-band after the last switch
    add_box(tris, wing_x0, y_cursor, z0, wing_x1, OUTER_D, z1)


def build_top_lid():
    tris = []
    z0 = TOP_SKIRT_H
    z1 = TOP_SKIRT_H + BASE_T

    # 1. Left & right switch strips, plus center plate with 4 M3 screw clearance holes
    left_strip_x1 = WALL + 4.0 + SW_W + 4.0       # 29.6 mm
    right_strip_x0 = OUTER_W - left_strip_x1      # 99.2 mm
    _add_switch_wing(tris, 0.0, left_strip_x1, z0, z1, left_margin=WALL + 4.0)
    _add_switch_wing(tris, right_strip_x0, OUTER_W, z0, z1, right_margin=WALL + 4.0)

    # Center plate [left_strip_x1, right_strip_x0] with 4 M3 clearance holes (3.4 mm)
    boss = 8.0
    clr = 3.4
    hy0_f = WALL + (boss - clr) / 2.0
    hy1_f = hy0_f + clr
    hy0_b = OUTER_D - WALL - boss + (boss - clr) / 2.0
    hy1_b = hy0_b + clr

    # Y-bands for front/back screw rows: [0, hy0_f], [hy0_f, hy1_f], [hy1_f, hy0_b], [hy0_b, hy1_b], [hy1_b, OUTER_D]
    add_box(tris, left_strip_x1, 0.0, z0, right_strip_x0, hy0_f, z1)
    add_box(tris, left_strip_x1, hy1_f, z0, right_strip_x0, hy0_b, z1)
    add_box(tris, left_strip_x1, hy1_b, z0, right_strip_x0, OUTER_D, z1)

    hx0_l = 30.0 + (boss - clr) / 2.0
    hx1_l = hx0_l + clr
    hx0_r = (OUTER_W - 30.0 - boss) + (boss - clr) / 2.0
    hx1_r = hx0_r + clr
    for ry0, ry1 in [(hy0_f, hy1_f), (hy0_b, hy1_b)]:
        add_box(tris, left_strip_x1, ry0, z0, hx0_l, ry1, z1)
        add_box(tris, hx1_l, ry0, z0, hx0_r, ry1, z1)
        add_box(tris, hx1_r, ry0, z0, right_strip_x0, ry1, z1)

    # 2. Outer skirt walls (fit over/align with bottom case)
    add_box(tris, 0, 0, 0, OUTER_W, WALL, TOP_SKIRT_H)
    add_box(tris, 0, OUTER_D - WALL, 0, OUTER_W, OUTER_D, TOP_SKIRT_H)
    add_box(tris, 0, WALL, 0, WALL, OUTER_D - WALL, TOP_SKIRT_H)
    add_box(tris, OUTER_W - WALL, WALL, 0, OUTER_W, OUTER_D - WALL, TOP_SKIRT_H)

    # 3. Inner alignment lip (4 corner tabs)
    lip = 2.0
    lip_len = 14.0
    lip_h = 3.0
    for lx0, lx1 in [(WALL, WALL + lip), (OUTER_W - WALL - lip, OUTER_W - WALL)]:
        add_box(tris, lx0, WALL + 4, -lip_h, lx1, WALL + 4 + lip_len, 0)
        add_box(tris, lx0, OUTER_D - WALL - 4 - lip_len, -lip_h, lx1, OUTER_D - WALL - 4, 0)

    return tris


def add_holed_box(tris, x0, y0, z0, x1, y1, z1, hole_w, hole_d):
    """Append a box [x0,x1] x [y0,y1] x [z0,z1] with a centered rectangular through-hole."""
    hx0 = (x0 + x1 - hole_w) / 2.0
    hx1 = hx0 + hole_w
    hy0 = (y0 + y1 - hole_d) / 2.0
    hy1 = hy0 + hole_d
    add_box(tris, x0, y0, z0, x1, hy0, z1)
    add_box(tris, x0, hy1, z0, x1, y1, z1)
    add_box(tris, x0, hy0, z0, hx0, hy1, z1)
    add_box(tris, hx1, hy0, z0, x1, hy1, z1)


def build_wall_mount_back_case(standoff_h=12.0):
    """
    Open-frame back plate for wall mounting:
    - Base plate with a 2x2 grid of weight/filament-saving cutouts in the middle
    - 4 elevated corner PCB standoffs with M3 screw holes + stepped base collars & gussets
    - 4 reinforced external wall-mounting tabs with 5 mm screw holes
    """
    tris = []
    # 1. Base plate with 2x2 grid of cutouts in the middle to save filament
    #    Keep an 18 mm perimeter border and 10 mm center cross-ribs
    border = 18.0
    rib = 10.0
    cut_w = (OUTER_W - 2 * border - rib) / 2.0
    cut_d = (OUTER_D - 2 * border - rib) / 2.0

    cx0 = border
    cx1 = border + cut_w
    cx2 = cx1 + rib
    cx3 = cx2 + cut_w

    cy0 = border
    cy1 = border + cut_d
    cy2 = cy1 + rib
    cy3 = cy2 + cut_d

    # 2. Four elevated corner PCB standoffs (8 mm x 8 mm) with 2.2 mm M2 clearance holes
    #    Centered at 109.0 mm (X) x 79.0 mm (Y) screw-to-screw spacing
    #    Captive M2 nut pockets (4.3 mm x 4.3 mm x 2.4 mm) in the base plate underneath
    st = 8.0
    collar = 12.0
    collar_h = 4.0
    pcb_hole = 2.2
    nut_pocket = 4.3
    screw_dx = 109.0
    screw_dy = 79.0
    sx0 = (OUTER_W - screw_dx - st) / 2.0
    sx1 = sx0 + screw_dx
    sy0 = (OUTER_D - screw_dy - st) / 2.0
    sy1 = sy0 + screw_dy

    # Perimeter strips (split around the 4 corner nut-pocket blocks)
    add_box(tris, cx0, 0, 0, cx3, cy0, BASE_T)               # Bottom border (middle)
    add_box(tris, cx0, cy3, 0, cx3, OUTER_D, BASE_T)         # Top border (middle)
    add_box(tris, 0, cy0, 0, cx0, cy3, BASE_T)               # Left border (middle)
    add_box(tris, cx3, cy0, 0, OUTER_W, cy3, BASE_T)         # Right border (middle)
    # 4 corner base blocks with centered 5.8 mm x 5.8 mm M3 nut pockets
    # (note: standoff centers are at sx+4, sy+4; we place the nut pocket centered at standoff center)
    for bx0, by0, bx1, by1, sx, sy in [
        (0, 0, cx0, cy0, sx0, sy0),
        (cx3, 0, OUTER_W, cy0, sx1, sy0),
        (0, cy3, cx0, OUTER_D, sx0, sy1),
        (cx3, cy3, OUTER_W, OUTER_D, sx1, sy1),
    ]:
        nx0 = sx + (st - nut_pocket) / 2.0
        nx1 = nx0 + nut_pocket
        ny0 = sy + (st - nut_pocket) / 2.0
        ny1 = ny0 + nut_pocket
        add_box(tris, bx0, by0, 0, bx1, ny0, BASE_T)
        add_box(tris, bx0, ny1, 0, bx1, by1, BASE_T)
        add_box(tris, bx0, ny0, 0, nx0, ny1, BASE_T)
        add_box(tris, nx1, ny0, 0, bx1, ny1, BASE_T)

    # Center cross-ribs
    add_box(tris, cx1, cy0, 0, cx2, cy3, BASE_T)             # Vertical center rib
    add_box(tris, cx0, cy1, 0, cx1, cy2, BASE_T)             # Horizontal left rib
    add_box(tris, cx2, cy1, 0, cx3, cy2, BASE_T)             # Horizontal right rib

    corners = [
        (sx0, sy0, 1, 1),
        (sx1, sy0, -1, 1),
        (sx0, sy1, 1, -1),
        (sx1, sy1, -1, -1),
    ]
    for sx, sy, dx, dy in corners:
        # Main elevated standoff with M3 hole
        add_holed_box(
            tris,
            sx, sy, BASE_T,
            sx + st, sy + st, BASE_T + standoff_h,
            pcb_hole, pcb_hole,
        )
        # Stepped base collar around standoff (keeps 3 mm center hole clear)
        pad = (collar - st) / 2.0
        add_holed_box(
            tris,
            sx - pad, sy - pad, BASE_T,
            sx + st + pad, sy + st + pad, BASE_T + collar_h,
            st, st,
        )
        # Inward gusset ribs along X and Y (6 mm long, 3 mm thick, 7 mm tall)
        rib_len = 6.0
        rib_t = 3.0
        rib_h = 7.0
        gx0 = sx + st if dx > 0 else sx - rib_len
        gx1 = gx0 + rib_len
        gy_mid = sy + (st - rib_t) / 2.0
        add_box(tris, gx0, gy_mid, BASE_T, gx1, gy_mid + rib_t, BASE_T + rib_h)

        gy0 = sy + st if dy > 0 else sy - rib_len
        gy1 = gy0 + rib_len
        gx_mid = sx + (st - rib_t) / 2.0
        add_box(tris, gx_mid, gy0, BASE_T, gx_mid + rib_t, gy1, BASE_T + rib_h)

    # 3. Four reinforced external wall-mounting tabs (left & right sides) with 5 mm screw holes
    #    Includes inward anchor overlap onto the base plate + top/bottom gusset ribs
    ear_w = 16.0
    ear_d = 18.0
    ear_t = 4.5
    anchor_w = 8.0
    rib_t = 3.0
    rib_h = 3.0
    wall_hole = 5.0
    ear_y_positions = [12.0, OUTER_D - 12.0 - ear_d]
    for ey in ear_y_positions:
        # Left tab (-X) with inward anchor & top/bottom ribs
        add_holed_box(
            tris,
            -ear_w, ey, 0,
            0, ey + ear_d, ear_t,
            wall_hole, wall_hole,
        )
        add_box(tris, 0, ey, BASE_T, anchor_w, ey + ear_d, ear_t)
        add_box(tris, -ear_w + 4.0, ey, ear_t, anchor_w, ey + rib_t, ear_t + rib_h)
        add_box(tris, -ear_w + 4.0, ey + ear_d - rib_t, ear_t, anchor_w, ey + ear_d, ear_t + rib_h)

        # Right tab (+X) with inward anchor & top/bottom ribs
        add_holed_box(
            tris,
            OUTER_W, ey, 0,
            OUTER_W + ear_w, ey + ear_d, ear_t,
            wall_hole, wall_hole,
        )
        add_box(tris, OUTER_W - anchor_w, ey, BASE_T, OUTER_W, ey + ear_d, ear_t)
        add_box(tris, OUTER_W - anchor_w, ey, ear_t, OUTER_W + ear_w - 4.0, ey + rib_t, ear_t + rib_h)
        add_box(tris, OUTER_W - anchor_w, ey + ear_d - rib_t, ear_t, OUTER_W + ear_w - 4.0, ey + ear_d, ear_t + rib_h)

    return tris


def main():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bottom_path = os.path.join(repo_root, "stl", "bottom_case.stl")
    top_path = os.path.join(repo_root, "stl", "top_lid.stl")
    wall_mount_path = os.path.join(repo_root, "stl", "wall_mount_back_case.stl")

    bottom_tris = build_bottom_case()
    top_tris = build_top_lid()
    wall_mount_tris = build_wall_mount_back_case()

    write_binary_stl(bottom_path, bottom_tris, "ESP32 8-Ch Relay Bottom Case")
    write_binary_stl(top_path, top_tris, "ESP32 8-Ch Relay Top Lid")
    write_binary_stl(wall_mount_path, wall_mount_tris, "ESP32 8-Ch Relay Wall-Mount Back Case")

    print(f"Generated {bottom_path} ({len(bottom_tris)} triangles)")
    print(f"Generated {top_path} ({len(top_tris)} triangles)")
    print(f"Generated {wall_mount_path} ({len(wall_mount_tris)} triangles)")


if __name__ == "__main__":
    main()

