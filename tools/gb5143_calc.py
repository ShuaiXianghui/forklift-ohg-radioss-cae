#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GB/T 5143-2026 (ISO 6055:2023) Forklift Overhead Guard Load & Criteria Calculator.

Computes exact Table 1 heavy impact energy/drop height/initial velocity,
Cl. 4.4.2 10-drop dynamic test parameters & 10 drop-point coordinates around SIP/STIP,
and Cl. 4.3 / 4.5 mandatory clearance & deflection limits in Radioss kg-mm-ms units.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from typing import List, Optional, Tuple


# GB/T 5143-2026 / ISO 6055:2023 Table 1: (max_capacity_kg, label, energy_J, min_mass_kg)
TABLE1_TIERS: List[Tuple[float, str, float, float]] = [
    (999.999, "< 1000 kg", 3600.0, 340.0),
    (1500.0, "1000 ~ 1500 kg", 5400.0, 340.0),
    (2500.0, "1501 ~ 2500 kg", 10800.0, 680.0),
    (3500.0, "2501 ~ 3500 kg", 21760.0, 1360.0),
    (6500.0, "3501 ~ 6500 kg", 32640.0, 1360.0),
    (10000.0, "6501 ~ 10000 kg", 43520.0, 1360.0),
    (float("inf"), "> 10000 kg", 48960.0, 1360.0),
]


@dataclass
class HeavyImpactTarget:
    rated_capacity_kg: float
    tier_label: str
    energy_J: float
    min_impactor_mass_kg: float
    actual_impactor_mass_kg: float
    drop_height_m: float
    impact_velocity_mm_ms: float  # = m/s in kg-mm-ms
    g_table1_m_s2: float


@dataclass
class DynamicDropTarget:
    drop_count: int
    cube_mass_kg: float
    cube_face_mm: str
    edge_fillet_mm: float
    drop_height_m: float
    energy_per_drop_J: float
    impact_velocity_mm_ms: float  # = m/s
    circle_diameter_mm: float
    max_perm_deflection_mm: float
    drop_points_xy_mm: List[Tuple[int, float, float, float]]  # (idx, angle_deg, x, y)


@dataclass
class ClearanceCriteria:
    operator_type: str
    min_initial_clearance_mm: float
    min_dynamic_drop1_transient_mm: float
    min_impact_perm_clearance_mm: float
    impact_clearance_ref: str
    max_top_opening_sphere_mm: float
    min_pedal_guard_clearance_mm: float
    glass_p4a_temps_c: Tuple[int, int]


def calc_heavy_impact(
    rated_capacity_kg: float,
    impactor_mass_kg: Optional[float] = None,
    g_table1: float = 9.8,
) -> HeavyImpactTarget:
    """Lookup GB/T 5143-2026 Table 1 heavy impact energy and velocity."""
    q = float(rated_capacity_kg)
    if q <= 0:
        raise ValueError(f"Rated capacity must be > 0 kg, got {q}")

    tier_label = ""
    energy_j = 0.0
    m_min = 0.0
    for q_max, label, e_j, m_kg in TABLE1_TIERS:
        if q <= q_max:
            tier_label, energy_j, m_min = label, e_j, m_kg
            break

    m_act = m_min if impactor_mass_kg is None else float(impactor_mass_kg)
    if m_act < m_min:
        raise ValueError(
            f"Actual impactor mass ({m_act} kg) is below GB/T 5143 Table 1 minimum ({m_min} kg) for tier {tier_label}."
        )

    drop_h = energy_j / (g_table1 * m_act)
    v0 = math.sqrt(2.0 * energy_j / m_act)
    return HeavyImpactTarget(
        rated_capacity_kg=q,
        tier_label=tier_label,
        energy_J=energy_j,
        min_impactor_mass_kg=m_min,
        actual_impactor_mass_kg=m_act,
        drop_height_m=drop_h,
        impact_velocity_mm_ms=v0,
        g_table1_m_s2=g_table1,
    )


def calc_dynamic_10drop(
    sip_x_mm: float = 0.0,
    sip_y_mm: float = 0.0,
    forward_angle_deg: float = 0.0,
    g_sim: float = 9.81,
) -> DynamicDropTarget:
    """Compute Cl. 4.4.2 10-drop dynamic test parameters and 10 drop-center coordinates."""
    mass = 45.0
    h = 1.5
    energy = mass * g_sim * h
    v0 = math.sqrt(2.0 * g_sim * h)
    r = 300.0  # diameter 600 mm circle

    # Drop 1 at SIP/STIP center; Drops 2..10 clockwise every 40 deg starting from forward direction
    pts: List[Tuple[int, float, float, float]] = [(1, 0.0, round(sip_x_mm, 2), round(sip_y_mm, 2))]
    for k in range(9):
        ang_deg = (forward_angle_deg - 40.0 * k) % 360.0
        rad = math.radians(ang_deg)
        px = sip_x_mm + r * math.cos(rad)
        py = sip_y_mm + r * math.sin(rad)
        pts.append((k + 2, round(ang_deg, 1), round(px, 2), round(py, 2)))

    return DynamicDropTarget(
        drop_count=10,
        cube_mass_kg=mass,
        cube_face_mm="300 x 300 (hardwood >= 600 kg/m^3, thick >= 50 mm)",
        edge_fillet_mm=10.0,
        drop_height_m=h,
        energy_per_drop_J=energy,
        impact_velocity_mm_ms=v0,
        circle_diameter_mm=600.0,
        max_perm_deflection_mm=20.0,
        drop_points_xy_mm=pts,
    )


def get_clearance_criteria(operator_type: str = "seated") -> ClearanceCriteria:
    """Return GB/T 5143-2026 Cl. 4.3 & 4.5 mandatory geometric limits."""
    op = operator_type.lower()
    if op == "seated":
        return ClearanceCriteria(
            operator_type="seated (坐驾式)",
            min_initial_clearance_mm=903.0,
            min_dynamic_drop1_transient_mm=863.0,
            min_impact_perm_clearance_mm=250.0,
            impact_clearance_ref="护顶架下侧水平切面至方向盘上表面水平切面 (Cl. 4.5.2 图7)",
            max_top_opening_sphere_mm=150.0,
            min_pedal_guard_clearance_mm=150.0,
            glass_p4a_temps_c=(-20, 60),
        )
    if op == "standing":
        return ClearanceCriteria(
            operator_type="standing (站驾式)",
            min_initial_clearance_mm=1905.0,
            min_dynamic_drop1_transient_mm=1865.0,
            min_impact_perm_clearance_mm=1625.0,
            impact_clearance_ref="护顶架下侧水平切面至操作者站立表面 (Cl. 4.5.2 图8)",
            max_top_opening_sphere_mm=150.0,
            min_pedal_guard_clearance_mm=150.0,
            glass_p4a_temps_c=(-20, 60),
        )
    raise ValueError("operator_type must be 'seated' or 'standing'")


def format_summary(imp: HeavyImpactTarget, dyn: DynamicDropTarget, clr: ClearanceCriteria) -> str:
    lines = [
        "=" * 74,
        "  GB/T 5143-2026 (ISO 6055:2023) 叉车护顶架法规载荷与判据计算汇总",
        "  Radioss 单位制: kg - mm - ms (力: kN, 应力: GPa, 能量: J, 速度: mm/ms)",
        "=" * 74,
        f"  额定起重量 Q       : {imp.rated_capacity_kg:.1f} kg  (表1档位: {imp.tier_label})",
        f"  驾驶形式           : {clr.operator_type}",
        "-" * 74,
        "  [1] 跌落冲击试验 (Heavy Impact Drop Test, Cl. 4.4.3 — 先动载后冲击)",
        f"      试验冲击功 E_test : {imp.energy_J:10.1f} J",
        f"      最小/选用重物质量 : {imp.min_impactor_mass_kg:.1f} / {imp.actual_impactor_mass_kg:.1f} kg",
        f"      等效自由落高 H    : {imp.drop_height_m:10.3f} m  (表1注a: g = {imp.g_table1_m_s2} m/s^2)",
        f"      仿真接触初速度 v0 : -{imp.impact_velocity_mm_ms:9.4f} mm/ms (m/s)",
        f"      强制永久净空限值  : >= {clr.min_impact_perm_clearance_mm:.0f} mm ({clr.impact_clearance_ref})",
        "-" * 74,
        "  [2] 10 次动载试验 (Dynamic Test, Cl. 4.4.2 — 45 kg, 1.5 m, 顺时针 1+9 点)",
        f"      单次冲击功 / 初速 : {dyn.energy_per_drop_J:.2f} J  |  v0 = -{dyn.impact_velocity_mm_ms:.4f} mm/ms",
        f"      10 次后永久变形   : <= {dyn.max_perm_deflection_mm:.1f} mm (phi 600 mm 圆内)",
        f"      初始 / 第1次瞬态  : 初始 >= {clr.min_initial_clearance_mm:.0f} mm | 第1次瞬态 >= {clr.min_dynamic_drop1_transient_mm:.0f} mm",
        f"      透明玻璃(4.4.4)   : ISO 16936-1 P4A ({clr.glass_p4a_temps_c[0]} C & +{clr.glass_p4a_temps_c[1]} C), 不得脱落分离",
        "      10 次落点平面坐标 (相对 SIP/STIP, 单位 mm):",
    ]
    for idx, ang, px, py in dyn.drop_points_xy_mm:
        tag = "中心(SIP/STIP)" if idx == 1 else f"圆周 R=300 @ {ang:5.1f} deg"
        lines.append(f"        Drop {idx:2d}: X = {px:8.2f}, Y = {py:8.2f}  ({tag})")
    lines.append("=" * 74)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="GB/T 5143-2026 / ISO 6055:2023 Forklift OHG Calculator")
    parser.add_argument("-q", "--capacity", type=float, default=5000.0, help="Rated truck capacity Q [kg] (default: 5000)")
    parser.add_argument("-m", "--impactor-mass", type=float, default=None, help="Actual impactor mass [kg] (>= Table 1 min)")
    parser.add_argument("--operator", choices=["seated", "standing"], default="seated", help="Operator posture (default: seated)")
    parser.add_argument("--sip-xy", nargs=2, type=float, default=[0.0, 0.0], metavar=("X", "Y"), help="SIP/STIP horizontal XY [mm]")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    imp = calc_heavy_impact(args.capacity, args.impactor_mass)
    dyn = calc_dynamic_10drop(args.sip_xy[0], args.sip_xy[1])
    clr = get_clearance_criteria(args.operator)

    if args.json:
        print(json.dumps({"heavy_impact": asdict(imp), "dynamic_10drop": asdict(dyn), "clearance": asdict(clr)}, indent=2, ensure_ascii=False))
    else:
        print(format_summary(imp, dyn, clr))


if __name__ == "__main__":
    main()
