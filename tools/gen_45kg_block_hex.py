#!/usr/bin/env python3
"""
Pure-Hex8 (3D O-Grid) 45 kg Dynamic Drop Block Generator (GB/T 5143-2026 Cl. 4.4.2.2)
====================================================================================
Generates a watertight, 100% pure 8-node hexahedral (/BRICK) Radioss Starter mesh
for the standard 300 x 300 x 300 mm, 45.0 kg drop block with exact R = 10.0 mm
fillets on ALL 12 edges and ALL 8 spherical corners.

Topology:
  7-block conformal 3D O-Grid (inner cube + 6 radial outer face shells).
  - Zero degenerate corner elements (3-valence Y-split at all 8 spherical corners).
  - Exact 4-segment circular arcs (22.5 deg/segment) along every 90 deg R10 fillet.
  - Exact finite-element volume computed via 2x2x2 Gauss quadrature; material density
    RHO = 45.0 / V_mesh so Radioss /RBODY computes 45.000 kg mass and exact 3D
    rotational inertia automatically (no manual Mass / J_XX / J_YY / J_ZZ needed!).

Unit system: kg - mm - ms (Radioss /VERS/2022, compatible with Radioss 2022-2026).

Usage:
  # 1) Single reusable standard block (bottom at Z=0, center at X=0, Y=0, Z=150):
  python tools/gen_45kg_block_hex.py --mode single \
      --out templates/06_impactors/block_45kg_hex8_r10_std.rad

  # 2) Full 10-drop GB/T 5143-2026 array (with loads + RBODYs):
  python tools/gen_45kg_block_hex.py --mode ten-drop \
      --sip 0.0 1000.0 1050.0 --z-bottom 2050.0 --fwd +Y \
      --out projects/ohg_case/include/03_10drop_blocks_hex8.rad
"""

import argparse
import math
import os
import sys
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# 1. Exact 3D O-Grid Pure-Hex8 Geometry Builder (300x300x300 mm, R=10 mm)
# ---------------------------------------------------------------------------

def _clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def project_to_rounded_cube(u: float, v: float, w: float, half_size: float = 150.0, radius: float = 10.0) -> Tuple[float, float, float]:
    """Project a point (u, v, w) on the boundary of [-H, +H]^3 onto the exact
    rounded cube of half-size H and edge/corner fillet radius R."""
    c = half_size - radius
    cx = _clamp(u, -c, c)
    cy = _clamp(v, -c, c)
    cz = _clamp(w, -c, c)
    dx, dy, dz = u - cx, v - cy, w - cz
    norm = math.sqrt(dx * dx + dy * dy + dz * dz)
    if norm < 1e-12:
        return (u, v, w)
    scale = radius / norm
    return (cx + dx * scale, cy + dy * scale, cz + dz * scale)


def build_knot_vectors(half_size: float = 150.0, radius: float = 10.0, core_half: float = 102.0):
    """Build matching 1D knot vectors (N=10 intervals -> 11 nodes) for:
      - outer cube [-H, +H]: 2 equal-angle 22.5 deg fillet strips each end + 6 graded flat strips
      - inner core [-a, +a]: smoothly graded to maintain high scaled Jacobian everywhere
    """
    c = half_size - radius
    # Exact 22.5 deg knot on the unprojected outer cube: tan(22.5 deg) = sqrt(2) - 1
    r_mid = c + radius * (math.sqrt(2.0) - 1.0)
    # Graded flat interior: 6 intervals from -140 to +140 (strips: 22, 54, 64, 64, 54, 22 mm)
    # Smooth transition from 3.9 mm fillet chord -> 22 mm -> 54 mm -> 64 mm
    outer_knots = [
        -half_size, -r_mid, -c,
        -118.0 * (c / 140.0), -64.0 * (c / 140.0), 0.0,
        +64.0 * (c / 140.0), +118.0 * (c / 140.0),
        +c, +r_mid, +half_size,
    ]
    # Inner core knots (mildly graded toward boundary so radial lines stay nearly orthogonal)
    # Ratios in [-1, 1]
    inner_ratios = [-1.0, -0.84, -0.68, -0.48, -0.24, 0.0, 0.24, 0.48, 0.68, 0.84, 1.0]
    inner_knots = [r * core_half for r in inner_ratios]
    return inner_knots, outer_knots


def _hex_corner_jacobian(pts: List[Tuple[float, float, float]]) -> Tuple[float, float]:
    """Compute (min_det_J, min_scaled_J) across the 8 corners of an 8-node hex."""
    # Standard FEA hex corner neighbor triples (e1, e2, e3) oriented right-handedly:
    # Bottom (0,1,2,3) CCW from top; Top (4,5,6,7) directly above (0,1,2,3).
    corner_triples = [
        (0, 1, 3, 4),
        (1, 2, 0, 5),
        (2, 3, 1, 6),
        (3, 0, 2, 7),
        (4, 7, 5, 0),
        (5, 4, 6, 1),
        (6, 5, 7, 2),
        (7, 6, 4, 3),
    ]
    min_det = float("inf")
    min_sj = float("inf")
    for c, a, b, d in corner_triples:
        p0 = pts[c]
        v1 = (pts[a][0] - p0[0], pts[a][1] - p0[1], pts[a][2] - p0[2])
        v2 = (pts[b][0] - p0[0], pts[b][1] - p0[1], pts[b][2] - p0[2])
        v3 = (pts[d][0] - p0[0], pts[d][1] - p0[1], pts[d][2] - p0[2])
        # det([v1, v2, v3]) = v1 . (v2 x v3)
        cx = v2[1] * v3[2] - v2[2] * v3[1]
        cy = v2[2] * v3[0] - v2[0] * v3[2]
        cz = v2[0] * v3[1] - v2[1] * v3[0]
        det = v1[0] * cx + v1[1] * cy + v1[2] * cz
        l1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2 + v1[2] ** 2)
        l2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2 + v2[2] ** 2)
        l3 = math.sqrt(v3[0] ** 2 + v3[1] ** 2 + v3[2] ** 2)
        denom = l1 * l2 * l3
        sj = det / denom if denom > 1e-18 else -1.0
        if det < min_det:
            min_det = det
        if sj < min_sj:
            min_sj = sj
    return min_det, min_sj


def _hex_volume_and_inertia(pts: List[Tuple[float, float, float]]) -> Tuple[float, float, float, float, float, float, float, float]:
    """Compute both 1-point centroid volume (exact Radioss Isolid=24 lumped mass volume)
    and 2x2x2 Gauss volume + unit-density second moments of a trilinear Hex8 element."""
    gp = (-1.0 / math.sqrt(3.0), 1.0 / math.sqrt(3.0))
    # Node natural coordinates for Radioss /BRICK (n1..n8)
    xi_n = (-1, +1, +1, -1, -1, +1, +1, -1)
    et_n = (-1, -1, +1, +1, -1, -1, +1, +1)
    zt_n = (-1, -1, -1, -1, +1, +1, +1, +1)

    # 1-point centroid volume: V_1pt = 8 * detJ(0, 0, 0) (matches Radioss Isolid=24!)
    dxdxi0 = dxdeta0 = dxdzt0 = 0.0
    dydxi0 = dydeta0 = dydzt0 = 0.0
    dzdxi0 = dzdeta0 = dzdzt0 = 0.0
    for k in range(8):
        sx, sy, sz = xi_n[k], et_n[k], zt_n[k]
        px, py, pz = pts[k]
        dxdxi0 += 0.125 * sx * px
        dxdeta0 += 0.125 * sy * px
        dxdzt0 += 0.125 * sz * px
        dydxi0 += 0.125 * sx * py
        dydeta0 += 0.125 * sy * py
        dydzt0 += 0.125 * sz * py
        dzdxi0 += 0.125 * sx * pz
        dzdeta0 += 0.125 * sy * pz
        dzdzt0 += 0.125 * sz * pz
    vol_1pt = 8.0 * (
        dxdxi0 * (dydeta0 * dzdzt0 - dydzt0 * dzdeta0)
        - dxdeta0 * (dydxi0 * dzdzt0 - dydzt0 * dzdxi0)
        + dxdzt0 * (dydxi0 * dzdeta0 - dydeta0 * dzdxi0)
    )

    vol = 0.0
    mx = my = mz = 0.0
    ixx_int = iyy_int = izz_int = 0.0

    for xi in gp:
        for et in gp:
            for zt in gp:
                x = y = z = 0.0
                dxdxi = dxdeta = dxdzt = 0.0
                dydxi = dydeta = dydzt = 0.0
                dzdxi = dzdeta = dzdzt = 0.0
                for k in range(8):
                    sx, sy, sz = xi_n[k], et_n[k], zt_n[k]
                    N = 0.125 * (1.0 + sx * xi) * (1.0 + sy * et) * (1.0 + sz * zt)
                    dN_dxi = 0.125 * sx * (1.0 + sy * et) * (1.0 + sz * zt)
                    dN_det = 0.125 * (1.0 + sx * xi) * sy * (1.0 + sz * zt)
                    dN_dzt = 0.125 * (1.0 + sx * xi) * (1.0 + sy * et) * sz
                    px, py, pz = pts[k]
                    x += N * px
                    y += N * py
                    z += N * pz
                    dxdxi += dN_dxi * px
                    dxdeta += dN_det * px
                    dxdzt += dN_dzt * px
                    dydxi += dN_dxi * py
                    dydeta += dN_det * py
                    dydzt += dN_dzt * py
                    dzdxi += dN_dxi * pz
                    dzdeta += dN_det * pz
                    dzdzt += dN_dzt * pz
                detJ = (
                    dxdxi * (dydeta * dzdzt - dydzt * dzdeta)
                    - dxdeta * (dydxi * dzdzt - dydzt * dzdxi)
                    + dxdzt * (dydxi * dzdeta - dydeta * dzdxi)
                )
                vol += detJ
                mx += detJ * x
                my += detJ * y
                mz += detJ * z
                ixx_int += detJ * (y * y + z * z)
                iyy_int += detJ * (x * x + z * z)
                izz_int += detJ * (x * x + y * y)
    return vol_1pt, vol, mx, my, mz, ixx_int, iyy_int, izz_int


def build_rounded_cube_hex8(
    half_size: float = 150.0,
    radius: float = 10.0,
    core_half: float = 102.0,
    rad_fracs: Tuple[float, ...] = (0.0, 0.50, 0.82, 1.0),
):
    """Build a centered (at 0,0,0) conformal 7-block O-Grid Hex8 mesh of a
    rounded cube [-H, +H]^3 with fillet radius R on all 12 edges & 8 corners.

    Returns:
      nodes: List[(x, y, z)] (0-indexed)
      hexes: List[(n0, n1, n2, n3, n4, n5, n6, n7)] (0-indexed, guaranteed positive detJ)
      stats: dict with quality, watertightness, volume, inertia metrics
    """
    inner_knots, outer_knots = build_knot_vectors(half_size, radius, core_half)
    n_pts = len(inner_knots)
    n_seg = n_pts - 1
    n_rad = len(rad_fracs) - 1

    # Node deduplication table keyed by quantized coordinates (0.001 mm tolerance -> exact sharing)
    node_map: Dict[Tuple[int, int, int], int] = {}
    nodes: List[Tuple[float, float, float]] = []

    def get_node(x: float, y: float, z: float) -> int:
        key = (int(round(x * 1000.0)), int(round(y * 1000.0)), int(round(z * 1000.0)))
        idx = node_map.get(key)
        if idx is None:
            idx = len(nodes)
            nodes.append((x, y, z))
            node_map[key] = idx
        return idx

    hexes: List[Tuple[int, int, int, int, int, int, int, int]] = []

    def add_hex(conn: Tuple[int, int, int, int, int, int, int, int]):
        pts = [nodes[i] for i in conn]
        min_det, _ = _hex_corner_jacobian(pts)
        if min_det < 0.0:
            # Flip bottom/top face orientation (swap n1<->n3 and n5<->n7)
            conn = (conn[0], conn[3], conn[2], conn[1], conn[4], conn[7], conn[6], conn[5])
        hexes.append(conn)

    # --- Block 0: Inner Cartesian Core [-core_half, +core_half]^3 ---
    core_grid = [
        [[get_node(inner_knots[i], inner_knots[j], inner_knots[k]) for k in range(n_pts)] for j in range(n_pts)]
        for i in range(n_pts)
    ]
    for i in range(n_seg):
        for j in range(n_seg):
            for k in range(n_seg):
                add_hex((
                    core_grid[i][j][k],
                    core_grid[i + 1][j][k],
                    core_grid[i + 1][j + 1][k],
                    core_grid[i][j + 1][k],
                    core_grid[i][j][k + 1],
                    core_grid[i + 1][j][k + 1],
                    core_grid[i + 1][j + 1][k + 1],
                    core_grid[i][j + 1][k + 1],
                ))

    # --- Blocks 1..6: Six radial O-Grid shells (+X, -X, +Y, -Y, +Z, -Z) ---
    # Each face maps (a_idx, b_idx, r_idx) -> 3D coordinates interpolating linearly
    # from the inner core face to the exact rounded-cube outer boundary!
    # Because adjacent faces evaluate the EXACT same inner & outer edge coordinates
    # at shared indices and use the exact same rad_fracs, all 12 diagonal seam sheets
    # match node-for-node with zero gaps!
    face_defs = [
        # (axis, sign): axis in (0=X, 1=Y, 2=Z)
        (0, +1.0), (0, -1.0),
        (1, +1.0), (1, -1.0),
        (2, +1.0), (2, -1.0),
    ]

    for axis, sgn in face_defs:
        shell_grid = [[[0 for _ in range(len(rad_fracs))] for _ in range(n_pts)] for _ in range(n_pts)]
        for ia in range(n_pts):
            for ib in range(n_pts):
                if axis == 0:
                    pin = (sgn * core_half, inner_knots[ia], inner_knots[ib])
                    pbox = (sgn * half_size, outer_knots[ia], outer_knots[ib])
                elif axis == 1:
                    pin = (inner_knots[ia], sgn * core_half, inner_knots[ib])
                    pbox = (outer_knots[ia], sgn * half_size, outer_knots[ib])
                else:
                    pin = (inner_knots[ia], inner_knots[ib], sgn * core_half)
                    pbox = (outer_knots[ia], outer_knots[ib], sgn * half_size)
                pout = project_to_rounded_cube(pbox[0], pbox[1], pbox[2], half_size, radius)
                for ir, t in enumerate(rad_fracs):
                    x = pin[0] + t * (pout[0] - pin[0])
                    y = pin[1] + t * (pout[1] - pin[1])
                    z = pin[2] + t * (pout[2] - pin[2])
                    shell_grid[ia][ib][ir] = get_node(x, y, z)

        for ia in range(n_seg):
            for ib in range(n_seg):
                for ir in range(n_rad):
                    add_hex((
                        shell_grid[ia][ib][ir],
                        shell_grid[ia + 1][ib][ir],
                        shell_grid[ia + 1][ib + 1][ir],
                        shell_grid[ia][ib + 1][ir],
                        shell_grid[ia][ib][ir + 1],
                        shell_grid[ia + 1][ib][ir + 1],
                        shell_grid[ia + 1][ib + 1][ir + 1],
                        shell_grid[ia][ib + 1][ir + 1],
                    ))

    # --- Rigorous Mesh Quality, Watertightness & Exact Volume/Inertia Audit ---
    min_det_all = float("inf")
    min_sj_all = float("inf")
    total_vol_1pt = 0.0
    total_vol = 0.0
    total_ixx = total_iyy = total_izz = 0.0
    face_counts: Dict[Tuple[int, int, int, int], int] = {}
    local_faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (0, 4, 7, 3),
    ]

    for conn in hexes:
        pts = [nodes[i] for i in conn]
        md, msj = _hex_corner_jacobian(pts)
        if md < min_det_all:
            min_det_all = md
        if msj < min_sj_all:
            min_sj_all = msj
        v1, v, _, _, _, ixx, iyy, izz = _hex_volume_and_inertia(pts)
        total_vol_1pt += v1
        total_vol += v
        total_ixx += ixx
        total_iyy += iyy
        total_izz += izz
        for lf in local_faces:
            fkey = tuple(sorted((conn[lf[0]], conn[lf[1]], conn[lf[2]], conn[lf[3]])))
            face_counts[fkey] = face_counts.get(fkey, 0) + 1

    ext_faces = sum(1 for c in face_counts.values() if c == 1)
    int_faces = sum(1 for c in face_counts.values() if c == 2)
    bad_faces = sum(1 for c in face_counts.values() if c not in (1, 2))
    expected_ext = 6 * n_seg * n_seg

    if min_det_all <= 0.0 or bad_faces != 0 or ext_faces != expected_ext:
        raise RuntimeError(
            f"Mesh integrity check FAILED: min_det={min_det_all}, min_sj={min_sj_all}, "
            f"ext_faces={ext_faces} (expected {expected_ext}), bad_faces={bad_faces}"
        )

    stats = {
        "n_nodes": len(nodes),
        "n_hexes": len(hexes),
        "min_det_J": min_det_all,
        "min_scaled_J": min_sj_all,
        "ext_faces": ext_faces,
        "int_faces": int_faces,
        "volume_1pt_mm3": total_vol_1pt,
        "volume_mm3": total_vol,
        "unit_Ixx_mm5": total_ixx,
        "unit_Iyy_mm5": total_iyy,
        "unit_Izz_mm5": total_izz,
    }
    return nodes, hexes, stats


# ---------------------------------------------------------------------------
# 2. Radioss Fixed-Column Formatter (kg - mm - ms, /VERS/2022)
# ---------------------------------------------------------------------------

def _fmt_i(v: int) -> str:
    return f"{v:10d}"


def _fmt_f(v: float) -> str:
    return f"{v:20.6f}"


def _fmt_e(v: float) -> str:
    return f"{v:20.6E}"


def compute_gb5143_10drop_centers(
    sip_x: float,
    sip_y: float,
    z_bottom: float,
    fwd: str = "+Y",
    radius: float = 300.0,
    half_size: float = 150.0,
) -> List[Tuple[str, float, float, float]]:
    """Compute the 10 GB/T 5143-2026 Cl. 4.4.2.3 block center coordinates (cx, cy, cz):
      - Drop 1: directly above SIP
      - Drops 2..10: R=300 mm circle, Drop 2 on vehicle forward axis, then 40 deg
        clockwise viewed from top (+Z looking down onto XY plane).
    """
    fwd_map = {
        "+Y": (0.0, +1.0), "POSY": (0.0, +1.0), "PY": (0.0, +1.0),
        "-Y": (0.0, -1.0), "NEGY": (0.0, -1.0), "NY": (0.0, -1.0),
        "+X": (+1.0, 0.0), "POSX": (+1.0, 0.0), "PX": (+1.0, 0.0),
        "-X": (-1.0, 0.0), "NEGX": (-1.0, 0.0), "NX": (-1.0, 0.0),
    }
    key = fwd.strip().upper()
    if key not in fwd_map:
        raise ValueError(f"Unsupported --fwd '{fwd}'. Use +Y, -Y, +X, -X (or posY/negY/posX/negX).")
    ux, uy = fwd_map[key]
    base_ang = math.atan2(uy, ux)
    cz = z_bottom + half_size

    centers: List[Tuple[str, float, float, float]] = [
        ("Drop01_45kg_SIP_Center", sip_x, sip_y, cz)
    ]
    for k in range(9):
        deg = k * 40
        # Top-down (+Z) clockwise = decreasing polar angle in right-handed XY plane
        ang = base_ang - math.radians(deg)
        cx = sip_x + radius * math.cos(ang)
        cy = sip_y + radius * math.sin(ang)
        tag = "Fwd" if k == 0 else f"CW{deg:03d}"
        centers.append((f"Drop{k + 2:02d}_45kg_{tag}", cx, cy, cz))
    return centers


def write_radioss_deck(
    out_path: str,
    centers: List[Tuple[str, float, float, float]],
    nodes: List[Tuple[float, float, float]],
    hexes: List[Tuple[int, int, int, int, int, int, int, int]],
    stats: dict,
    mass_kg: float = 45.0,
    half_size: float = 150.0,
    radius: float = 10.0,
    include_header: bool = True,
    include_loads: bool = False,
    runname: str = "Block45kg_Hex8_R10",
    base_node_id: int = 900001,
    base_elem_id: int = 900001,
    base_part_id: int = 901,
    mat_id: int = 901,
    prop_id: int = 901,
):
    """Write a Radioss Starter deck (.rad or .inc) containing 1 or 10 pure-Hex8 blocks."""
    vol_mm3 = stats["volume_1pt_mm3"]
    rho = mass_kg / vol_mm3  # kg/mm^3 -> exact 45.000 kg mass in Radioss Isolid=24!
    ixx_kgmm2 = rho * stats["unit_Ixx_mm5"]
    iyy_kgmm2 = rho * stats["unit_Iyy_mm5"]
    izz_kgmm2 = rho * stats["unit_Izz_mm5"]

    lines: List[str] = []
    lines.append("#RADIOSS STARTER")
    lines.append("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
    lines.append(f"## Standard 45 kg Dynamic Drop Block (GB/T 5143-2026 Cl. 4.4.2.2) — Pure Hex8 3D O-Grid")
    lines.append(f"## Cube: {2*half_size:.0f}x{2*half_size:.0f}x{2*half_size:.0f} mm, ALL 12 edges + 8 corners R = {radius:.1f} mm (4-seg circular arc)")
    lines.append(f"## Per block: {stats['n_nodes']} nodes, {stats['n_hexes']} BRICKs, min Scaled Jacobian = {stats['min_scaled_J']:.4f}")
    lines.append(f"## Exact FE Volume = {vol_mm3:.1f} mm^3 | RHO = {rho:.6E} kg/mm^3 -> Mass = {mass_kg:.3f} kg")
    lines.append(f"## Auto-computed 3D Rotational Inertia: Ixx = Iyy = Izz = {ixx_kgmm2:.4E} kg*mm^2 (no manual Mass/J needed!)")
    lines.append("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")

    if include_header:
        lines.append("/BEGIN")
        lines.append(runname)
        lines.append("      2022         0")
        lines.append("kg                  mm                  ms                  ")
        lines.append("kg                  mm                  ms                  ")

    # Shared Material (Wood impactor E = 12 GPa, exact mass-calibrated RHO) & Solid Property
    lines.append(f"/MAT/ELAST/{mat_id}")
    lines.append(f"Wood_45kg_DropBlock_R{radius:.0f}")
    lines.append("#              RHO_I")
    lines.append(_fmt_e(rho))
    lines.append("#                  E                  nu")
    lines.append(_fmt_f(12.0) + _fmt_f(0.30))
    lines.append(f"/PROP/SOLID/{prop_id}")
    lines.append("Prop_Solid_45kg_DropBlock")
    lines.append("#   Isolid    Ismstr               Icpre  Itetra10    Inpts   Itetra4    Iframe                  dn")
    lines.append("        24         4                                                                                ")
    lines.append("#               qa                qb                 h")
    lines.append("                                                            ")
    lines.append("#  deltaT_min")
    lines.append("                    ")

    # Emit Nodes (all blocks + master nodes)
    lines.append("/NODE")
    lines.append("#  node_ID                  Xc                  Yc                  Zc")

    block_meta = []
    cur_nid = base_node_id
    cur_eid = base_elem_id
    for idx, (bname, cx, cy, cz) in enumerate(centers):
        pid = base_part_id + idx
        rbody_id = base_part_id + idx
        grnod_part_id = base_part_id + idx
        grnod_master_id = base_part_id + 100 + idx
        surf_id = base_part_id + idx

        first_nid = cur_nid
        for (lx, ly, lz) in nodes:
            lines.append(_fmt_i(cur_nid) + _fmt_f(cx + lx) + _fmt_f(cy + ly) + _fmt_f(cz + lz))
            cur_nid += 1

        # Master node placed at exact CoG (cx, cy, cz)
        master_nid = cur_nid
        lines.append(_fmt_i(master_nid) + _fmt_f(cx) + _fmt_f(cy) + _fmt_f(cz))
        cur_nid += 1

        block_meta.append({
            "idx": idx,
            "name": bname,
            "pid": pid,
            "rbody_id": rbody_id,
            "grnod_part_id": grnod_part_id,
            "grnod_master_id": grnod_master_id,
            "surf_id": surf_id,
            "first_nid": first_nid,
            "master_nid": master_nid,
            "first_eid": cur_eid,
            "cx": cx, "cy": cy, "cz": cz,
        })
        cur_eid += len(hexes)

    # Emit PART, BRICK, GRNOD, SURF, RBODY for each block
    for m in block_meta:
        pid = m["pid"]
        lines.append(f"/PART/{pid}")
        lines.append(m["name"])
        lines.append("#  prop_ID    mat_ID subset_ID")
        lines.append(_fmt_i(prop_id) + _fmt_i(mat_id))

        lines.append(f"/BRICK/{pid}")
        lines.append("# brick_ID  node_ID1  node_ID2  node_ID3  node_ID4  node_ID5  node_ID6  node_ID7  node_ID8")
        eid = m["first_eid"]
        n0 = m["first_nid"]
        for conn in hexes:
            row = _fmt_i(eid) + "".join(_fmt_i(n0 + c) for c in conn)
            lines.append(row)
            eid += 1

        # Node group of block PART for /RBODY
        lines.append(f"/GRNOD/PART/{m['grnod_part_id']}")
        lines.append(f"Grnod_{m['name']}")
        lines.append(_fmt_i(pid))

        # Single-node group of Master Node (for /INIVEL, /IMPVEL, /TH)
        lines.append(f"/GRNOD/NODE/{m['grnod_master_id']}")
        lines.append(f"Master_{m['name']}")
        lines.append(_fmt_i(m["master_nid"]))

        # Exterior contact surface of solid block (directly usable as master in /INTER/TYPE7!)
        lines.append(f"/SURF/PART/EXT/{m['surf_id']}")
        lines.append(f"Surf_{m['name']}")
        lines.append(_fmt_i(pid))

        # Rigid body: Mass & J left blank -> Radioss auto-computes exact 45.000 kg & 3D inertia!
        lines.append(f"/RBODY/{m['rbody_id']}")
        lines.append(f"RBODY_{m['name']}")
        lines.append("#  node_ID   sens_ID   Skew_ID    Ispher                Mass   grnd_ID     Ikrem      ICoG   surf_ID")
        lines.append(
            f"{m['master_nid']:10d}"
            f"{'':10s}{'':10s}{'':10s}{'':20s}"
            f"{m['grnod_part_id']:10d}"
            f"{'':10s}{1:10d}"
        )
        lines.append("#               J_XX                J_YY                J_ZZ")
        lines.append("")
        lines.append("#               J_XY                J_YZ                J_XZ")
        lines.append("")
        lines.append("#  Ioptoff   Iexpams     Ifail")
        lines.append("")

    # Optional 10-drop loads (Gravity + Drop 1 INIVEL + Drops 2..10 zero-fake-push IMPVEL)
    if include_loads and len(block_meta) == 10:
        lines.append("#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|")
        lines.append("## 10-Drop Ballistic Loads (v0 = -5.4249 mm/ms for 1.50 m free fall = 662.18 J/drop)")
        lines.append("## Zero-fake-push: 10 mm initial gap, Tstart=0.0 freeze, Tstop=100*(k-1)+0.5 ms release BEFORE contact!")
        lines.append("/FUNCT/901")
        lines.append("Gravity_kg_mm_ms")
        lines.append("#                  X                   Y")
        lines.append(_fmt_f(0.0) + _fmt_f(0.00981))
        lines.append(_fmt_f(1100.0) + _fmt_f(0.00981))
        lines.append("/GRAV/901")
        lines.append("Global_Gravity_MinusZ")
        lines.append("#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                      Ascale_x            Fscale_Y")
        lines.append(f"{901:10d}{'Z':>10s}{0:10d}{0:10d}{0:10d}{'':10s}{1.0:20.6f}{-1.0:20.6f}")

        # Drop 1: initial velocity at t=0
        m0 = block_meta[0]
        lines.append("/INIVEL/TRA/901")
        lines.append("Drop01_IniVel_5p4249")
        lines.append("#                 Vx                  Vy                  Vz   Gnod_id   Skew_id")
        lines.append(_fmt_f(0.0) + _fmt_f(0.0) + _fmt_f(-5.4249) + _fmt_i(m0["grnod_master_id"]) + _fmt_i(0))

        # Drops 2..10: hold Vz=0 until 100*(k-1)-0.1 ms, ramp to -5.4249 mm/ms, release at +0.5 ms
        for k in range(1, 10):
            mk = block_meta[k]
            t0 = 100.0 * k
            fid = 910 + k + 1
            lines.append(f"/FUNCT/{fid}")
            lines.append(f"Drop{k + 1:02d}_HoldFreeze_Then_Launch")
            lines.append("#                  X                   Y")
            lines.append(_fmt_f(0.0) + _fmt_f(0.0))
            lines.append(_fmt_f(t0 - 0.1) + _fmt_f(0.0))
            lines.append(_fmt_f(t0) + _fmt_f(5.4249))
            lines.append(_fmt_f(t0 + 0.5) + _fmt_f(5.4249))
            lines.append(f"/IMPVEL/{900 + k + 1}")
            lines.append(f"Drop{k + 1:02d}_ImpVel_ReleaseBeforeHit")
            lines.append("#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID     frame_ID     Icoor")
            lines.append(f"{fid:10d}{'Z':>10s}{0:10d}{0:10d}{mk['grnod_master_id']:10d}{0:10d}{0:10d}")
            lines.append("#           Ascale_x            Fscale_Y              Tstart               Tstop")
            lines.append(_fmt_f(1.0) + _fmt_f(-1.0) + _fmt_f(0.0) + _fmt_f(t0 + 0.5))

        # Time history for all 10 RBODYs
        lines.append("/TH/RBODY/901")
        lines.append("TH_10Drop_45kg_Blocks")
        lines.append("#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10")
        lines.append("DEF       ")
        lines.append("#  Obj_ID1   Obj_ID2   Obj_ID3   Obj_ID4   Obj_ID5   Obj_ID6   Obj_ID7   Obj_ID8   Obj_ID9  Obj_ID10")
        lines.append("".join(_fmt_i(m["rbody_id"]) for m in block_meta))

    if include_header:
        lines.append("/END")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    return {
        "out_path": out_path,
        "n_blocks": len(centers),
        "total_nodes": len(centers) * (stats["n_nodes"] + 1),
        "total_hexes": len(centers) * stats["n_hexes"],
        "rho": rho,
        "mass_kg": mass_kg,
        "Ixx_kgmm2": ixx_kgmm2,
        "Iyy_kgmm2": iyy_kgmm2,
        "Izz_kgmm2": izz_kgmm2,
        "centers": centers,
        "stats": stats,
    }


def main():
    ap = argparse.ArgumentParser(description="Generate Pure-Hex8 R10 45 kg Drop Block(s) for Radioss (GB/T 5143-2026).")
    ap.add_argument("--mode", choices=["single", "ten-drop"], default="single",
                    help="'single' = 1 reusable block at origin (Z_bot=0); 'ten-drop' = 10 GB/T 5143 blocks.")
    ap.add_argument("--out", required=True, help="Output Radioss .rad or .inc file path.")
    ap.add_argument("--no-header", action="store_true", help="Omit /BEGIN and /END (for direct #include .inc file).")
    ap.add_argument("--include-loads", action="store_true", help="Include 10-drop /GRAV, /INIVEL, /IMPVEL, /TH/RBODY (ten-drop mode).")
    ap.add_argument("--sip", nargs=3, type=float, default=[0.0, 1000.0, 1050.0], metavar=("X", "Y", "Z"),
                    help="SIP coordinates in mm (default example: 0.0 1000.0 1050.0).")
    ap.add_argument("--z-bottom", type=float, default=2050.0,
                    help="Bottom face Z coordinate in mm for ten-drop mode (Roof Top Z + 10 mm).")
    ap.add_argument("--fwd", default="+Y",
                    choices=["+Y", "-Y", "+X", "-X", "posY", "negY", "posX", "negX"],
                    help="Vehicle forward direction in XY plane (pass --fwd=-Y or --fwd negY for minus).")
    ap.add_argument("--mass", type=float, default=45.0, help="Target mass per block in kg (default: 45.0).")
    ap.add_argument("--size", type=float, default=300.0, help="Cube edge length in mm (default: 300.0).")
    ap.add_argument("--fillet", type=float, default=10.0, help="Edge & corner fillet radius in mm (default: 10.0).")
    ap.add_argument("--base-id", type=int, default=900001, help="Starting Node/Element ID (default: 900001).")
    ap.add_argument("--part-id", type=int, default=901, help="Starting Part/RBODY/Set ID (default: 901).")
    args = ap.parse_args()

    half_size = 0.5 * args.size
    nodes, hexes, stats = build_rounded_cube_hex8(
        half_size=half_size,
        radius=args.fillet,
        core_half=half_size * 0.68,
    )

    if args.mode == "single":
        centers = [("Block_45kg_Hex8_R10", 0.0, 0.0, half_size)]
        runname = "Block45kg_Hex8_R10_Std"
    else:
        centers = compute_gb5143_10drop_centers(
            sip_x=args.sip[0],
            sip_y=args.sip[1],
            z_bottom=args.z_bottom,
            fwd=args.fwd,
            radius=300.0,
            half_size=half_size,
        )
        runname = "OHG_10Drop_45kg_Hex8_R10"

    res = write_radioss_deck(
        out_path=args.out,
        centers=centers,
        nodes=nodes,
        hexes=hexes,
        stats=stats,
        mass_kg=args.mass,
        half_size=half_size,
        radius=args.fillet,
        include_header=not args.no_header,
        include_loads=args.include_loads,
        runname=runname,
        base_node_id=args.base_id,
        base_elem_id=args.base_id,
        base_part_id=args.part_id,
        mat_id=args.part_id,
        prop_id=args.part_id,
    )

    print("=== Pure-Hex8 R10 45 kg Block Generated ===")
    print(f"Output        : {res['out_path']}")
    print(f"Blocks        : {res['n_blocks']}  (Total Nodes: {res['total_nodes']}, Total Hex8: {res['total_hexes']})")
    print(f"Per-block mesh: {stats['n_nodes']} nodes, {stats['n_hexes']} BRICKs, {stats['ext_faces']} ext quads (watertight)")
    print(f"Quality       : min det(J) = {stats['min_det_J']:.4f}, min Scaled Jacobian = {stats['min_scaled_J']:.4f}")
    print(f"Exact Volume  : {stats['volume_mm3']:.2f} mm^3  (Analytical R10 cube = 26,924,082.57 mm^3)")
    print(f"Density RHO   : {res['rho']:.6E} kg/mm^3 -> Exact Mass = {res['mass_kg']:.3f} kg")
    print(f"3D Inertia    : Ixx = {res['Ixx_kgmm2']:.4E}, Iyy = {res['Iyy_kgmm2']:.4E}, Izz = {res['Izz_kgmm2']:.4E} kg*mm^2")
    if args.mode == "ten-drop":
        print("Drop Centers (cx, cy, cz_center | z_bottom = %.1f mm):" % args.z_bottom)
        for name, cx, cy, cz in centers:
            print(f"  {name:24s}: ({cx:8.2f}, {cy:8.2f}, {cz:8.2f})")


if __name__ == "__main__":
    main()
