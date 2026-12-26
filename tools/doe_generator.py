#!/usr/bin/env python3
"""Wall-thickness x Material Yield Strength orthogonal DOE batch generator & post-summary tool.

Supports:
  1) --base <STARTER_RAD> --out-dir <DIR> [--matrix l9|envelope5]
     Generates parameterized Radioss DOE decks scaling target /PROP/SHELL thickness
     and /MAT/PLAS_JOHNS (or /MAT/LAW36) yield/UTS strengths, plus doe_matrix.csv & batch runner.
  2) --summarize <RESULTS_CSV>
     Computes conservative maximum permanent deformation interval & pass/fail margin.
"""

from __future__ import annotations

import argparse
import csv
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np

# Default 5-case conservative envelope (Nominal, Thin-Min, Yield-Min, Worst-Corner, Upper-Corner)
ENVELOPE_5 = [
    ("case01_nominal", 1.00, 1.00),
    ("case02_t_min", 0.92, 1.00),
    ("case03_sy_min", 1.00, 0.85),
    ("case04_worst_double_min", 0.92, 0.85),
    ("case05_upper_double_max", 1.05, 1.10),
]

# L9 (3x3) orthogonal full-factorial matrix: Thick scale [0.92, 1.00, 1.05] x Yield scale [0.85, 1.00, 1.10]
L9_MATRIX = [
    (f"case{idx:02d}_t{int(ts*100)}_sy{int(ss*100)}", ts, ss)
    for idx, (ts, ss) in enumerate(
        [(t, s) for t in (0.92, 1.00, 1.05) for s in (0.85, 1.00, 1.10)], start=1
    )
]


def _f20(val: float) -> str:
    return f"{val:20.6g}"


def _scale_radioss_starter(
    src_rad: Path,
    dst_rad: Path,
    thick_scale: float,
    yield_scale: float,
    exclude_prop_ids: set[int] | None = None,
    target_mat_ids: set[int] | None = None,
) -> dict[str, Any]:
    """Scale shell thicknesses and plastic material strength while preserving fixed-width columns."""
    exclude_props = exclude_prop_ids if exclude_prop_ids is not None else {19, 7}  # rigid impactor 0.2mm dummy shells
    with open(src_rad, "r", encoding="utf-8", errors="ignore") as f:
        lines = [l.rstrip("\r\n") for l in f]

    out: list[str] = []
    i = 0
    n = len(lines)
    modified_props: list[tuple[int, float, float]] = []
    modified_mats: list[tuple[int, float, float]] = []

    while i < n:
        l = lines[i]

        if l.startswith("/PROP/SHELL/"):
            prid = int(l.split("/")[3])
            out.append(l)
            i += 1
            block = []
            while i < n and not (lines[i].startswith("/") and not lines[i].startswith("//")):
                block.append(lines[i])
                i += 1
            if prid in exclude_props:
                out.extend(block)
                continue
            data_idx = 0
            for bl in block:
                if bl.startswith("#"):
                    out.append(bl)
                    continue
                if data_idx == 3:
                    # data_idx: 0=title, 1=Ishell.., 2=Hm..Dn, 3=N(10) blank(10) Thick(20) Ashear(20) blank(10) Ithick(10) Iplas(10)
                    thick_str = bl[20:40].strip()
                    if thick_str:
                        t_old = float(thick_str)
                        t_new = round(t_old * thick_scale, 4)
                        padded = bl.ljust(90)
                        bl = padded[:20] + f"{t_new:20.4f}" + padded[40:].rstrip()
                        modified_props.append((prid, t_old, t_new))
                out.append(bl)
                data_idx += 1
            continue

        if l.startswith("/MAT/PLAS_JOHNS/"):
            mid = int(l.split("/")[3])
            out.append(l)
            i += 1
            block = []
            while i < n and not (lines[i].startswith("/") and not lines[i].startswith("//")):
                block.append(lines[i])
                i += 1
            if target_mat_ids is not None and mid not in target_mat_ids:
                out.extend(block)
                continue
            data_idx = 0
            for bl in block:
                if bl.startswith("#"):
                    out.append(bl)
                    continue
                if data_idx == 3:
                    # SIG_Y(20), UTS(20), EUTS(20), EPS_p_max(20), SIG_max0(20)
                    sy_str = bl[0:20].strip()
                    uts_str = bl[20:40].strip()
                    sy_old = float(sy_str) if sy_str else 0.30
                    uts_old = float(uts_str) if uts_str else 0.463
                    sy_new = round(sy_old * yield_scale, 5)
                    uts_new = round(uts_old * yield_scale, 5)
                    padded = bl.ljust(60)
                    bl = f"{sy_new:20.5f}{uts_new:20.5f}" + padded[40:].rstrip()
                    modified_mats.append((mid, sy_old, sy_new))
                out.append(bl)
                data_idx += 1
            continue

        if l.startswith("/MAT/LAW36/"):
            mid = int(l.split("/")[3])
            out.append(l)
            i += 1
            block = []
            while i < n and not (lines[i].startswith("/") and not lines[i].startswith("//")):
                block.append(lines[i])
                i += 1
            if target_mat_ids is not None and mid not in target_mat_ids:
                out.extend(block)
                continue
            data_idx = 0
            for bl in block:
                if bl.startswith("#"):
                    out.append(bl)
                    continue
                if data_idx == 6:
                    # Official /MAT/LAW36: 0=title, 1=RHO_I, 2=E/Nu/Eps.., 3=N_funct..VP, 4=fct_IDp..CE, 5=func_ID1.., 6=Fscale_1..
                    fs_str = bl[0:20].strip()
                    fs_old = float(fs_str) if fs_str else 1.0
                    fs_new = round(fs_old * yield_scale, 5)
                    padded = bl.ljust(100)
                    bl = f"{fs_new:20.5f}" + padded[20:].rstrip()
                    modified_mats.append((mid, fs_old, fs_new))
                out.append(bl)
                data_idx += 1
            continue

        out.append(l)
        i += 1

    dst_rad.parent.mkdir(parents=True, exist_ok=True)
    with open(dst_rad, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    return {"modified_props": modified_props, "modified_mats": modified_mats}


def generate_doe(base_starter: Path, out_dir: Path, matrix_name: str = "envelope5") -> Path:
    cases = ENVELOPE_5 if matrix_name == "envelope5" else L9_MATRIX
    out_dir.mkdir(parents=True, exist_ok=True)

    # Locate sibling engine files (*_0001..*.rad)
    prefix = base_starter.name.replace("_0000.rad", "")
    eng_files = sorted(
        p for p in base_starter.parent.glob(f"{prefix}_*.rad")
        if not p.name.endswith("_0000.rad") and not p.name.endswith("_ams_0001.rad")
    )

    matrix_rows = []
    bat_lines = [
        "@echo off",
        "chcp 65001 >nul",
        'cd /d "%~dp0"',
        'set "RADIOSS_BAT="',
        "for %%P in (",
        '    "D:\\Program Files\\Altair\\2026.1\\hwsolvers\\scripts\\radioss.bat"',
        '    "C:\\Program Files\\Altair\\2026.1\\hwsolvers\\scripts\\radioss.bat"',
        '    "D:\\Program Files\\Altair\\2026\\hwsolvers\\scripts\\radioss.bat"',
        '    "C:\\Program Files\\Altair\\2026\\hwsolvers\\scripts\\radioss.bat"',
        '    "D:\\Program Files\\Altair\\2025\\hwsolvers\\scripts\\radioss.bat"',
        '    "C:\\Program Files\\Altair\\2025\\hwsolvers\\scripts\\radioss.bat"',
        '    "D:\\Program Files\\Altair\\2024\\hwsolvers\\scripts\\radioss.bat"',
        ") do (",
        '    if exist %%P (set "RADIOSS_BAT=%%~P" & goto :found)',
        ")",
        "echo [ERROR] Altair radioss.bat not found. Please set RADIOSS_BAT manually.",
        "pause",
        "exit /b 1",
        ":found",
    ]

    for case_name, ts, ss in cases:
        cdir = out_dir / case_name
        cdir.mkdir(parents=True, exist_ok=True)
        dst_starter = cdir / base_starter.name
        info = _scale_radioss_starter(base_starter, dst_starter, ts, ss)
        for ef in eng_files:
            shutil.copy2(ef, cdir / ef.name)

        t_summary = "; ".join(f"P{pid}:{o}->{nw}" for pid, o, nw in info["modified_props"])
        m_summary = "; ".join(f"M{mid}:{o}->{nw}" for mid, o, nw in info["modified_mats"])
        matrix_rows.append({
            "case_id": case_name,
            "thick_scale": ts,
            "yield_scale": ss,
            "starter_file": str(dst_starter),
            "modified_props": t_summary,
            "modified_mats": m_summary,
        })
        bat_lines.append(f'pushd {case_name} && call "%RADIOSS_BAT%" {base_starter.name} -nt 8 && popd')

    bat_lines.append("pause")

    csv_path = out_dir / "doe_matrix.csv"
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["case_id", "thick_scale", "yield_scale", "starter_file", "modified_props", "modified_mats"])
        w.writeheader()
        w.writerows(matrix_rows)

    (out_dir / "run_doe_batch.bat").write_text("\n".join(bat_lines) + "\n", encoding="utf-8")
    return csv_path


def summarize_doe_results(results_csv: Path, limit_mm: float = 20.0) -> None:
    with open(results_csv, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    vals = np.array([float(r["perm_deflection_mm"]) for r in rows], dtype=np.float64)
    nom = next((float(r["perm_deflection_mm"]) for r in rows if "nominal" in r["case_id"]), float(np.median(vals)))
    print(f"DOE Cases: {len(vals)} | Nominal={nom:.2f} mm | Range=[{vals.min():.2f}, {vals.max():.2f}] mm")
    print(f"Conservative Upper Bound = {vals.max():.2f} mm vs Limit {limit_mm:.1f} mm -> {'PASS' if vals.max() <= limit_mm else 'FAIL/RISK'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Radioss Thickness x Yield DOE suite.")
    parser.add_argument("--base", type=Path, help="Base *_0000.rad starter file")
    parser.add_argument("--out-dir", type=Path, help="Output DOE directory")
    parser.add_argument("--matrix", choices=["envelope5", "l9"], default="envelope5", help="DOE matrix type")
    parser.add_argument("--summarize", type=Path, default=None, help="Summarize solved DOE results CSV")
    args = parser.parse_args()

    if args.summarize:
        summarize_doe_results(args.summarize)
        return

    if not args.base or not args.out_dir:
        parser.print_help()
        return

    csv_p = generate_doe(args.base, args.out_dir, args.matrix)
    print(f"Generated {args.matrix} DOE suite -> {csv_p}")


if __name__ == "__main__":
    main()
