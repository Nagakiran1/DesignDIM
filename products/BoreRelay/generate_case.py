#!/usr/bin/env python3
"""
Parametric 3D-printable enclosure generator for:
  - 4-channel Relay Module: 91 mm x 33 mm (4x M3 nut-and-bolt standoffs)
  - Hi-Link Buck Converter: 40 mm x 24 mm (with under-pin solder clearance)

Outputs:
  - STL/back_case.stl
  - STL/top_lid.stl
"""

import os
import struct
import numpy as np


# ---------------------------------------------------------------------------
# Minimal watertight mesh builder (axis-aligned boxes & cylinders/hexes)
# ---------------------------------------------------------------------------

class MeshBuilder:
    def __init__(self):
        self.triangles = []  # list of (v0, v1, v2) with outward normals

    def add_tri(self, v0, v1, v2):
        self.triangles.append((
            np.asarray(v0, dtype=np.float32),
            np.asarray(v1, dtype=np.float32),
            np.asarray(v2, dtype=np.float32),
        ))

    def add_quad(self, v0, v1, v2, v3):
        """Add a quad (v0, v1, v2, v3) in CCW order when viewed from outside."""
        self.add_tri(v0, v1, v2)
        self.add_tri(v0, v2, v3)

    def add_box(self, x0, y0, z0, x1, y1, z1):
        """Add an axis-aligned solid box from (x0,y0,z0) to (x1,y1,z1)."""
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            return
        p000 = (x0, y0, z0)
        p100 = (x1, y0, z0)
        p110 = (x1, y1, z0)
        p010 = (x0, y1, z0)
        p001 = (x0, y0, z1)
        p101 = (x1, y0, z1)
        p111 = (x1, y1, z1)
        p011 = (x0, y1, z1)

        # Bottom (-Z), Top (+Z)
        self.add_quad(p000, p010, p110, p100)
        self.add_quad(p001, p101, p111, p011)
        # Front (-Y), Back (+Y)
        self.add_quad(p000, p100, p101, p001)
        self.add_quad(p010, p011, p111, p110)
        # Left (-X), Right (+X)
        self.add_quad(p000, p001, p011, p010)
        self.add_quad(p100, p110, p111, p101)

    def add_hollow_tube(self, cx, cy, z0, z1, r_outer, r_inner, segments=24):
        """Add a vertical hollow cylinder (or polygonal tube) from z0 to z1."""
        angles = np.linspace(0, 2 * np.pi, segments, endpoint=False)
        co = np.cos(angles)
        si = np.sin(angles)

        for i in range(segments):
            j = (i + 1) % segments
            ox0, oy0 = cx + r_outer * co[i], cy + r_outer * si[i]
            ox1, oy1 = cx + r_outer * co[j], cy + r_outer * si[j]
            ix0, iy0 = cx + r_inner * co[i], cy + r_inner * si[i]
            ix1, iy1 = cx + r_inner * co[j], cy + r_inner * si[j]

            # Outer wall
            self.add_quad((ox0, oy0, z0), (ox1, oy1, z0), (ox1, oy1, z1), (ox0, oy0, z1))
            # Inner wall (reversed winding)
            self.add_quad((ix0, iy0, z0), (ix0, iy0, z1), (ix1, iy1, z1), (ix1, iy1, z0))
            # Top cap
            self.add_quad((ix0, iy0, z1), (ox0, oy0, z1), (ox1, oy1, z1), (ix1, iy1, z1))
            # Bottom cap
            self.add_quad((ox0, oy0, z0), (ix0, iy0, z0), (ix1, iy1, z0), (ox1, oy1, z0))

    def add_rect_with_hole(self, x0, y0, x1, y1, z0, z1, cx, cy, r_hole, segments=24):
        """Add a solid rectangular plate from (x0,y0,z0) to (x1,y1,z1) with a round through-hole at (cx,cy)."""
        # Outer 4 walls of the rectangle
        p000, p100, p110, p010 = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
        p001, p101, p111, p011 = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
        self.add_quad(p000, p100, p101, p001)
        self.add_quad(p010, p011, p111, p110)
        self.add_quad(p000, p001, p011, p010)
        self.add_quad(p100, p110, p111, p101)

        # Include the 4 exact rectangle corner angles so no corner is ever clipped
        corner_angles = [
            np.arctan2(y0 - cy, x0 - cx) % (2 * np.pi),
            np.arctan2(y0 - cy, x1 - cx) % (2 * np.pi),
            np.arctan2(y1 - cy, x1 - cx) % (2 * np.pi),
            np.arctan2(y1 - cy, x0 - cx) % (2 * np.pi),
        ]
        angles = np.unique(np.sort(np.concatenate([
            np.linspace(0, 2 * np.pi, segments, endpoint=False),
            corner_angles,
        ])))
        n_ang = len(angles)
        for i in range(n_ang):
            j = (i + 1) % n_ang
            a0, a1 = angles[i], angles[j]
            ix0, iy0 = cx + r_hole * np.cos(a0), cy + r_hole * np.sin(a0)
            ix1, iy1 = cx + r_hole * np.cos(a1), cy + r_hole * np.sin(a1)

            # Project ray from (cx, cy) onto rectangle [x0, x1] x [y0, y1]
            def rect_pt(ang):
                dx, dy = np.cos(ang), np.sin(ang)
                tx = (x1 - cx) / dx if dx > 1e-9 else ((x0 - cx) / dx if dx < -1e-9 else 1e9)
                ty = (y1 - cy) / dy if dy > 1e-9 else ((y0 - cy) / dy if dy < -1e-9 else 1e9)
                t = min(tx, ty)
                return (cx + t * dx, cy + t * dy)

            ox0, oy0 = rect_pt(a0)
            ox1, oy1 = rect_pt(a1)

            # Inner hole wall
            self.add_quad((ix0, iy0, z0), (ix0, iy0, z1), (ix1, iy1, z1), (ix1, iy1, z0))
            # Top cap
            self.add_quad((ix0, iy0, z1), (ox0, oy0, z1), (ox1, oy1, z1), (ix1, iy1, z1))
            # Bottom cap
            self.add_quad((ox0, oy0, z0), (ix0, iy0, z0), (ix1, iy1, z0), (ox1, oy1, z0))

    def write_stl(self, path):
        tris = self.triangles
        with open(path, "wb") as f:
            header = b"BoreRelay Enclosure STL - Generated by Antigravity".ljust(80, b"\x00")
            f.write(header[:80])
            f.write(struct.pack("<I", len(tris)))
            for v0, v1, v2 in tris:
                n = np.cross(v1 - v0, v2 - v0)
                norm = np.linalg.norm(n)
                if norm > 1e-9:
                    n = n / norm
                else:
                    n = np.array([0.0, 0.0, 0.0], dtype=np.float32)
                f.write(struct.pack(
                    "<12fH",
                    float(n[0]), float(n[1]), float(n[2]),
                    float(v0[0]), float(v0[1]), float(v0[2]),
                    float(v1[0]), float(v1[1]), float(v1[2]),
                    float(v2[0]), float(v2[1]), float(v2[2]),
                    0,
                ))
        return len(tris)


# ---------------------------------------------------------------------------
# Enclosure dimensions (all in mm)
# ---------------------------------------------------------------------------

# Relay PCB
RELAY_L = 91.0
RELAY_W = 33.0
RELAY_HOLE_INSET = 3.0  # standard 3mm inset from PCB edges for M3 holes

# Hi-Link Buck Converter
HILINK_L = 40.0
HILINK_W = 24.0
HILINK_PIN_CLEARANCE = 7.0  # space below Hi-Link body for soldered pins & wires

# Enclosure layout
WALL = 2.4
FLOOR = 2.4
GAP = 6.0          # gap between relay PCB and Hi-Link
MARGIN_X = 5.0     # internal X margin around components
MARGIN_Y = 5.0     # internal Y margin around components
INNER_H = 30.0     # internal height (accommodates relays + terminals + daughterboard)

INNER_L = MARGIN_X + RELAY_L + MARGIN_X                  # 101.0 mm
INNER_W = MARGIN_Y + RELAY_W + GAP + HILINK_W + MARGIN_Y # 73.0 mm

OUTER_L = INNER_L + 2 * WALL  # 105.8 mm
OUTER_W = INNER_W + 2 * WALL  # 77.8 mm
OUTER_H = FLOOR + INNER_H     # 32.4 mm

# M3 hardware (sized for very short M3 x 6-8mm screws + FDM hole clearance)
M3_CLEAR_R = 1.8   # 3.6 mm diameter through-hole for smooth M3 bolt fit
STANDOFF_R = 4.0   # 8.0 mm outer diameter standoff
STANDOFF_H = 2.0   # 2.0 mm standoff height above floor (M3 x 6mm screw friendly)


def build_back_case():
    m = MeshBuilder()

    # Precompute component coordinates so floor cutouts & internal wall-mount bosses
    # avoid standoffs, rails, and components cleanly.
    relay_x0 = WALL + MARGIN_X
    relay_y0 = WALL + MARGIN_Y
    hilink_x0 = WALL + (INNER_L - HILINK_L) / 2.0
    hilink_y0 = relay_y0 + RELAY_W + GAP

    # 1. Bottom floor with filament-saving cutouts, 4x relay M3 hex-nut pockets
    #    (through-hole all the way through FLOOR), and 2x internal 93mm wall mounts.
    perim = 12.0
    hx_L = relay_x0 + RELAY_HOLE_INSET          # 10.4
    hx_R = relay_x0 + RELAY_L - RELAY_HOLE_INSET # 95.4
    hy_F = relay_y0 + RELAY_HOLE_INSET          # 10.4
    hy_B = relay_y0 + RELAY_W - RELAY_HOLE_INSET # 37.4
    hs = 4.0  # half-size of 8x8mm standoff floor square
    M3_HEX_NUT_R = 3.3  # 5.72 mm across flats (recessed M3 hex nut trap)

    mount_spacing = 93.0
    mount_y = hilink_y0 + HILINK_W / 2.0
    mount_r = 4.5

    # Front strip (y = 0 .. hy_F - hs = 0 .. 6.4)
    m.add_box(0, 0, 0, OUTER_L, hy_F - hs, FLOOR)

    # Front standoff band (y = hy_F - hs .. hy_F + hs = 6.4 .. 14.4)
    m.add_box(0, hy_F - hs, 0, hx_L - hs, hy_F + hs, FLOOR)
    m.add_rect_with_hole(hx_L - hs, hy_F - hs, hx_L + hs, hy_F + hs, 0.0, FLOOR, hx_L, hy_F, M3_HEX_NUT_R, segments=6)
    m.add_box(hx_L + hs, hy_F - hs, 0, hx_R - hs, hy_F + hs, FLOOR)
    m.add_rect_with_hole(hx_R - hs, hy_F - hs, hx_R + hs, hy_F + hs, 0.0, FLOOR, hx_R, hy_F, M3_HEX_NUT_R, segments=6)
    m.add_box(hx_R + hs, hy_F - hs, 0, OUTER_L, hy_F + hs, FLOOR)

    # Relay middle band (y = 14.4 .. 33.4): solid floor for maximum rigidity
    m.add_box(0, hy_F + hs, 0, OUTER_L, hy_B - hs, FLOOR)

    # Back relay standoff band (y = hy_B - hs .. hy_B + hs = 33.4 .. 41.4)
    m.add_box(0, hy_B - hs, 0, hx_L - hs, hy_B + hs, FLOOR)
    m.add_rect_with_hole(hx_L - hs, hy_B - hs, hx_L + hs, hy_B + hs, 0.0, FLOOR, hx_L, hy_B, M3_HEX_NUT_R, segments=6)
    m.add_box(hx_L + hs, hy_B - hs, 0, hx_R - hs, hy_B + hs, FLOOR)
    m.add_rect_with_hole(hx_R - hs, hy_B - hs, hx_R + hs, hy_B + hs, 0.0, FLOOR, hx_R, hy_B, M3_HEX_NUT_R, segments=6)
    m.add_box(hx_R + hs, hy_B - hs, 0, OUTER_L, hy_B + hs, FLOOR)

    # Back strip (y = OUTER_W - perim .. OUTER_W)
    m.add_box(0, OUTER_W - perim, 0, OUTER_L, OUTER_W, FLOOR)

    # Hi-Link band (y = hy_B + hs .. OUTER_W - perim = 41.4 .. 65.8): solid floor
    # split cleanly around the 2x internal 93mm wall-mount plates
    m.add_box(0, hy_B + hs, 0, OUTER_L, mount_y - mount_r, FLOOR)
    m.add_box(0, mount_y + mount_r, 0, OUTER_L, OUTER_W - perim, FLOOR)
    m.add_box(0, mount_y - mount_r, 0, WALL, mount_y + mount_r, FLOOR)
    m.add_box(perim, mount_y - mount_r, 0, OUTER_L - perim, mount_y + mount_r, FLOOR)
    m.add_box(OUTER_L - WALL, mount_y - mount_r, 0, OUTER_L, mount_y + mount_r, FLOOR)

    # 2. Outer walls with side cable/wire entry & filament-saving ventilation cutouts
    # Left wall (X = 0..WALL) with 2 ventilation/filament-saving windows
    m.add_box(0, 0, FLOOR, WALL, OUTER_W, FLOOR + 8.0)
    m.add_box(0, 0, OUTER_H - 8.0, WALL, OUTER_W, OUTER_H)
    for ly in [0.0, 22.0, OUTER_W / 2.0 - 3.0, OUTER_W - 25.0, OUTER_W - 6.0]:
        m.add_box(0, ly, FLOOR + 8.0, WALL, min(ly + 6.0, OUTER_W), OUTER_H - 8.0)

    # Right wall (X = OUTER_L-WALL..OUTER_L) with a 20mm x 12mm cable entry slot
    rx0, rx1 = OUTER_L - WALL, OUTER_L
    slot_y0, slot_y1 = OUTER_W / 2 - 10.0, OUTER_W / 2 + 10.0
    slot_z1 = FLOOR + 12.0
    m.add_box(rx0, 0, FLOOR, rx1, slot_y0, OUTER_H)
    m.add_box(rx0, slot_y1, FLOOR, rx1, OUTER_W, OUTER_H)
    m.add_box(rx0, slot_y0, slot_z1, rx1, slot_y1, OUTER_H)

    # Front wall (Y = 0..WALL) - segmented for terminal wire access & ventilation
    fy0, fy1 = 0, WALL
    f_cut_x0, f_cut_x1 = WALL + 15.0, WALL + 65.0
    f_cut_z0, f_cut_z1 = FLOOR + 8.0, FLOOR + 20.0
    m.add_box(WALL, fy0, FLOOR, f_cut_x0, fy1, OUTER_H)
    m.add_box(f_cut_x1, fy0, FLOOR, OUTER_L - WALL, fy1, OUTER_H)
    m.add_box(f_cut_x0, fy0, FLOOR, f_cut_x1, fy1, f_cut_z0)
    m.add_box(f_cut_x0, fy0, f_cut_z1, f_cut_x1, fy1, OUTER_H)

    # Back wall (Y = OUTER_W-WALL..OUTER_W) with 3 ventilation slots
    by0, by1 = OUTER_W - WALL, OUTER_W
    m.add_box(WALL, by0, FLOOR, OUTER_L - WALL, by1, FLOOR + 10.0)
    m.add_box(WALL, by0, FLOOR + 22.0, OUTER_L - WALL, by1, OUTER_H)
    for px in [WALL, WALL + 25.0, WALL + 50.0, WALL + 75.0, OUTER_L - WALL - 6.0]:
        m.add_box(px, by0, FLOOR + 10.0, min(px + 6.0, OUTER_L - WALL), by1, FLOOR + 22.0)

    # 3. Relay Module M3 Standoffs (91 mm x 33 mm)
    relay_holes = [
        (relay_x0 + RELAY_HOLE_INSET, relay_y0 + RELAY_HOLE_INSET),
        (relay_x0 + RELAY_L - RELAY_HOLE_INSET, relay_y0 + RELAY_HOLE_INSET),
        (relay_x0 + RELAY_HOLE_INSET, relay_y0 + RELAY_W - RELAY_HOLE_INSET),
        (relay_x0 + RELAY_L - RELAY_HOLE_INSET, relay_y0 + RELAY_W - RELAY_HOLE_INSET),
    ]
    for hx, hy in relay_holes:
        m.add_hollow_tube(hx, hy, FLOOR, FLOOR + STANDOFF_H, STANDOFF_R, M3_CLEAR_R, segments=24)

    # 4. Hi-Link Buck Converter Cradle (40 mm x 24 mm)
    rail_w = 2.5
    m.add_box(hilink_x0, hilink_y0, FLOOR, hilink_x0 + HILINK_L, hilink_y0 + rail_w, FLOOR + HILINK_PIN_CLEARANCE)
    m.add_box(hilink_x0, hilink_y0 + HILINK_W - rail_w, FLOOR, hilink_x0 + HILINK_L, hilink_y0 + HILINK_W, FLOOR + HILINK_PIN_CLEARANCE)
    lip_h = FLOOR + HILINK_PIN_CLEARANCE + 4.0
    lip_t = 2.0
    m.add_box(hilink_x0 - lip_t, hilink_y0 - lip_t, FLOOR, hilink_x0, hilink_y0 + 8.0, lip_h)
    m.add_box(hilink_x0 + HILINK_L, hilink_y0 - lip_t, FLOOR, hilink_x0 + HILINK_L + lip_t, hilink_y0 + 8.0, lip_h)
    m.add_box(hilink_x0 - lip_t, hilink_y0 + HILINK_W - 8.0, FLOOR, hilink_x0, hilink_y0 + HILINK_W + lip_t, lip_h)
    m.add_box(hilink_x0 + HILINK_L, hilink_y0 + HILINK_W - 8.0, FLOOR, hilink_x0 + HILINK_L + lip_t, hilink_y0 + HILINK_W + lip_t, lip_h)

    # 5. Four corner M3 lid-mounting bosses (top 8mm) + full-height side buttresses
    boss_r = 3.5
    boss_inset = WALL + 4.5
    boss_z0 = OUTER_H - 8.0
    rib_half = 2.0
    corners = [
        (boss_inset, boss_inset, True, True),
        (OUTER_L - boss_inset, boss_inset, False, True),
        (boss_inset, OUTER_W - boss_inset, True, False),
        (OUTER_L - boss_inset, OUTER_W - boss_inset, False, False),
    ]
    for bx, by, is_left, is_front in corners:
        m.add_hollow_tube(bx, by, boss_z0, OUTER_H, boss_r, M3_CLEAR_R, segments=20)
        if is_left:
            m.add_box(WALL, by - rib_half, FLOOR, bx - boss_r + 0.4, by + rib_half, OUTER_H)
        else:
            m.add_box(bx + boss_r - 0.4, by - rib_half, FLOOR, OUTER_L - WALL, by + rib_half, OUTER_H)
        if is_front:
            m.add_box(bx - rib_half, WALL, FLOOR, bx + rib_half, by - boss_r + 0.4, OUTER_H)
        else:
            m.add_box(bx - rib_half, by + boss_r - 0.4, FLOOR, bx + rib_half, OUTER_W - WALL, OUTER_H)

    # 6. Internal wall-mounting bosses (2x M3 holes spaced 93.0 mm apart)
    #    Solid rectangular plates filling the perimeter gap around each M3 hole.
    mount_x_positions = [
        OUTER_L / 2.0 - mount_spacing / 2.0,
        OUTER_L / 2.0 + mount_spacing / 2.0,
    ]
    m.add_rect_with_hole(
        WALL, mount_y - mount_r, perim, mount_y + mount_r,
        0.0, FLOOR + 2.5, mount_x_positions[0], mount_y, M3_CLEAR_R, segments=24
    )
    m.add_rect_with_hole(
        OUTER_L - perim, mount_y - mount_r, OUTER_L - WALL, mount_y + mount_r,
        0.0, FLOOR + 2.5, mount_x_positions[1], mount_y, M3_CLEAR_R, segments=24
    )

    return m


def build_top_lid():
    m = MeshBuilder()
    LID_T = 2.4
    LIP_H = 3.0
    LIP_T = 1.8
    CLEARANCE = 0.3

    # 1. Top plate with:
    #    - Large visibility/access window over the relay LEDs & terminals
    #    - Ventilation slots over the Hi-Link buck converter
    #    - 4x M3 corner mounting holes
    # Build top plate as a frame + ventilated bars
    # Outer frame:
    frame_w = 10.0
    # Left & Right strips
    m.add_box(0, 0, 0, frame_w, OUTER_W, LID_T)
    m.add_box(OUTER_L - frame_w, 0, 0, OUTER_L, OUTER_W, LID_T)
    # Front & Back strips
    m.add_box(frame_w, 0, 0, OUTER_L - frame_w, frame_w, LID_T)
    m.add_box(frame_w, OUTER_W - frame_w, 0, OUTER_L - frame_w, OUTER_W, LID_T)

    # Middle divider bar between Relay window (lower Y) and Hi-Link vent area (upper Y)
    div_y0 = WALL + MARGIN_Y + RELAY_W + 1.0
    div_y1 = div_y0 + 4.0
    m.add_box(frame_w, div_y0, 0, OUTER_L - frame_w, div_y1, LID_T)

    # Ventilation louvers over Hi-Link area (between div_y1 and OUTER_W - frame_w)
    # Leave 4mm vent slots between 4mm ribs
    x = frame_w + 5.0
    while x + 4.0 < OUTER_L - frame_w:
        m.add_box(x, div_y1, 0, x + 4.0, OUTER_W - frame_w, LID_T)
        x += 9.0

    # 2. Inner alignment lip (fits inside back_case)
    ix0 = WALL + CLEARANCE
    iy0 = WALL + CLEARANCE
    ix1 = OUTER_L - WALL - CLEARANCE
    iy1 = OUTER_W - WALL - CLEARANCE
    # Four lip segments (skipping corners where M3 bosses sit)
    m.add_box(ix0 + 8.0, iy0, -LIP_H, ix1 - 8.0, iy0 + LIP_T, 0)
    m.add_box(ix0 + 8.0, iy1 - LIP_T, -LIP_H, ix1 - 8.0, iy1, 0)
    m.add_box(ix0, iy0 + 8.0, -LIP_H, ix0 + LIP_T, iy1 - 8.0, 0)
    m.add_box(ix1 - LIP_T, iy0 + 8.0, -LIP_H, ix1, iy1 - 8.0, 0)

    # 3. 4x M3 corner mounting collars on the lid (matching WALL + 4.5 inset)
    boss_inset = WALL + 4.5
    lid_holes = [
        (boss_inset, boss_inset),
        (OUTER_L - boss_inset, boss_inset),
        (boss_inset, OUTER_W - boss_inset),
        (OUTER_L - boss_inset, OUTER_W - boss_inset),
    ]
    for bx, by in lid_holes:
        m.add_hollow_tube(bx, by, 0, LID_T, 3.8, M3_CLEAR_R, segments=20)

    return m


if __name__ == "__main__":
    os.makedirs("STL", exist_ok=True)
    back = build_back_case()
    n_back = back.write_stl("STL/back_case.stl")
    print(f"STL/back_case.stl: {n_back} triangles | outer {OUTER_L:.1f} x {OUTER_W:.1f} x {OUTER_H:.1f} mm")

    lid = build_top_lid()
    n_lid = lid.write_stl("STL/top_lid.stl")
    print(f"STL/top_lid.stl:   {n_lid} triangles | outer {OUTER_L:.1f} x {OUTER_W:.1f} x 2.4 mm (+3.0 mm lip)")

