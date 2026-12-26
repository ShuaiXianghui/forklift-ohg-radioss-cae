#!/usr/bin/env python3
"""Bolt stiffness calculator & GB/T 3098.1 / VDI 2230 post-processing safety check tool.

Supports:
  1) --calc-stiffness <SPEC> <GRADE> <L_EFF_MM> : Print physical stiffness & /PROP/SPR_BEAM card
  2) --check-csv <CSV_PATH> [--config <JSON>]   : Check bolt force time-histories from CSV
  3) --check-t01 <T01_PATH> --spec <SPEC> --grade <GRADE> : Extract /TH/SPRING channels from Radioss T01
  4) --self-test                                : Run deterministic synthetic validation & output report
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

# GB/T 3098.1 / ISO 898-1 Metric Coarse & Fine Thread Tensile Stress Area As [mm^2]
BOLT_GEOM = {
    "M8": {"d_mm": 8.0, "As_mm2": 36.6},
    "M10": {"d_mm": 10.0, "As_mm2": 58.0},
    "M12": {"d_mm": 12.0, "As_mm2": 84.3},
    "M12X1.5": {"d_mm": 12.0, "As_mm2": 88.1},
    "M14": {"d_mm": 14.0, "As_mm2": 115.0},
    "M14X1.5": {"d_mm": 14.0, "As_mm2": 125.0},
    "M16": {"d_mm": 16.0, "As_mm2": 157.0},
    "M16X1.5": {"d_mm": 16.0, "As_mm2": 167.0},
    "M20": {"d_mm": 20.0, "As_mm2": 245.0},
    "M20X1.5": {"d_mm": 20.0, "As_mm2": 272.0},
}

# GB/T 3098.1 Mechanical Properties [MPa]
# Note: Grade 8.8 splits at d <= 16 mm (Rp0.2=640, Rm=800) vs d > 16 mm (Rp0.2=660, Rm=830)
def get_bolt_strength_mpa(spec: str, grade: str) -> tuple[float, float]:
    d = BOLT_GEOM[spec]["d_mm"]
    if grade == "8.8":
        return (640.0, 800.0) if d <= 16.0 else (660.0, 830.0)
    if grade == "10.9":
        return (940.0, 1040.0)
    if grade == "12.9":
        return (1100.0, 1220.0)
    raise ValueError(f"Unsupported bolt grade: {grade}. Choose from 8.8, 10.9, 12.9.")


def compute_spr_beam_stiffness(spec: str, grade: str, l_eff_mm: float = 30.0) -> dict[str, Any]:
    """Compute physical axial/shear/bending stiffnesses for Radioss /PROP/SPR_BEAM (kg-mm-ms)."""
    spec_u = spec.upper().replace("*", "X").replace("×", "X")
    if spec_u not in BOLT_GEOM:
        raise ValueError(f"Unsupported bolt spec: {spec}. Choose from {list(BOLT_GEOM)}")
    rp02, rm = get_bolt_strength_mpa(spec_u, grade)
    as_mm2 = BOLT_GEOM[spec_u]["As_mm2"]
    d_eq = math.sqrt(4.0 * as_mm2 / math.pi)
    e_gpa = 210.0
    nu = 0.29
    g_gpa = e_gpa / (2.0 * (1.0 + nu))

    # K1 = E*As / L_eff [kN/mm], K2=K3 = G*As / L_eff [kN/mm]
    k1 = e_gpa * as_mm2 / l_eff_mm
    k2 = g_gpa * as_mm2 / l_eff_mm
    k3 = k2
    i_eq = math.pi * (d_eq ** 4) / 64.0
    j_eq = 2.0 * i_eq
    k4 = g_gpa * j_eq / l_eff_mm
    k5 = e_gpa * i_eq / l_eff_mm
    k6 = k5

    ft_yield_kn = rp02 * as_mm2 / 1000.0
    ft_ult_kn = rm * as_mm2 / 1000.0
    vy_kn = 0.6 * ft_yield_kn
    vu_kn = 0.6 * ft_ult_kn

    return {
        "spec": spec_u,
        "grade": grade,
        "As_mm2": as_mm2,
        "L_eff_mm": l_eff_mm,
        "Rp02_MPa": rp02,
        "Rm_MPa": rm,
        "Ft_yield_kN": round(ft_yield_kn, 2),
        "Ft_ult_kN": round(ft_ult_kn, 2),
        "V_yield_kN": round(vy_kn, 2),
        "V_ult_kN": round(vu_kn, 2),
        "K1_kN_mm": round(k1, 2),
        "K2_kN_mm": round(k2, 2),
        "K3_kN_mm": round(k3, 2),
        "K4_kNmm_rad": round(k4, 1),
        "K5_kNmm_rad": round(k5, 1),
        "K6_kNmm_rad": round(k6, 1),
    }


def format_spr_beam_card(prop_id: int, title: str, st: dict[str, Any], mass_kg: float = 0.08, inertia: float = 3.0) -> str:
    """Format a column-aligned Radioss /PROP/SPR_BEAM card."""
    def f20(x: float) -> str:
        return f"{x:20.2f}"

    lines = [
        f"/PROP/SPR_BEAM/{prop_id}",
        f"{title}",
        "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2",
        f"{mass_kg:20.4f}{inertia:20.4f}         0         0         0         0         0         0",
    ]
    k_vals = [st["K1_kN_mm"], st["K2_kN_mm"], st["K3_kN_mm"], st["K4_kNmm_rad"], st["K5_kNmm_rad"], st["K6_kNmm_rad"]]
    for idx, kv in enumerate(k_vals, start=1):
        lines.append(f"#                 K{idx}                  C{idx}                  A{idx}                  B{idx}                  D{idx}")
        lines.append(f"{f20(kv)}{f20(0.0)}{f20(0.0)}{f20(0.0)}{f20(0.0)}")
        lines.append(f"# fct_ID1{idx}        H{idx}  fct_ID2{idx}  fct_ID3{idx}  fct_ID4{idx}                     DeltaMin{idx}           DeltaMax{idx}")
        lines.append(f"                   0                                                         0.0                 0.0")
        lines.append(f"#                 F{idx}                  E{idx}             Ascale{idx}             Hscale{idx}")
        lines.append(f"{f20(0.0)}{f20(0.0)}{f20(0.0)}{f20(0.0)}")
    lines.append("#                 Vo                  Wo                Fcut   Fsmooth")
    lines.append(f"{f20(0.0)}{f20(0.0)}")
    for idx in range(1, 7):
        lines.append(f"#                 c{idx}                  n{idx}              alpha{idx}               beta{idx}")
        lines.append(f"{f20(0.0)}{f20(0.0)}{f20(0.0)}{f20(0.0)}")
    return "\n".join(lines) + "\n"


def evaluate_bolt_series(
    bolt_id: str,
    spec: str,
    grade: str,
    fx_kn: np.ndarray,
    fy_kn: np.ndarray,
    fz_kn: np.ndarray,
    time_ms: np.ndarray | None = None,
) -> dict[str, Any]:
    """Evaluate a single bolt force time-history under GB/T 3098.1 / VDI 2230 combined tension-shear."""
    cap = compute_spr_beam_stiffness(spec, grade)
    ft_y, v_y = cap["Ft_yield_kN"], cap["V_yield_kN"]
    ft_u, v_u = cap["Ft_ult_kN"], cap["V_ult_kN"]

    # Tension only (compression is carried by flange contact)
    ft_pos = np.maximum(0.0, fx_kn)
    v_res = np.hypot(fy_kn, fz_kn)

    u_yield = np.hypot(ft_pos / ft_y, v_res / v_y)
    u_ult = np.hypot(ft_pos / ft_u, v_res / v_u)

    idx_max = int(np.argmax(u_yield))
    u_y_max = float(u_yield[idx_max])
    u_u_max = float(u_ult[idx_max])
    sf_yield = (1.0 / u_y_max) if u_y_max > 1e-9 else 999.0
    sf_ult = (1.0 / u_u_max) if u_u_max > 1e-9 else 999.0

    if sf_yield < 1.0:
        status = "FAIL (Yield exceeded)"
    elif sf_yield < 1.25:
        status = "WARN (SF < 1.25)"
    else:
        status = "PASS"

    return {
        "bolt_id": bolt_id,
        "spec": spec.upper(),
        "grade": grade,
        "Ft_max_kN": round(float(ft_pos.max()), 3),
        "V_max_kN": round(float(v_res.max()), 3),
        "Ft_at_peak_kN": round(float(ft_pos[idx_max]), 3),
        "V_at_peak_kN": round(float(v_res[idx_max]), 3),
        "t_peak_ms": round(float(time_ms[idx_max]), 2) if time_ms is not None else idx_max,
        "Ft_yield_kN": ft_y,
        "V_yield_kN": v_y,
        "U_comb_yield": round(u_y_max, 4),
        "SF_yield": round(sf_yield, 3),
        "SF_ult": round(sf_ult, 3),
        "status": status,
    }


def check_csv(csv_path: Path, default_spec: str, default_grade: str, config_path: Path | None = None) -> list[dict[str, Any]]:
    """Parse bolt force CSV with columns: time_ms, <bolt>_Fx, <bolt>_Fy, <bolt>_Fz (in kN)."""
    cfg = {}
    if config_path and config_path.exists():
        cfg = json.loads(config_path.read_text(encoding="utf-8"))

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if not rows:
        raise ValueError(f"Empty CSV: {csv_path}")

    cols = list(rows[0].keys())
    t_col = next((c for c in cols if c.lower().startswith("time")), None)
    time_arr = np.array([float(r[t_col]) for r in rows], dtype=np.float64) if t_col else None

    bolt_names = sorted({c.rsplit("_", 1)[0] for c in cols if c.endswith(("_Fx", "_Fy", "_Fz"))})
    results = []
    for bn in bolt_names:
        fx = np.array([float(r.get(f"{bn}_Fx", 0.0)) for r in rows], dtype=np.float64)
        fy = np.array([float(r.get(f"{bn}_Fy", 0.0)) for r in rows], dtype=np.float64)
        fz = np.array([float(r.get(f"{bn}_Fz", 0.0)) for r in rows], dtype=np.float64)
        b_cfg = cfg.get(bn, {})
        spec = b_cfg.get("spec", default_spec)
        grade = b_cfg.get("grade", default_grade)
        results.append(evaluate_bolt_series(bn, spec, grade, fx, fy, fz, time_arr))
    return results


def check_t01(t01_path: Path, default_spec: str, default_grade: str, config_path: Path | None = None) -> list[dict[str, Any]]:
    """Directly extract /TH/SPRING channels from a Radioss binary T01 file and run GB/T 3098.1 check."""
    from parse_t01 import parse_t01

    cfg = {}
    if config_path and config_path.exists():
        cfg = json.loads(config_path.read_text(encoding="utf-8"))

    parsed = parse_t01(t01_path)
    time_arr = np.array(parsed["times"], dtype=np.float64)
    if len(time_arr) == 0:
        raise ValueError(f"No time steps found in T01: {t01_path}")

    results: list[dict[str, Any]] = []
    for grp in parsed["groups"]:
        if grp["type"] != "SPRING":
            continue
        for oid, oname in grp["objects"]:
            d = grp["data"][oid]
            bn = oname.split()[0] if (oname and not oname[0].isdigit()) else f"Spring_{oid}"
            fx = np.array(d["FX"], dtype=np.float64)
            fy = np.array(d["FY"], dtype=np.float64)
            fz = np.array(d["FZ"], dtype=np.float64)
            b_cfg = cfg.get(bn, cfg.get(str(oid), {}))
            spec = b_cfg.get("spec", default_spec)
            grade = b_cfg.get("grade", default_grade)
            results.append(evaluate_bolt_series(bn, spec, grade, fx, fy, fz, time_arr))

    if not results:
        raise ValueError(f"No /TH/SPRING group found in {t01_path}. Add /TH/SPRING for bolt springs first.")
    return results


def write_report(results: list[dict[str, Any]], out_dir: Path, prefix: str = "bolt_check") -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_out = out_dir / f"{prefix}_summary.csv"
    md_out = out_dir / f"{prefix}_report.md"

    fields = ["bolt_id", "spec", "grade", "Ft_max_kN", "V_max_kN", "t_peak_ms", "Ft_yield_kN", "V_yield_kN", "U_comb_yield", "SF_yield", "SF_ult", "status"]
    with open(csv_out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in results:
            w.writerow({k: r[k] for k in fields})

    n_fail = sum(1 for r in results if r["status"].startswith("FAIL"))
    n_warn = sum(1 for r in results if r["status"].startswith("WARN"))
    min_sf = min(r["SF_yield"] for r in results) if results else 0.0

    lines = [
        "# 螺栓轴力/剪力后处理校核报告（GB/T 3098.1 / VDI 2230）",
        "",
        f"- 校核螺栓总数：**{len(results)}** | 不通过：**{n_fail}** | 预警（$SF < 1.25$）：**{n_warn}** | 最小屈服安全系数：**`{min_sf:.3f}`**",
        "",
        "| 螺栓 ID | 规格等级 | 峰值拉力 $F_{t,\\max}$ (kN) | 峰值剪力 $V_{\\max}$ (kN) | 峰值时刻 (ms) | 屈服拉/剪限值 (kN) | 联合利用度 $U$ | $SF_{\\text{yield}}$ | $SF_{\\text{ult}}$ | 判定 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in sorted(results, key=lambda x: x["SF_yield"]):
        lines.append(
            f"| {r['bolt_id']} | {r['spec']} ({r['grade']}) | {r['Ft_max_kN']:.2f} | {r['V_max_kN']:.2f} | "
            f"{r['t_peak_ms']} | {r['Ft_yield_kN']:.1f} / {r['V_yield_kN']:.1f} | {r['U_comb_yield']:.3f} | "
            f"**{r['SF_yield']:.3f}** | {r['SF_ult']:.3f} | {r['status']} |"
        )
    md_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return csv_out, md_out


def run_self_test(out_dir: Path) -> None:
    """Create synthetic bolt force CSV covering PASS, WARN, and FAIL cases and run check."""
    t = np.linspace(0.0, 250.0, 251)
    pulse = np.exp(-0.5 * ((t - 85.0) / 18.0) ** 2)
    # Bolt 1 (M12 8.8): Ft_yield=53.95 kN, V_yield=32.37 kN -> PASS (SF ~ 2.0)
    b1_fx = 22.0 * pulse
    b1_fy = 10.0 * pulse
    b1_fz = 4.0 * pulse
    # Bolt 2 (M12 8.8): WARN (SF ~ 1.15)
    b2_fx = 38.0 * pulse
    b2_fy = 16.0 * pulse
    b2_fz = 6.0 * pulse
    # Bolt 3 (M12 8.8): FAIL (combined shear + tension pullout, SF ~ 0.65)
    b3_fx = 50.0 * pulse
    b3_fy = 35.0 * pulse
    b3_fz = 12.0 * pulse

    out_dir.mkdir(parents=True, exist_ok=True)
    demo_csv = out_dir / "bolt_selftest_input.csv"
    with open(demo_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["time_ms", "Bolt_Front_L1_Fx", "Bolt_Front_L1_Fy", "Bolt_Front_L1_Fz",
                    "Bolt_Roof_FL1_Fx", "Bolt_Roof_FL1_Fy", "Bolt_Roof_FL1_Fz",
                    "Bolt_Rear_R1_Fx", "Bolt_Rear_R1_Fy", "Bolt_Rear_R1_Fz"])
        for k in range(len(t)):
            w.writerow([round(t[k], 2),
                        round(b1_fx[k], 4), round(b1_fy[k], 4), round(b1_fz[k], 4),
                        round(b2_fx[k], 4), round(b2_fy[k], 4), round(b2_fz[k], 4),
                        round(b3_fx[k], 4), round(b3_fy[k], 4), round(b3_fz[k], 4)])

    res = check_csv(demo_csv, "M12", "8.8")
    csv_out, md_out = write_report(res, out_dir, "bolt_selftest")
    print("Self-test bolt check results:")
    for r in res:
        print(f"  {r['bolt_id']}: Ft_max={r['Ft_max_kN']} kN, V_max={r['V_max_kN']} kN, SF_yield={r['SF_yield']} -> {r['status']}")
    by_id = {r["bolt_id"]: r for r in res}
    assert by_id["Bolt_Front_L1"]["status"] == "PASS"
    assert by_id["Bolt_Roof_FL1"]["status"].startswith("WARN")
    assert by_id["Bolt_Rear_R1"]["status"].startswith("FAIL")
    print(f"Generated self-test CSV & MD report: {csv_out}, {md_out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bolt stiffness calculator & GB/T 3098.1 post-processing check.")
    parser.add_argument("--calc-stiffness", nargs=3, metavar=("SPEC", "GRADE", "LEFF_MM"), help="Compute stiffness & SPR_BEAM card")
    parser.add_argument("--check-csv", type=Path, help="CSV file with bolt force time histories [kN]")
    parser.add_argument("--check-t01", type=Path, help="Radioss binary T01 file containing /TH/SPRING channels")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON mapping bolt_id -> {spec, grade}")
    parser.add_argument("--spec", default="M12", help="Default bolt spec (default: M12)")
    parser.add_argument("--grade", default="8.8", help="Default bolt grade (default: 8.8)")
    parser.add_argument("--out-dir", type=Path, default=Path("calibration/bolt_check_demo"), help="Output directory")
    parser.add_argument("--self-test", action="store_true", help="Run built-in synthetic validation")
    args = parser.parse_args()

    if args.calc_stiffness:
        spec, grade, leff_str = args.calc_stiffness
        st = compute_spr_beam_stiffness(spec, grade, float(leff_str))
        print(json.dumps(st, indent=2, ensure_ascii=False))
        print("\n--- Ready-to-use Radioss Card ---")
        print(format_spr_beam_card(112, f"Bolt_{st['spec']}_Gr{st['grade']}_Leff{int(float(leff_str))}", st))
        return

    if args.self_test:
        run_self_test(args.out_dir)
        return

    if args.check_csv:
        res = check_csv(args.check_csv, args.spec, args.grade, args.config)
        csv_out, md_out = write_report(res, args.out_dir, args.check_csv.stem)
        print(f"Checked {len(res)} bolts from CSV -> {csv_out} & {md_out}")
        return

    if args.check_t01:
        res = check_t01(args.check_t01, args.spec, args.grade, args.config)
        csv_out, md_out = write_report(res, args.out_dir, args.check_t01.stem)
        print(f"Checked {len(res)} bolts directly from T01 -> {csv_out} & {md_out}")
        for r in res:
            print(f"  {r['bolt_id']}: Ft_max={r['Ft_max_kN']} kN, V_max={r['V_max_kN']} kN, SF_yield={r['SF_yield']} -> {r['status']}")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
