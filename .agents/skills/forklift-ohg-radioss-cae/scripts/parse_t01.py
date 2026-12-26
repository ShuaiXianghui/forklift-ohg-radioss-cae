#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-Python Radioss 2022/2026.1 Binary T01 Time-History Parser & CSV Exporter.

Decodes binary Altair Radioss T01 time-history files:
  - GLOBAL MODEL (IE, KE, Momentum, MASS, HE, RKE, EXT_WORK, ...)
  - /TH/NODE   (gtype=0)   -> DX, DY, DZ, VX, VY, VZ, AX, AY, AZ
  - /TH/SPRING (gtype=6)   -> FX, FY, FZ, MX, MY, MZ, DX, DY, DZ, ... (direct bolt forces in kN!)
  - /TH/INTER  (gtype=101) -> IMP_FN*/IMP_FT* differentiated via d(IMP)/dt to FNX/FNY/FNZ (kN)
  - /TH/RBODY  (gtype=103) -> IMP_F*/IMP_M* differentiated via d(IMP)/dt to FX/FY/FZ (kN)
"""

from __future__ import annotations

import argparse
import csv
import math
import struct
from pathlib import Path
from typing import Dict, List

GLOBAL_VAR_NAMES = [
    "IE", "KE", "XMOM", "YMOM", "ZMOM", "MASS", "DT", "RKE",
    "EXT_WORK", "HE", "CE", "G_VAR12", "CE_NORM", "CE_FRIC", "G_VAR15", "W_PLAS",
]

GROUP_TYPE_MAP = {
    0: ("NODE", ["DX", "DY", "DZ", "VX", "VY", "VZ", "AX", "AY", "AZ"]),
    6: ("SPRING", ["OFF", "FX", "FY", "FZ", "MX", "MY", "MZ", "DX", "DY", "DZ", "RX", "RY", "RZ", "IE", "LENGTH"]),
    101: ("INTER", ["IMP_FNX", "IMP_FNY", "IMP_FNZ", "IMP_FTX", "IMP_FTY", "IMP_FTZ"]),
    103: ("RBODY", ["IMP_FX", "IMP_FY", "IMP_FZ", "IMP_MX", "IMP_MY", "IMP_MZ", "RB_V7", "RB_V8", "RB_V9"]),
}


def diff_impulse(times: List[float], imp: List[float]) -> List[float]:
    """Differentiate Radioss T01 impulse curve d(IMP)/dt -> instantaneous force (kN)."""
    n = len(times)
    if n == 0:
        return []
    out = [0.0] * n
    for i in range(1, n):
        dt = times[i] - times[i - 1]
        out[i] = (imp[i] - imp[i - 1]) / dt if dt > 0 else 0.0
    return out


def read_fortran_records(path: Path) -> List[bytes]:
    data = path.read_bytes()
    pos = 0
    recs: List[bytes] = []
    n = len(data)
    while pos + 8 <= n:
        rlen = struct.unpack(">I", data[pos : pos + 4])[0]
        if pos + 8 + rlen > n:
            break
        payload = data[pos + 4 : pos + 4 + rlen]
        rlen2 = struct.unpack(">I", data[pos + 4 + rlen : pos + 8 + rlen])[0]
        if rlen != rlen2:
            # Handle trailing incomplete record safely if solver is still writing
            break
        recs.append(payload)
        pos += 8 + rlen
    return recs


def parse_t01(path: Path) -> Dict:
    recs = read_fortran_records(path)
    if len(recs) < 5:
        raise ValueError(f"T01 file too short or unsupported: {path}")

    ver = struct.unpack(">i", recs[0][:4])[0]
    run_title = recs[0][4:].decode("ascii", errors="ignore").strip()
    date_info = recs[1].decode("ascii", errors="ignore").strip()
    n_parts, n_mats, n_props, n_subsets, n_th_groups, n_glob_vars = struct.unpack(">6i", recs[2][:24])

    idx = 4
    th_parts = []
    for _ in range(n_parts):
        p_rec = recs[idx]
        idx += 1
        pid = struct.unpack(">i", p_rec[:4])[0]
        pname = p_rec[4:44].decode("ascii", errors="ignore").strip()
        n_pvars = struct.unpack(">i", p_rec[56:60])[0] if len(p_rec) >= 60 else 0
        if n_pvars > 0:
            pv_rec = recs[idx]
            idx += 1
            pvar_ids = struct.unpack(f">{len(pv_rec)//4}i", pv_rec)
            th_parts.append((pid, pname, n_pvars, pvar_ids))
    idx += n_mats + n_props + 2 * n_subsets

    th_groups = []
    for _ in range(n_th_groups):
        g_hdr = recs[idx]
        idx += 1
        gid, gtype, _zero, n_objs, n_vars = struct.unpack(">5i", g_hdr[:20])
        gname = g_hdr[20:].decode("ascii", errors="ignore").strip()
        objs = []
        for _ in range(n_objs):
            o_rec = recs[idx]
            idx += 1
            oid = struct.unpack(">i", o_rec[:4])[0]
            oname = o_rec[4:].decode("ascii", errors="ignore").strip()
            objs.append((oid, oname))
        v_rec = recs[idx]
        idx += 1
        var_ids = struct.unpack(f">{len(v_rec)//4}i", v_rec)

        type_label, default_names = GROUP_TYPE_MAP.get(gtype, (f"TYPE{gtype}", []))
        var_names = [
            default_names[k] if k < len(default_names) else f"V{var_ids[k]}"
            for k in range(n_vars)
        ]
        th_groups.append({
            "id": gid,
            "type_code": gtype,
            "type": type_label,
            "name": gname,
            "objects": objs,
            "n_vars": n_vars,
            "var_names": var_names,
            "data": {oid: {vn: [] for vn in var_names} for oid, _ in objs},
        })

    times: List[float] = []
    glob_names = [GLOBAL_VAR_NAMES[k] if k < len(GLOBAL_VAR_NAMES) else f"G_VAR{k+1}" for k in range(n_glob_vars)]
    globals_data: Dict[str, List[float]] = {gn: [] for gn in glob_names}

    has_part_rec = 1 if th_parts else 0
    step_stride = 2 + has_part_rec + n_th_groups
    while idx + step_stride <= len(recs):
        t_rec = recs[idx]
        if len(t_rec) != 4:
            break
        t_val = struct.unpack(">f", t_rec)[0]
        g_rec = recs[idx + 1]
        g_vals = struct.unpack(f">{len(g_rec)//4}f", g_rec)
        times.append(t_val)
        for k, gn in enumerate(glob_names):
            globals_data[gn].append(g_vals[k] if k < len(g_vals) else 0.0)

        for gi, grp in enumerate(th_groups):
            d_rec = recs[idx + 2 + has_part_rec + gi]
            d_vals = struct.unpack(f">{len(d_rec)//4}f", d_rec)
            nv = grp["n_vars"]
            for oi, (oid, _) in enumerate(grp["objects"]):
                base = oi * nv
                for vi, vn in enumerate(grp["var_names"]):
                    val = d_vals[base + vi] if (base + vi) < len(d_vals) else 0.0
                    grp["data"][oid][vn].append(val)
        idx += step_stride

    for grp in th_groups:
        if grp["type"] == "INTER":
            for oid in grp["data"]:
                d = grp["data"][oid]
                for src, dst in [("IMP_FNX", "FNX"), ("IMP_FNY", "FNY"), ("IMP_FNZ", "FNZ"),
                                 ("IMP_FTX", "FTX"), ("IMP_FTY", "FTY"), ("IMP_FTZ", "FTZ")]:
                    if src in d:
                        d[dst] = diff_impulse(times, d[src])
        elif grp["type"] == "RBODY":
            for oid in grp["data"]:
                d = grp["data"][oid]
                for src, dst in [("IMP_FX", "FX"), ("IMP_FY", "FY"), ("IMP_FZ", "FZ"),
                                 ("IMP_MX", "MX"), ("IMP_MY", "MY"), ("IMP_MZ", "MZ")]:
                    if src in d:
                        d[dst] = diff_impulse(times, d[src])

    return {
        "file": str(path),
        "version": ver,
        "title": run_title,
        "date_info": date_info,
        "times": times,
        "globals": globals_data,
        "groups": th_groups,
    }


def export_csv(parsed: Dict, csv_path: Path) -> None:
    headers = ["TIME"]
    cols: List[List[float]] = [parsed["times"]]

    for gn, vals in parsed["globals"].items():
        if gn in ("IE", "KE", "HE", "CE", "CE_FRIC", "RKE", "EXT_WORK", "MASS", "DT", "W_PLAS"):
            headers.append(f"GLOBAL_{gn}")
            cols.append(vals)

    for grp in parsed["groups"]:
        for oid, _ in grp["objects"]:
            tag = f"{grp['type']}_{oid}"
            for vn, vals in grp["data"][oid].items():
                headers.append(f"{tag}_{vn}")
                cols.append(vals)

    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for i in range(len(parsed["times"])):
            w.writerow([f"{col[i]:.6g}" for col in cols])


def print_summary(parsed: Dict) -> None:
    times = parsed["times"]
    g = parsed["globals"]
    print("=" * 74)
    print(f"[T01 时间历程解析] {parsed['file']}")
    print("=" * 74)
    if not times:
        print("  (T01 尚无采样时间步)")
        return
    print(f"  Radioss 信息 : {parsed['date_info']} (Format {parsed['version']})")
    print(f"  采样点数量   : {len(times)} 点  |  时间范围: {times[0]:.3f} -> {times[-1]:.3f} ms")

    if "IE" in g and "KE" in g:
        ie_max = max(g["IE"])
        ie_t = times[g["IE"].index(ie_max)]
        ke_init = g["KE"][0]
        ke_min = min(g["KE"])
        ke_min_t = times[g["KE"].index(ke_min)]
        he_max = max(g["HE"]) if "HE" in g else 0.0
        ce_end = g["CE"][-1] if "CE" in g else 0.0
        ce_fric = g["CE_FRIC"][-1] if "CE_FRIC" in g else None
        ext_max = max(g["EXT_WORK"]) if "EXT_WORK" in g else 0.0
        print(f"  全局能量     : 初动能 KE0 = {ke_init:.1f} J | 最小动能 = {ke_min:.1f} J (@ {ke_min_t:.2f} ms)")
        print(f"                 峰值内能 IE_max = {ie_max:.1f} J (@ {ie_t:.2f} ms) | 步末内能 = {g['IE'][-1]:.1f} J")
        fric_txt = f" (其中摩擦耗散 {ce_fric:.1f} J)" if ce_fric is not None else ""
        print(f"                 沙漏能峰值 HE_max = {he_max:.1f} J ({he_max/ie_max*100 if ie_max else 0:.2f}% IE) | 接触能 CE = {ce_end:.1f} J{fric_txt} | 峰值外功 = {ext_max:.1f} J")

    print("-" * 74)
    for grp in parsed["groups"]:
        print(f"  输出组 [{grp['type']}] {grp['name']} (ID={grp['id']}, 对象数={len(grp['objects'])}):")
        for oid, oname in grp["objects"]:
            d = grp["data"][oid]
            label = f"Obj {oid}" + (f" ({oname})" if oname else "")
            if grp["type"] == "NODE":
                for axis in ("Z", "Y"):
                    if f"D{axis}" in d and max(abs(x) for x in d[f"D{axis}"]) > 1e-4:
                        dm = min(d[f"D{axis}"])
                        tm = times[d[f"D{axis}"].index(dm)]
                        print(f"    {label} [{axis}]: 最小位移 = {dm:.2f} mm (@ {tm:.2f} ms) | 步末 = {d[f'D{axis}'][-1]:.2f} mm")
            elif grp["type"] == "SPRING":
                fx_max = max(d["FX"])
                v_res = [math.hypot(d["FY"][k], d["FZ"][k]) for k in range(len(times))]
                v_max = max(v_res)
                t_v = times[v_res.index(v_max)]
                print(f"    {label}: 峰值拉力 FX_max = {fx_max:.2f} kN | 峰值剪力 V_max = {v_max:.2f} kN (@ {t_v:.2f} ms)")
            elif grp["type"] == "INTER":
                fn = [math.sqrt(d["FNX"][i]**2 + d["FNY"][i]**2 + d["FNZ"][i]**2) for i in range(len(times))]
                fn_max = max(fn)
                t_fn = times[fn.index(fn_max)]
                print(f"    {label}: 接触法向合力峰值 FN_max = {fn_max:.2f} kN (@ {t_fn:.2f} ms)")
            elif grp["type"] == "RBODY":
                ftot = [math.sqrt(d["FX"][i]**2 + d["FY"][i]**2 + d["FZ"][i]**2) for i in range(len(times))]
                f_max = max(ftot)
                t_f = times[ftot.index(f_max)]
                print(f"    {label}: 刚体合力峰值 F_max = {f_max:.2f} kN (@ {t_f:.2f} ms)")
    print("=" * 74)


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse Radioss T01 binary time-history file & export CSV.")
    parser.add_argument("t01_file", type=Path, help="Path to Radioss T01 file")
    parser.add_argument("--csv", type=Path, default=None, help="Optional CSV output path")
    args = parser.parse_args()

    parsed = parse_t01(args.t01_file)
    print_summary(parsed)
    if args.csv:
        export_csv(parsed, args.csv)
        print(f"[OK] Exported all curves -> {args.csv}")


if __name__ == "__main__":
    main()
