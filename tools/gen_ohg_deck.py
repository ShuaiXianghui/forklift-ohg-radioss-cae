#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Modular Radioss 2022/2026.1 Forklift Overhead Guard (OHG) Deck Generator.

Uses a modular Radioss #include architecture compliant with
GB/T 5143-2026 (ISO 6055:2023) forklift overhead guard requirements:
  - include/01_mat_prop_lib.inc         (Q235/Q355/BS600 + LAW36 + Ismstr=4 shells + M10/M12/M16 bolts)
  - include/02_ohg_frame.inc            (non-destructive placeholder — never overwrites existing mesh!)
  - include/03_mount_bench_bolts.inc    (non-destructive placeholder)
  - include/04_glass_assembly.inc       (optional non-destructive placeholder)
  - include/05_impact_setup.inc         (gravity, Table 1 initial velocity, TYPE7, self-contact, /TH)
  - include/05_dynamic_10drop_setup.inc (10-drop 45 kg initial velocities, time-windowed TYPE7, /TH)
  - impact/<run>_0000.rad & _0001.rad   (native /H3D/DT, NO /ADYREL!) + impact_ams/ comparison folder
  - dynamic_10drop/<run>_0000.rad & _0001..0010.rad (native /H3D/DT, /ADYREL only in 70..100 ms tail!)
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import List

from gb5143_calc import calc_dynamic_10drop, calc_heavy_impact, format_summary, get_clearance_criteria

RULER = "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|"


def fi(val: int, width: int = 10) -> str:
    return f"{int(val):>{width}d}"


def ff(val: float, width: int = 20, decimals: int = 4) -> str:
    s = f"{float(val):.{decimals}f}"
    if len(s) > width:
        s = f"{float(val):.6E}"
    return f"{s:>{width}s}"


def fs(val: str, width: int = 10) -> str:
    return f"{str(val):>{width}s}"


def render_type7(
    cid: int,
    title: str,
    slav_id: int,
    mast_id: int,
    fric: float = 0.25,
    gapmin: float = 0.5,
    tstart: float = 0.0,
    tstop: float = 0.0,
) -> str:
    return "\n".join([
        f"/INTER/TYPE7/{cid}",
        title,
        "# grnod_id   surf_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm",
        f"{fi(slav_id)}{fi(mast_id)}{fi(4)}{fi(0)}{fi(2)}{' '*10}{fi(0)}{fi(2)}{fi(0)}{fi(0)}",
        "#         Fscale_gap             Gap_max             Fpenmax",
        f"{ff(0.0, 20, 1)}{ff(0.0, 20, 1)}{ff(0.8, 20, 1)}",
        "#              Stmin               Stmax                                   dtmin  Irem_gap   Irem_i2",
        f"{ff(1.0, 20, 1)}{ff(0.0, 20, 1)}",
        "#              Stfac                Fric              Gapmin              Tstart               Tstop",
        f"{ff(1.0, 20, 4)}{ff(fric, 20, 4)}{ff(gapmin, 20, 4)}{ff(tstart, 20, 2)}{ff(tstop, 20, 2)}",
        "#      IBC                        Inacti                VisS                VisF              Bumult",
        f"{'000':>10s}{' '*20}{fi(6)}{ff(0.05, 20, 4)}{ff(1.0, 20, 4)}{ff(0.0, 20, 4)}",
        "#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID",
        f"{fi(0)}{fi(0)}{ff(0.0, 20, 4)}{fi(2)}{fi(0)}",
        RULER,
    ])


def render_th_spring_bolts(th_id: int, bolt_ids: List[int]) -> str:
    """Radioss /TH/SPRING expects ONE spring ID per line (ID[0:10] + optional name[10:60])."""
    if not bolt_ids:
        return ""
    lines = [
        f"/TH/SPRING/{th_id}",
        "TH_Bolt_Forces_Check",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  elem_ID                                                 elem_name",
    ]
    for idx, bid in enumerate(bolt_ids, start=1):
        lines.append(f"{fi(bid)}{' '*10}Bolt_{idx:02d}_{bid}")
    lines.append(RULER)
    return "\n".join(lines)


def render_inivel_line(direction: str, sign: float, speed: float, grnod_id: int) -> str:
    vx = sign * speed if direction.upper() == "X" else 0.0
    vy = sign * speed if direction.upper() == "Y" else 0.0
    vz = sign * speed if direction.upper() == "Z" else 0.0
    return f"{ff(vx, 20, 4)}{ff(vy, 20, 4)}{ff(vz, 20, 4)}{fi(grnod_id)}{fi(0)}"


def build_combined_mat_prop_inc(repo_root: Path, include_glass: bool) -> str:
    parts = [
        "#RADIOSS STARTER",
        "## Auto-assembled Standard Material & Property Library (Forklift OHG GB/T 5143-2026)",
        RULER,
    ]
    files = [
        repo_root / "templates/01_materials/mat_steel_q235b_q355b.inc",
        repo_root / "templates/02_properties/prop_shell_bolt_weld.inc",
    ]
    if include_glass:
        files.append(repo_root / "templates/01_materials/mat_laminated_glass_sandwich.inc")
    for p in files:
        txt = p.read_text(encoding="utf-8")
        cleaned = [l for l in txt.splitlines() if l.strip() != "#RADIOSS STARTER"]
        parts.extend(cleaned)
    return "\n".join(parts) + "\n"


def build_impact_setup_inc(cfg: dict, imp_target) -> str:
    ic = cfg["impact"]
    gdir = cfg.get("gravity_dir", "Z").upper()
    gsign = float(cfg.get("gravity_sign", -1.0))
    gval = float(cfg.get("gravity_mm_ms2", 0.00981))
    g_grnod = int(cfg.get("gravity_grnod_id", 100))

    blocks = [
        "#RADIOSS STARTER",
        "##--------------------------------------------------------------------------------------------------",
        f"## Auto-generated Heavy Impact Setup: {ic['run_name']}",
        f"## GB/T 5143-2026 Table 1 | Q = {imp_target.rated_capacity_kg:.0f} kg ({imp_target.tier_label})",
        f"## E = {imp_target.energy_J:.1f} J | m = {imp_target.actual_impactor_mass_kg:.1f} kg | v0 = {gsign*imp_target.impact_velocity_mm_ms:.4f} mm/ms ({gdir})",
        "##--------------------------------------------------------------------------------------------------",
        RULER,
        "/FUNCT/1",
        "Gravity_Const_kg_mm_ms",
        "#                  X                   Y",
        f"{ff(0.0, 20, 1)}{ff(gval, 20, 5)}",
        f"{ff(1000.0, 20, 1)}{ff(gval, 20, 5)}",
        RULER,
        "/GRAV/1",
        "OHG_Gravity",
        "#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                      Ascale_x            Fscale_Y",
        f"{fi(1)}{fs(gdir)}{fi(0)}{fi(0)}{fi(g_grnod)}{' '*30}{ff(gsign, 20, 2)}",
        RULER,
        "/INIVEL/TRA/1",
        "OHG_Impactor_IniVel",
        "#                 Vx                  Vy                  Vz   Gnod_id   Skew_id",
        render_inivel_line(gdir, gsign, imp_target.impact_velocity_mm_ms, ic["impactor_inivel_grnod_id"]),
        RULER,
        render_type7(
            701,
            "OHG_Impactor_to_Guard_TYPE7",
            ic["contact_slav_grnod_id"],
            ic["contact_mast_surf_id"],
            fric=float(ic.get("fric", 0.25)),
            gapmin=float(ic.get("gapmin", 0.5)),
        ),
        "/TH/RBODY/1",
        "TH_Impactor_Rbody",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  Obj_ID1   Obj_ID2   Obj_ID3   Obj_ID4   Obj_ID5   Obj_ID6   Obj_ID7   Obj_ID8   Obj_ID9  Obj_ID10",
        fi(ic["impactor_rbody_id"]),
        RULER,
        "/TH/NODE/2",
        "TH_Impactor_Master_Node",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  node_ID   skew_ID                                         node_name",
        f"{fi(ic['impactor_master_node_id'])}{fi(0)}Impactor_Master",
        RULER,
        "/TH/INTER/3",
        "TH_Impactor_Contact",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  Obj_ID1   Obj_ID2   Obj_ID3   Obj_ID4   Obj_ID5   Obj_ID6   Obj_ID7   Obj_ID8   Obj_ID9  Obj_ID10",
        fi(701),
        RULER,
    ]
    bolt_th = render_th_spring_bolts(4, cfg.get("bolt_spring_ids", []))
    if bolt_th:
        blocks.append(bolt_th)
    return "\n".join(blocks) + "\n"


def build_dynamic_setup_inc(cfg: dict, dyn_target) -> str:
    dc = cfg["dynamic_10drop"]
    gdir = cfg.get("gravity_dir", "Z").upper()
    gsign = float(cfg.get("gravity_sign", -1.0))
    gval = float(cfg.get("gravity_mm_ms2", 0.00981))
    g_grnod = int(cfg.get("gravity_grnod_id", 100))
    dt_drop = float(dc.get("drop_duration_ms", 100.0))

    blocks = [
        "#RADIOSS STARTER",
        "##--------------------------------------------------------------------------------------------------",
        f"## Auto-generated 10-Drop Dynamic Setup: {dc['run_name']}",
        f"## GB/T 5143-2026 Cl. 4.4.2 | 45 kg x 1.5 m (E = {dyn_target.energy_per_drop_J:.1f} J, v0 = {gsign*dyn_target.impact_velocity_mm_ms:.4f} mm/ms)",
        "##--------------------------------------------------------------------------------------------------",
        RULER,
        "/FUNCT/1",
        "Gravity_Const_kg_mm_ms",
        "#                  X                   Y",
        f"{ff(0.0, 20, 1)}{ff(gval, 20, 5)}",
        f"{ff(1200.0, 20, 1)}{ff(gval, 20, 5)}",
        RULER,
        "/GRAV/1",
        "OHG_Gravity",
        "#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                      Ascale_x            Fscale_Y",
        f"{fi(1)}{fs(gdir)}{fi(0)}{fi(0)}{fi(g_grnod)}{' '*30}{ff(gsign, 20, 2)}",
        RULER,
    ]

    for k in range(10):
        t_start = dt_drop * k
        t_stop = dt_drop * (k + 1)
        blocks.extend([
            f"/INIVEL/TRA/{k+1}",
            f"OHG_Drop{k+1:02d}_IniVel",
            "#                 Vx                  Vy                  Vz   Gnod_id   Skew_id",
            render_inivel_line(gdir, gsign, dyn_target.impact_velocity_mm_ms, dc["drop_inivel_grnod_ids"][k]),
            RULER,
            render_type7(
                711 + k,
                f"OHG_Drop{k+1:02d}_Contact_TYPE7",
                dc["drop_contact_slav_ids"][k],
                dc["drop_contact_mast_surf_id"],
                fric=float(dc.get("fric", 0.30)),
                gapmin=float(dc.get("gapmin", 0.5)),
                tstart=t_start,
                tstop=t_stop,
            ),
        ])

    rbody_line = "".join(fi(x) for x in dc["drop_rbody_ids"])
    blocks.extend([
        "/TH/RBODY/1",
        "TH_10Drop_Impactors",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  Obj_ID1   Obj_ID2   Obj_ID3   Obj_ID4   Obj_ID5   Obj_ID6   Obj_ID7   Obj_ID8   Obj_ID9  Obj_ID10",
        rbody_line,
        RULER,
    ])
    bolt_th = render_th_spring_bolts(4, cfg.get("bolt_spring_ids", []))
    if bolt_th:
        blocks.append(bolt_th)
    return "\n".join(blocks) + "\n"


def build_starter(cfg: dict, run_name: str, setup_inc_rel: str, use_ams: bool = False) -> str:
    u = cfg["units"]
    ver = int(cfg.get("radioss_version", 2022))
    lines = [
        "#RADIOSS STARTER",
        RULER,
        "/BEGIN",
        run_name,
        f"{fi(ver)}{fi(0)}",
        f"{fs(u['mass'], 20)}{fs(u['length'], 20)}{fs(u['time'], 20)}",
        f"{fs(u['mass'], 20)}{fs(u['length'], 20)}{fs(u['time'], 20)}",
        RULER,
        "#include ../include/01_mat_prop_lib.inc",
        "#include ../include/02_ohg_frame.inc",
        "#include ../include/03_mount_bench_bolts.inc",
    ]
    if cfg.get("include_glass", False):
        lines.append("#include ../include/04_glass_assembly.inc")
    else:
        lines.append("## #include ../include/04_glass_assembly.inc  (Uncomment for dynamic/P4A glass run)")
    lines.extend([
        "## Export impactor rigid mesh & RBODY into ../include/05_impactor_mesh.inc and uncomment:",
        "## #include ../include/05_impactor_mesh.inc",
        f"#include {setup_inc_rel}",
        RULER,
    ])
    if use_ams:
        lines.extend(["/AMS", "# grnod_ID (blank = entire model)", ""])
    lines.append("/END")
    return "\n".join(lines) + "\n"


def build_impact_engine(cfg: dict, run_name: str, use_ams: bool = False) -> str:
    ic = cfg["impact"]
    ver = int(cfg.get("radioss_version", 2022))
    dt_block = (
        f"/DT/AMS/0\n{ic['ams_dt_scale']:<20.4f}{ic['ams_dt_target_ms']:<20.6g}"
        if use_ams
        else f"/DT/NODA/CST/0\n{ic['dt_scale']:<20.4f}{ic['dt_target_ms']:<20.6g}0.0"
    )
    return "\n".join([
        f"/VERS/{ver}",
        f"/RUN/{run_name}/1/",
        f"{ic['final_time_ms']:.3f}",
        "/STOP",
        "0.000000000000000    0.000000000000000    0.000000000000000    1          1          0",
        "/MON/ON",
        f"/PRINT/{ic['print_cycle']}/55",
        "## IMPORTANT: NEVER enable /ADYREL or /DYREL during heavy impact!",
        dt_block,
        "/TFILE/0",
        f"{ic['tfile_dt_ms']:.4f}",
        "/H3D/DT",
        f"{0.0:<20.4f}{ic['h3d_dt_ms']:<20.4f}",
        "/H3D/ELEM/EPSP",
        "/H3D/ELEM/VONM",
        "/H3D/NODA/DMASS",
        "/H3D/NODA/VEL",
        "/H3D/SHELL/EPSP/NPT=LOWER",
        "/H3D/SHELL/EPSP/NPT=UPPER",
        "/H3D/SHELL/TENS/STRESS/NPT=LOWER",
        "/H3D/SHELL/TENS/STRESS/NPT=UPPER",
    ]) + "\n"


def build_dynamic_engines(cfg: dict) -> List[tuple[str, str]]:
    dc = cfg["dynamic_10drop"]
    ver = int(cfg.get("radioss_version", 2022))
    run_name = dc["run_name"]
    dt_drop = float(dc.get("drop_duration_ms", 100.0))
    ady_off = float(dc.get("adyrel_offset_ms", 70.0))
    out: List[tuple[str, str]] = []
    for k in range(1, 11):
        t_end = dt_drop * k
        t_ady = dt_drop * (k - 1) + ady_off
        txt = "\n".join([
            f"/VERS/{ver}",
            f"/RUN/{run_name}/{k}/",
            f"{t_end:.3f}",
            "/STOP",
            "0.000000000000000    0.000000000000000    0.000000000000000    1          1          0",
            "/MON/ON",
            f"/PRINT/{dc['print_cycle']}/55",
            "/DT/NODA/CST/0",
            f"{dc['dt_scale']:<20.4f}{dc['dt_target_ms']:<20.6g}0.0",
            "## /ADYREL OFF during impact/rebound; active ONLY in quiet tail before next drop!",
            "/ADYREL",
            f"{t_ady:.3f}",
            "0.000000000000000    0.000000000000000",
            "/TFILE/0",
            f"{dc['tfile_dt_ms']:.4f}",
            "/H3D/DT",
            f"{0.0:<20.4f}{dc['h3d_dt_ms']:<20.4f}",
            "/H3D/ELEM/EPSP",
            "/H3D/ELEM/VONM",
            "/H3D/NODA/DMASS",
            "/H3D/NODA/VEL",
            "/H3D/SHELL/EPSP/NPT=LOWER",
            "/H3D/SHELL/EPSP/NPT=UPPER",
            "/H3D/SHELL/TENS/STRESS/NPT=LOWER",
            "/H3D/SHELL/TENS/STRESS/NPT=UPPER",
        ]) + "\n"
        out.append((f"{run_name}_{k:04d}.rad", txt))
    return out


def generate_project(cfg_path: Path, out_dir: Path, capacity_override: float | None = None) -> Path:
    repo_root = Path(__file__).resolve().parent.parent
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if capacity_override is not None:
        cfg["rated_capacity_kg"] = capacity_override

    imp = calc_heavy_impact(cfg["rated_capacity_kg"], cfg["impact"].get("impactor_mass_kg"))
    sip_x, sip_y = cfg.get("sip_xy_mm", [0.0, 0.0])
    dyn = calc_dynamic_10drop(sip_x, sip_y)
    clr = get_clearance_criteria(cfg.get("operator_type", "seated"))
    print(format_summary(imp, dyn, clr))

    inc_dir = out_dir / "include"
    imp_dir = out_dir / "impact"
    ams_dir = out_dir / "impact_ams"
    dyn_dir = out_dir / "dynamic_10drop"
    for d in (inc_dir, imp_dir, ams_dir, dyn_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1) Always refresh material/property library; NEVER overwrite user mesh placeholders
    (inc_dir / "01_mat_prop_lib.inc").write_text(
        build_combined_mat_prop_inc(repo_root, bool(cfg.get("include_glass", False))),
        encoding="utf-8",
    )
    tpl_mod = repo_root / "templates/05_modular_includes"
    for src_name, dst_name in [
        ("02_ohg_frame_placeholder.inc", "02_ohg_frame.inc"),
        ("03_mount_bench_bolts_placeholder.inc", "03_mount_bench_bolts.inc"),
        ("04_glass_assembly_placeholder.inc", "04_glass_assembly.inc"),
    ]:
        dst_p = inc_dir / dst_name
        if not dst_p.exists():
            shutil.copy2(tpl_mod / src_name, dst_p)

    # 2) Heavy impact (standard + AMS compare)
    (inc_dir / "05_impact_setup.inc").write_text(build_impact_setup_inc(cfg, imp), encoding="utf-8")
    imp_run = cfg["impact"]["run_name"]
    (imp_dir / f"{imp_run}_0000.rad").write_text(
        build_starter(cfg, imp_run, "../include/05_impact_setup.inc", use_ams=False), encoding="utf-8"
    )
    (imp_dir / f"{imp_run}_0001.rad").write_text(
        build_impact_engine(cfg, imp_run, use_ams=False), encoding="utf-8"
    )

    ams_run = f"{imp_run}_AMS"
    (ams_dir / f"{ams_run}_0000.rad").write_text(
        build_starter(cfg, ams_run, "../include/05_impact_setup.inc", use_ams=True), encoding="utf-8"
    )
    (ams_dir / f"{ams_run}_0001.rad").write_text(
        build_impact_engine(cfg, ams_run, use_ams=True), encoding="utf-8"
    )

    # 3) 10-drop dynamic
    (inc_dir / "05_dynamic_10drop_setup.inc").write_text(build_dynamic_setup_inc(cfg, dyn), encoding="utf-8")
    dyn_run = cfg["dynamic_10drop"]["run_name"]
    (dyn_dir / f"{dyn_run}_0000.rad").write_text(
        build_starter(cfg, dyn_run, "../include/05_dynamic_10drop_setup.inc", use_ams=False), encoding="utf-8"
    )
    for ename, etxt in build_dynamic_engines(cfg):
        (dyn_dir / ename).write_text(etxt, encoding="utf-8")

    print(f"\n[OK] Modular OHG Radioss 2026.1 workspace generated -> {out_dir}")
    print(f"     - Include library : {inc_dir}")
    print(f"     - Heavy Impact    : {imp_dir} (and {ams_dir})")
    print(f"     - 10-Drop Dynamic : {dyn_dir}")
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate modular GB/T 5143-2026 Radioss OHG project.")
    parser.add_argument("-c", "--config", type=Path, default=Path("tools/ohg_config_template.json"), help="Project JSON config")
    parser.add_argument("-o", "--out-dir", type=Path, default=Path("calibration/ohg_modular_demo"), help="Output project directory")
    parser.add_argument("-q", "--capacity", type=float, default=None, help="Optional override for rated capacity [kg]")
    args = parser.parse_args()
    generate_project(args.config, args.out_dir, args.capacity)


if __name__ == "__main__":
    main()
