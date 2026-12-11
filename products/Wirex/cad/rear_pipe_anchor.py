"""
Parametric 3D-printable Rear-End Horizontal-to-Vertical Sliding Pipe Anchor
for Wirex flush-valve pull-wire conduit.

Features:
1. Push-in horizontal tube socket (14 mm deep) with chamfered entry.
2. Internal stepped stop shoulder (narrows to 1.6 mm wire bore) so pulling
   tension seats the pipe against the step instead of pulling it through.
3. Smooth R=8 mm quarter-circle U-groove sliding tip ("fairlead" saddle) so
   leaving the pipe horizontal along the top edge smoothly redirects the
   pull-wire 90 degrees downward to lift the flush valve without sharp edges.
4. Wide flat base (Z=0) with side mounting wings for easy gluing / 3M VHB tape
   onto the top edge of the tank/box.

Generates:
- stl/rear_pipe_anchor_2mm_od.stl  (for 2.0 mm OD pipe, 2.20 mm socket)
- stl/rear_pipe_anchor_4mm_od.stl  (for 4.0 mm OD x 2.0 mm ID PTFE Bowden tube, 4.20 mm socket)
"""

import math
import os
import struct


def write_binary_stl(filename, triangles):
    """Write a list of ((v0, v1, v2)) triangles to a binary STL file."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with open(filename, "wb") as f:
        header = b"Wirex Rear Pipe Sliding Anchor (mm)" + b" " * (80 - 35)
        f.write(header[:80])
        f.write(struct.pack("<I", len(triangles)))
        for v0, v1, v2 in triangles:
            ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
            vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            if length > 1e-12:
                nx, ny, nz = nx / length, ny / length, nz / length
            else:
                nx, ny, nz = 0.0, 0.0, 0.0
            f.write(
                struct.pack(
                    "<12fH",
                    nx, ny, nz,
                    v0[0], v0[1], v0[2],
                    v1[0], v1[1], v1[2],
                    v2[0], v2[1], v2[2],
                    0,
                )
            )


def add_quad(tris, a, b, c, d):
    """Add quad (a, b, c, d) as two CCW triangles."""
    tris.append((a, b, c))
    tris.append((a, c, d))


def rect_boundary_point(theta, half_w, z_min, z_max, z_center):
    """Project angle theta from (0, z_center) onto rectangle [-half_w, half_w] x [z_min, z_max]."""
    dy = math.cos(theta)
    dz = math.sin(theta)
    t_vals = []
    if abs(dy) > 1e-9:
        t_vals.append((half_w if dy > 0 else -half_w) / dy)
    if abs(dz) > 1e-9:
        t_vals.append(((z_max - z_center) if dz > 0 else (z_min - z_center)) / dz)
    t = min(v for v in t_vals if v > 0)
    return (t * dy, z_center + t * dz)


def build_annular_section(tris, x0, x1, r_inner0, r_inner1, half_w, z_min, z_max, z_center, n_seg=48, cap_start=False, cap_end=False):
    """Build a watertight rectangular prism with a circular axial bore from x0 to x1."""
    thetas = [2.0 * math.pi * i / n_seg for i in range(n_seg)]
    outer_pts = [rect_boundary_point(th, half_w, z_min, z_max, z_center) for th in thetas]

    in0 = [(x0, r_inner0 * math.cos(th), z_center + r_inner0 * math.sin(th)) for th in thetas]
    in1 = [(x1, r_inner1 * math.cos(th), z_center + r_inner1 * math.sin(th)) for th in thetas]
    out0 = [(x0, oy, oz) for oy, oz in outer_pts]
    out1 = [(x1, oy, oz) for oy, oz in outer_pts]

    for i in range(n_seg):
        j = (i + 1) % n_seg
        # Outer wall (outward normal)
        add_quad(tris, out0[i], out0[j], out1[j], out1[i])
        # Inner bore wall (inward normal)
        add_quad(tris, in0[i], in1[i], in1[j], in0[j])
        if cap_start:
            add_quad(tris, out0[i], in0[i], in0[j], out0[j])
        if cap_end:
            add_quad(tris, out1[i], out1[j], in1[j], in1[i])


def build_box(tris, x0, x1, y0, y1, z0, z1):
    """Add an axis-aligned watertight box."""
    p000 = (x0, y0, z0)
    p100 = (x1, y0, z0)
    p110 = (x1, y1, z0)
    p010 = (x0, y1, z0)
    p001 = (x0, y0, z1)
    p101 = (x1, y0, z1)
    p111 = (x1, y1, z1)
    p011 = (x0, y1, z1)

    add_quad(tris, p000, p010, p110, p100)  # bottom (-Z)
    add_quad(tris, p001, p101, p111, p011)  # top (+Z)
    add_quad(tris, p000, p001, p011, p010)  # back (-X)
    add_quad(tris, p100, p110, p111, p101)  # front (+X)
    add_quad(tris, p000, p100, p101, p001)  # left (-Y)
    add_quad(tris, p010, p011, p111, p110)  # right (+Y)


def build_curved_sliding_tip(tris, x_start, half_w, z_base, z_center, groove_w, r_curve, n_arc=24):
    """
    Build the front 90-degree smooth sliding fairlead tip starting at x_start.
    The wire exits at (x_start, 0, z_center) and glides over a smooth quarter-circle
    U-groove of radius r_curve, turning 90 degrees downward.
    """
    # Center of curvature for the groove floor:
    # At phi=0 (top, horizontal): groove floor is at z_floor = z_center - 0.8
    # Arc center is at (x_start, z_arc_c) where z_arc_c = z_floor - r_curve
    z_floor_top = z_center - 0.8
    z_arc_c = z_floor_top - r_curve
    groove_half = groove_w / 2.0

    # Build left and right side cheeks + curved center floor as a swept U-profile
    # For each angle phi from 0 (straight up, +Z) to pi/2 (straight forward, +X):
    # Inner groove floor radius = r_curve
    # Outer wall of tip = r_curve + (z_base_offset) -> we keep a solid body down to z_base
    # and curve the outer nose cleanly.
    wall_t = 3.2  # cheek wall height above groove floor
    # Profile in (r_radial, y) at each phi:
    # 8-point U-section around the groove:
    #   0: (-half_w, inner_r_bottom) -> we anchor bottom to z_base or inner_back
    # Actually, sweeping a clean U-channel of radial thickness T_rad = 4.0 mm
    # plus a solid support block underneath is super clean and watertight!
    r_outer = r_curve + wall_t

    def u_ring(phi):
        # Direction vectors in XZ plane:
        # radial unit vector u_r = (sin(phi), cos(phi))
        # At phi=0: u_r = (0, 1) -> +Z
        # At phi=pi/2: u_r = (1, 0) -> +X
        sr = math.sin(phi)
        cr = math.cos(phi)
        # Inner floor radius = r_curve, outer top of cheeks = r_outer,
        # back/bottom spine = max(0.5, r_curve - 3.5)
        r_back = max(1.0, r_curve - 3.5)

        def pt(r, y):
            return (x_start + r * sr, y, z_arc_c + r * cr)

        # 8 points CCW in (y, r) looking along +phi:
        return [
            pt(r_back, -half_w),       # 0: back-left
            pt(r_back, half_w),        # 1: back-right
            pt(r_outer, half_w),       # 2: top-right outer
            pt(r_outer, groove_half),  # 3: top-right groove lip
            pt(r_curve, groove_half),  # 4: groove floor right
            pt(r_curve, -groove_half), # 5: groove floor left
            pt(r_outer, -groove_half), # 6: top-left groove lip
            pt(r_outer, -half_w),      # 7: top-left outer
        ]

    rings = [u_ring((math.pi / 2.0) * i / n_arc) for i in range(n_arc + 1)]
    n_pts = 8
    for k in range(n_arc):
        r0 = rings[k]
        r1 = rings[k + 1]
        for i in range(n_pts):
            j = (i + 1) % n_pts
            add_quad(tris, r0[i], r1[i], r1[j], r0[j])

    # Cap start (phi=0, facing -X)
    s = rings[0]
    add_quad(tris, s[0], s[1], s[4], s[5])  # spine below groove
    add_quad(tris, s[0], s[5], s[6], s[7])  # left cheek
    add_quad(tris, s[4], s[1], s[2], s[3])  # right cheek

    # Cap end (phi=pi/2, facing -Z)
    e = rings[-1]
    add_quad(tris, e[0], e[5], e[4], e[1])  # spine
    add_quad(tris, e[0], e[7], e[6], e[5])  # left cheek
    add_quad(tris, e[4], e[3], e[2], e[1])  # right cheek


def generate_anchor(socket_diam_mm, output_path):
    tris = []

    half_w = 6.0          # main body width = 12 mm
    z_min = 0.0
    z_max = 12.0
    z_center = 6.5        # pipe centerline Z
    r_socket = socket_diam_mm / 2.0
    r_chamfer = r_socket + 0.6
    r_wire = 0.8          # 1.6 mm wire pass-through bore (stops pipe!)

    # 1. Rear chamfered lead-in (X = 0 .. 1.2 mm)
    build_annular_section(
        tris, 0.0, 1.2, r_chamfer, r_socket,
        half_w, z_min, z_max, z_center, n_seg=48, cap_start=True, cap_end=False
    )

    # 2. Main push-in tube socket (X = 1.2 .. 14.0 mm)
    build_annular_section(
        tris, 1.2, 14.0, r_socket, r_socket,
        half_w, z_min, z_max, z_center, n_seg=48, cap_start=False, cap_end=True
    )

    # 3. Internal stop collar / wire pass-through (X = 14.0 .. 16.5 mm)
    build_annular_section(
        tris, 14.0, 16.5, r_wire, r_wire,
        half_w, z_min, z_max, z_center, n_seg=48, cap_start=True, cap_end=True
    )

    # 4. Flat mounting wings on left & right at Z = 0 .. 3.0 mm (X = 0 .. 16.5 mm)
    # Gives an 18 mm wide flat bottom pad for 3M VHB tape / glue on the top edge
    build_box(tris, 0.0, 16.5, -10.0, -half_w, 0.0, 3.0)
    build_box(tris, 0.0, 16.5, half_w, 10.0, 0.0, 3.0)

    # 5. Smooth 90-deg curved sliding fairlead tip at X = 16.5 mm (R = 8.0 mm)
    build_curved_sliding_tip(
        tris,
        x_start=16.5,
        half_w=half_w,
        z_base=z_min,
        z_center=z_center,
        groove_w=2.4,
        r_curve=8.0,
        n_arc=28,
    )

    write_binary_stl(output_path, tris)
    print(f"Generated {output_path} ({len(tris)} triangles)")


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate_anchor(
        socket_diam_mm=2.20,
        output_path=os.path.join(base_dir, "stl", "rear_pipe_anchor_2mm_od.stl"),
    )
    generate_anchor(
        socket_diam_mm=4.20,
        output_path=os.path.join(base_dir, "stl", "rear_pipe_anchor_4mm_od.stl"),
    )
