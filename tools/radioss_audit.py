#!/usr/bin/env python3
"""Radioss Starter/Engine/T01 diagnostic audit tool for forklift overhead guard models.

Analyzes Altair Radioss model decks (*_0000.rad, *_0001..*.rad) and binary T-files (*T01..*T10),
computing mesh quality/time-step metrics, mass scaling (both total and guard-only net),
energy balance, contact/boundary diagnostics, and generating summary JSON & plots.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import sys
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# Configure clean fonts on Windows without glyph warnings
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _parse_fixed_floats(line: str, widths: list[int]) -> list[str]:
    """Extract fixed-width fields from a Radioss card line."""
    fields: list[str] = []
    pos = 0
    for w in widths:
        fields.append(line[pos : pos + w].strip())
        pos += w
    return fields


def _to_float(val: str, default: float | None = None) -> float | None:
    if not val:
        return default
    try:
        return float(val)
    except ValueError:
        return default


def _to_int(val: str, default: int | None = None) -> int | None:
    if not val:
        return default
    try:
        return int(val)
    except ValueError:
        return default


def _read_lines_with_includes(rad_path: Path, _seen: set[Path] | None = None) -> list[str]:
    """Read a Radioss Starter deck and recursively expand any `#include <path>` directives."""
    if _seen is None:
        _seen = set()
    resolved = rad_path.resolve()
    if resolved in _seen or not resolved.exists():
        return []
    _seen.add(resolved)

    out_lines: list[str] = []
    with open(resolved, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            stripped = raw.strip()
            if stripped.lower().startswith("#include"):
                # Match: #include path/to/file.inc or #include "path with spaces/file.inc"
                m = re.match(r'^#include\s+(?:"([^"]+)"|\'([^\']+)\'|(\S+))', stripped, re.IGNORECASE)
                if m:
                    rel = m.group(1) or m.group(2) or m.group(3)
                    inc_path = (resolved.parent / rel) if not Path(rel).is_absolute() else Path(rel)
                    out_lines.extend(_read_lines_with_includes(inc_path, _seen))
                    continue
            out_lines.append(raw)
    return out_lines


def parse_starter(rad0_path: Path) -> dict[str, Any]:
    """Parse Radioss *_0000.rad starter deck (recursively expanding #include files) for mesh, props, mats, contacts, BCs, and loads."""
    lines = _read_lines_with_includes(rad0_path)

    nodes: dict[int, tuple[float, float, float]] = {}
    shells_by_part: dict[int, list[tuple[int, int, int, int]]] = {}
    trias_by_part: dict[int, list[tuple[int, int, int]]] = {}
    springs_by_part: dict[int, list[tuple[int, int]]] = {}
    parts: dict[int, dict[str, Any]] = {}
    props: dict[int, dict[str, Any]] = {}
    mats: dict[int, dict[str, Any]] = {}
    fails: list[dict[str, Any]] = []
    inters: list[dict[str, Any]] = []
    bcs_list: list[dict[str, Any]] = []
    rbodies: list[dict[str, Any]] = []
    gravs: list[dict[str, Any]] = []
    inivels: list[dict[str, Any]] = []
    impvels: list[dict[str, Any]] = []
    th_blocks: list[dict[str, Any]] = []
    begin_info: dict[str, Any] = {"runname": None, "invers": None, "input_units": None, "work_units": None}

    n = len(lines)
    i = 0
    while i < n:
        line = lines[i].rstrip("\r\n")
        if not line.startswith("/") or line.startswith("//"):
            i += 1
            continue

        # Collect block until next / or ## (note: ## can appear inside blocks; wait until next / keyword!)
        # Actually in Radioss starter, ##HWCOLOR / ##HMNAME / ##HMMOVE are comment lines that end a block or sit between cards.
        # Only lines starting with '/' start a new keyword!
        kw = line.strip()
        j = i + 1
        data_lines: list[str] = []
        while j < n:
            nxt = lines[j].rstrip("\r\n")
            if nxt.startswith("/") and not nxt.startswith("//"):
                break
            if not nxt.startswith("#"):
                data_lines.append(nxt)
            j += 1

        if kw == "/BEGIN":
            if len(data_lines) >= 4:
                begin_info["runname"] = data_lines[0].strip()
                begin_info["invers"] = data_lines[1].strip()
                begin_info["input_units"] = " ".join(data_lines[2].split())
                begin_info["work_units"] = " ".join(data_lines[3].split())
            i = j
            continue

        if kw == "/NODE":
            for dl in data_lines:
                if not dl.strip():
                    continue
                toks = dl.split()
                if len(toks) >= 4:
                    nid = int(toks[0])
                    nodes[nid] = (float(toks[1]), float(toks[2]), float(toks[3]))
                else:
                    flds = _parse_fixed_floats(dl, [10, 20, 20, 20])
                    nid = _to_int(flds[0])
                    if nid is not None:
                        nodes[nid] = (
                            _to_float(flds[1], 0.0) or 0.0,
                            _to_float(flds[2], 0.0) or 0.0,
                            _to_float(flds[3], 0.0) or 0.0,
                        )

        elif kw.startswith("/SHELL/"):
            pid = int(kw.split("/")[2])
            lst = shells_by_part.setdefault(pid, [])
            for dl in data_lines:
                if not dl.strip():
                    continue
                toks = dl.split()
                if len(toks) >= 5:
                    lst.append((int(toks[1]), int(toks[2]), int(toks[3]), int(toks[4])))

        elif kw.startswith("/SH3N/"):
            pid = int(kw.split("/")[2])
            lst = trias_by_part.setdefault(pid, [])
            for dl in data_lines:
                if not dl.strip():
                    continue
                toks = dl.split()
                if len(toks) >= 4:
                    lst.append((int(toks[1]), int(toks[2]), int(toks[3])))

        elif kw.startswith("/SPRING/"):
            pid = int(kw.split("/")[2])
            lst = springs_by_part.setdefault(pid, [])
            for dl in data_lines:
                if not dl.strip():
                    continue
                toks = dl.split()
                if len(toks) >= 3:
                    lst.append((int(toks[1]), int(toks[2])))

        elif kw.startswith("/PART/"):
            pid = int(kw.split("/")[2])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            flds = data_lines[1].split() if len(data_lines) > 1 else []
            parts[pid] = {
                "part_id": pid,
                "title": title,
                "prop_id": _to_int(flds[0]) if len(flds) > 0 else None,
                "mat_id": _to_int(flds[1]) if len(flds) > 1 else None,
                "thick_override": _to_float(flds[2]) if len(flds) > 2 else None,
            }

        elif kw.startswith("/PROP/SHELL/"):
            prid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            l1 = _parse_fixed_floats(data_lines[1], [10, 10, 10, 10, 10]) if len(data_lines) > 1 else []
            l3 = _parse_fixed_floats(data_lines[3], [10, 10, 20, 20, 10, 10, 10]) if len(data_lines) > 3 else []
            props[prid] = {
                "type": "SHELL",
                "prop_id": prid,
                "title": title,
                "Ishell": _to_int(l1[0]) if len(l1) > 0 else None,
                "Ismstr": _to_int(l1[1]) if len(l1) > 1 else None,
                "N": _to_int(l3[0]) if len(l3) > 0 else None,
                "Thick": _to_float(l3[2]) if len(l3) > 2 else None,
                "Ithick": _to_int(l3[5]) if len(l3) > 5 else None,
                "Iplas": _to_int(l3[6]) if len(l3) > 6 else None,
            }

        elif kw.startswith("/PROP/SPR_BEAM/"):
            prid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            l1 = _parse_fixed_floats(data_lines[1], [20, 20, 10, 10, 10, 10, 10, 10]) if len(data_lines) > 1 else []
            l2 = _parse_fixed_floats(data_lines[2], [20, 20, 20, 20, 20]) if len(data_lines) > 2 else []
            l5 = _parse_fixed_floats(data_lines[5], [20, 20, 20, 20, 20]) if len(data_lines) > 5 else []
            l8 = _parse_fixed_floats(data_lines[8], [20, 20, 20, 20, 20]) if len(data_lines) > 8 else []
            l11 = _parse_fixed_floats(data_lines[11], [20, 20, 20, 20, 20]) if len(data_lines) > 11 else []
            props[prid] = {
                "type": "SPR_BEAM",
                "prop_id": prid,
                "title": title,
                "Mass": _to_float(l1[0]) if len(l1) > 0 else None,
                "Inertia": _to_float(l1[1]) if len(l1) > 1 else None,
                "Ifail": _to_int(l1[5]) if len(l1) > 5 else None,
                "Ifail2": _to_int(l1[7]) if len(l1) > 7 else None,
                "K1": _to_float(l2[0]) if len(l2) > 0 else None,
                "K2": _to_float(l5[0]) if len(l5) > 0 else None,
                "K3": _to_float(l8[0]) if len(l8) > 0 else None,
                "K4": _to_float(l11[0]) if len(l11) > 0 else None,
            }

        elif kw.startswith("/MAT/PLAS_JOHNS/"):
            mid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            rho = _to_float(data_lines[1].strip()) if len(data_lines) > 1 else None
            l2 = _parse_fixed_floats(data_lines[2], [20, 20, 10]) if len(data_lines) > 2 else []
            l3 = _parse_fixed_floats(data_lines[3], [20, 20, 20, 20, 20]) if len(data_lines) > 3 else []
            l4 = _parse_fixed_floats(data_lines[4], [20, 20, 10, 10, 20, 20]) if len(data_lines) > 4 else []
            mats[mid] = {
                "type": "PLAS_JOHNS",
                "mat_id": mid,
                "title": title,
                "RHO_I": rho,
                "E": _to_float(l2[0]) if len(l2) > 0 else None,
                "Nu": _to_float(l2[1]) if len(l2) > 1 else None,
                "Iflag": _to_int(l2[2]) if len(l2) > 2 else None,
                "SIG_Y": _to_float(l3[0]) if len(l3) > 0 else None,
                "UTS": _to_float(l3[1]) if len(l3) > 1 else None,
                "EUTS": _to_float(l3[2]) if len(l3) > 2 else None,
                "EPS_p_max": _to_float(l3[3]) if len(l3) > 3 else None,
                "c_strain_rate": _to_float(l4[0]) if len(l4) > 0 else None,
                "EPS_DOT_0": _to_float(l4[1]) if len(l4) > 1 else None,
            }

        elif kw.startswith("/MAT/ELAST/"):
            mid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            rho = _to_float(data_lines[1].strip()) if len(data_lines) > 1 else None
            l2 = _parse_fixed_floats(data_lines[2], [20, 20]) if len(data_lines) > 2 else []
            mats[mid] = {
                "type": "ELAST",
                "mat_id": mid,
                "title": title,
                "RHO_I": rho,
                "E": _to_float(l2[0]) if len(l2) > 0 else None,
                "Nu": _to_float(l2[1]) if len(l2) > 1 else None,
            }

        elif kw.startswith("/FAIL/"):
            fails.append({"card": kw, "raw": data_lines})

        elif kw.startswith("/INTER/TYPE2/"):
            iid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            flds = _parse_fixed_floats(data_lines[1], [10, 10, 10, 10, 10, 10, 10, 20]) if len(data_lines) > 1 else []
            inters.append({
                "type": "TYPE2",
                "id": iid,
                "title": title,
                "grnod_id": _to_int(flds[0]) if len(flds) > 0 else None,
                "surf_id": _to_int(flds[1]) if len(flds) > 1 else None,
                "Ignore": _to_int(flds[2]) if len(flds) > 2 else None,
                "Spotflag": _to_int(flds[3]) if len(flds) > 3 else None,
                "dsearch": _to_float(flds[7]) if len(flds) > 7 else None,
            })

        elif kw.startswith("/INTER/TYPE7/"):
            iid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            l1 = _parse_fixed_floats(data_lines[1], [10, 10, 10, 10, 10, 10, 10, 10]) if len(data_lines) > 1 else []
            l4 = _parse_fixed_floats(data_lines[4], [20, 20, 20, 20, 20]) if len(data_lines) > 4 else []
            inters.append({
                "type": "TYPE7",
                "id": iid,
                "title": title,
                "slav_id": _to_int(l1[0]) if len(l1) > 0 else None,
                "mast_id": _to_int(l1[1]) if len(l1) > 1 else None,
                "Istf": _to_int(l1[2]) if len(l1) > 2 else None,
                "Fric": _to_float(l4[1]) if len(l4) > 1 else None,
            })

        elif kw.startswith("/INTER/TYPE24/"):
            iid = int(kw.split("/")[3])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            l1 = _parse_fixed_floats(data_lines[1], [10, 10, 10, 10, 10, 10, 10]) if len(data_lines) > 1 else []
            l4 = _parse_fixed_floats(data_lines[4], [20, 20, 20, 20, 20]) if len(data_lines) > 4 else []
            inters.append({
                "type": "TYPE24",
                "id": iid,
                "title": title,
                "surf_id1": _to_int(l1[0]) if len(l1) > 0 else None,
                "surf_id2": _to_int(l1[1]) if len(l1) > 1 else None,
                "Istf": _to_int(l1[2]) if len(l1) > 2 else None,
                "Stfac": _to_float(l4[0]) if len(l4) > 0 else None,
                "Fric": _to_float(l4[1]) if len(l4) > 1 else None,
            })

        elif kw.startswith("/BCS/"):
            bid = int(kw.split("/")[2])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            flds = data_lines[1].split() if len(data_lines) > 1 else []
            bcs_list.append({
                "id": bid,
                "title": title,
                "Tra": flds[0] if len(flds) > 0 else "",
                "Rot": flds[1] if len(flds) > 1 else "",
                "grnod_id": _to_int(flds[3]) if len(flds) > 3 else None,
            })

        elif kw.startswith("/RBODY/"):
            rid = int(kw.split("/")[2])
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            flds = _parse_fixed_floats(data_lines[1], [10, 10, 10, 10, 20, 10, 10, 10, 10]) if len(data_lines) > 1 else []
            rbodies.append({
                "id": rid,
                "title": title,
                "master_node": _to_int(flds[0]) if len(flds) > 0 else None,
                "added_mass": _to_float(flds[4], 0.0) or 0.0 if len(flds) > 4 else 0.0,
                "grnd_id": _to_int(flds[5]) if len(flds) > 5 else None,
            })

        elif kw.startswith("/GRAV/"):
            gravs.append({"card": kw, "raw": data_lines})

        elif kw.startswith("/INIVEL/"):
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            flds = data_lines[1].split() if len(data_lines) > 1 else []
            inivels.append({
                "card": kw,
                "title": title,
                "Vx": _to_float(flds[0], 0.0) if len(flds) > 0 else 0.0,
                "Vy": _to_float(flds[1], 0.0) if len(flds) > 1 else 0.0,
                "Vz": _to_float(flds[2], 0.0) if len(flds) > 2 else 0.0,
                "grnod_id": _to_int(flds[3]) if len(flds) > 3 else None,
            })

        elif kw.startswith("/IMPVEL/"):
            title = data_lines[0].strip() if len(data_lines) > 0 else ""
            l1 = _parse_fixed_floats(data_lines[1], [10, 10, 10, 10, 10, 10, 10]) if len(data_lines) > 1 else []
            l2 = _parse_fixed_floats(data_lines[2], [20, 20, 20, 20]) if len(data_lines) > 2 else []
            impvels.append({
                "card": kw,
                "title": title,
                "funct_id": _to_int(l1[0]) if len(l1) > 0 else None,
                "dir": l1[1] if len(l1) > 1 else "",
                "grnod_id": _to_int(l1[4]) if len(l1) > 4 else None,
                "Scale_y": _to_float(l2[1]) if len(l2) > 1 else None,
                "Tstart": _to_float(l2[2]) if len(l2) > 2 else None,
                "Tstop": _to_float(l2[3]) if len(l2) > 3 else None,
            })

        elif kw.startswith("/TH/"):
            th_blocks.append({"card": kw, "raw": data_lines})

        i = j

    # Compute mesh quality, edge lengths, area, and mass per part using NumPy
    all_min_edges: list[np.ndarray] = []
    all_aspect_ratios: list[np.ndarray] = []
    part_stats: list[dict[str, Any]] = []

    for pid, pinfo in sorted(parts.items()):
        quads = shells_by_part.get(pid, [])
        trias = trias_by_part.get(pid, [])
        springs = springs_by_part.get(pid, [])
        prop = props.get(pinfo["prop_id"] or -1, {})
        mat = mats.get(pinfo["mat_id"] or -1, {})
        thick = pinfo["thick_override"] if pinfo["thick_override"] is not None else prop.get("Thick")
        rho = mat.get("RHO_I")

        area_total = 0.0
        min_edge_part = None
        if quads:
            arr = np.array([[nodes[a], nodes[b], nodes[c], nodes[d]] for a, b, c, d in quads], dtype=np.float64)
            e01 = np.linalg.norm(arr[:, 1] - arr[:, 0], axis=1)
            e12 = np.linalg.norm(arr[:, 2] - arr[:, 1], axis=1)
            e23 = np.linalg.norm(arr[:, 3] - arr[:, 2], axis=1)
            e30 = np.linalg.norm(arr[:, 0] - arr[:, 3], axis=1)
            edges = np.stack([e01, e12, e23, e30], axis=1)
            lmin = edges.min(axis=1)
            lmax = edges.max(axis=1)
            all_min_edges.append(lmin)
            all_aspect_ratios.append(lmax / np.maximum(lmin, 1e-9))
            # Quad area = 0.5 * |d1 x d2|
            d1 = arr[:, 2] - arr[:, 0]
            d2 = arr[:, 3] - arr[:, 1]
            q_areas = 0.5 * np.linalg.norm(np.cross(d1, d2), axis=1)
            area_total += float(q_areas.sum())
            min_edge_part = float(lmin.min())

        if trias:
            arr = np.array([[nodes[a], nodes[b], nodes[c]] for a, b, c in trias], dtype=np.float64)
            e01 = np.linalg.norm(arr[:, 1] - arr[:, 0], axis=1)
            e12 = np.linalg.norm(arr[:, 2] - arr[:, 1], axis=1)
            e20 = np.linalg.norm(arr[:, 0] - arr[:, 2], axis=1)
            edges = np.stack([e01, e12, e20], axis=1)
            lmin = edges.min(axis=1)
            lmax = edges.max(axis=1)
            all_min_edges.append(lmin)
            all_aspect_ratios.append(lmax / np.maximum(lmin, 1e-9))
            t_areas = 0.5 * np.linalg.norm(np.cross(arr[:, 1] - arr[:, 0], arr[:, 2] - arr[:, 0]), axis=1)
            area_total += float(t_areas.sum())
            tmin = float(lmin.min())
            min_edge_part = tmin if min_edge_part is None else min(min_edge_part, tmin)

        est_mass = None
        if area_total > 0 and thick is not None and rho is not None:
            est_mass = area_total * thick * rho

        part_stats.append({
            "part_id": pid,
            "title": pinfo["title"],
            "prop_id": pinfo["prop_id"],
            "mat_id": pinfo["mat_id"],
            "thick_mm": thick,
            "n_quads": len(quads),
            "n_trias": len(trias),
            "n_springs": len(springs),
            "area_mm2": round(area_total, 2),
            "est_shell_mass_kg": round(est_mass, 4) if est_mass is not None else None,
            "min_edge_mm": round(min_edge_part, 4) if min_edge_part is not None else None,
        })

    min_edges_cat = np.concatenate(all_min_edges) if all_min_edges else np.array([])
    ar_cat = np.concatenate(all_aspect_ratios) if all_aspect_ratios else np.array([])

    # Compute steel sound speed c = sqrt(E / (rho * (1 - nu^2)))
    # In kg-mm-ms units: E=212 GPa=212 kN/mm^2, rho=7.86e-6 kg/mm^3 -> E/rho [mm^2/ms^2]
    steel_c_mm_per_ms = math.sqrt(212.0 / (7.86e-6 * (1.0 - 0.288**2)))
    dt_nat_min_ms = float(0.9 * min_edges_cat.min() / steel_c_mm_per_ms) if len(min_edges_cat) else 0.0
    dt_nat_p05_ms = float(0.9 * np.percentile(min_edges_cat, 5) / steel_c_mm_per_ms) if len(min_edges_cat) else 0.0

    bins = [0, 2, 4, 6, 8, 9.64, 12, 1e9]
    bin_labels = ["<2mm", "2-4mm", "4-6mm", "6-8mm", "8-9.64mm", "9.64-12mm", ">12mm"]
    hist_counts, _ = np.histogram(min_edges_cat, bins=bins)
    total_shells = int(len(min_edges_cat))
    edge_dist = {
        lbl: {"count": int(cnt), "pct": round(100.0 * int(cnt) / max(total_shells, 1), 2)}
        for lbl, cnt in zip(bin_labels, hist_counts)
    }

    # Deformable guard vs rigid impactor mesh summary
    return {
        "file": str(rad0_path),
        "begin_info": begin_info,
        "n_nodes": len(nodes),
        "n_quads": sum(len(v) for v in shells_by_part.values()),
        "n_trias": sum(len(v) for v in trias_by_part.values()),
        "n_springs": sum(len(v) for v in springs_by_part.values()),
        "total_shell_elems": total_shells,
        "min_edge_mm": round(float(min_edges_cat.min()), 4) if total_shells else None,
        "p01_edge_mm": round(float(np.percentile(min_edges_cat, 1)), 4) if total_shells else None,
        "p05_edge_mm": round(float(np.percentile(min_edges_cat, 5)), 4) if total_shells else None,
        "median_edge_mm": round(float(np.median(min_edges_cat)), 4) if total_shells else None,
        "max_edge_mm": round(float(min_edges_cat.max()), 4) if total_shells else None,
        "max_aspect_ratio": round(float(ar_cat.max()), 2) if len(ar_cat) else None,
        "steel_wave_speed_mm_ms": round(steel_c_mm_per_ms, 2),
        "dt_nat_min_ms": round(dt_nat_min_ms, 6),
        "dt_nat_p05_ms": round(dt_nat_p05_ms, 6),
        "edge_length_dist": edge_dist,
        "elems_below_9p64mm": int(np.sum(min_edges_cat < 9.64)),
        "elems_below_9p64mm_pct": round(100.0 * int(np.sum(min_edges_cat < 9.64)) / max(total_shells, 1), 2),
        "parts": part_stats,
        "props": list(props.values()),
        "mats": list(mats.values()),
        "fails": fails,
        "inters": inters,
        "bcs": bcs_list,
        "n_rbodies": len(rbodies),
        "rbodies_with_added_mass": [r for r in rbodies if r["added_mass"] > 0],
        "inivels": inivels,
        "n_impvels": len(impvels),
        "impvels": impvels,
        "th_blocks": th_blocks,
        "_min_edges_raw": min_edges_cat,
    }


def parse_engines(model_dir: Path, prefix: str) -> list[dict[str, Any]]:
    """Parse all *_0001.rad .. *_0010.rad engine files in sequence."""
    eng_files = sorted(model_dir.glob(f"{prefix}_00[0-9][0-9].rad"))
    eng_files = [p for p in eng_files if not p.name.endswith("_0000.rad")]
    results = []
    for ef in eng_files:
        with open(ef, "r", encoding="utf-8", errors="ignore") as f:
            lines = [l.rstrip("\r\n") for l in f]
        info: dict[str, Any] = {"file": ef.name, "vers": None, "run_no": None, "t_stop": None,
                                "dt_noda_cst": None, "adyrel_tstart": None, "tfile_dt": None, "anim_dt": None}
        for idx, l in enumerate(lines):
            if l.startswith("/VERS/"):
                info["vers"] = l.split("/")[2].strip()
            elif l.startswith("/RUN/"):
                parts = l.strip("/").split("/")
                info["run_no"] = int(parts[2]) if len(parts) > 2 else None
                if idx + 1 < len(lines):
                    info["t_stop"] = _to_float(lines[idx + 1].strip())
            elif l.startswith("/DT/NODA/CST"):
                if idx + 1 < len(lines):
                    toks = lines[idx + 1].split()
                    if len(toks) >= 2:
                        info["dt_noda_cst"] = {"scale": float(toks[0]), "dt_min": float(toks[1])}
            elif l.startswith("/ADYREL"):
                if idx + 1 < len(lines):
                    info["adyrel_tstart"] = _to_float(lines[idx + 1].strip())
            elif l.startswith("/TFILE"):
                if idx + 1 < len(lines):
                    info["tfile_dt"] = _to_float(lines[idx + 1].strip())
            elif l.startswith("/ANIM/DT"):
                if idx + 1 < len(lines):
                    toks = lines[idx + 1].split()
                    if len(toks) >= 2:
                        info["anim_dt"] = float(toks[1])
        results.append(info)
    return results


def parse_tfile(t_path: Path) -> dict[str, Any]:
    """Parse binary Radioss T-file (*T01..*T10) across Radioss 2022 (12 globals) & 2026 (22 globals)."""
    from parse_t01 import parse_t01

    parsed = parse_t01(t_path)
    t_arr = np.array(parsed["times"], dtype=np.float64)
    n = len(t_arr)
    g = parsed["globals"]

    def _col(name: str) -> np.ndarray:
        return np.array(g[name], dtype=np.float64) if name in g else np.zeros(n, dtype=np.float64)

    # Channel mapping verified by energy closure on both Radioss 2022 & 2026:
    # 0:IE, 1:KE, 2:XMOM, 3:YMOM, 4:ZMOM, 5:MASS, 6:DT, 7:RKE, 8:EXT_WORK, 9:HE, 10:CE
    return {
        "file": t_path.name,
        "solver_banner": parsed["date_info"],
        "n_steps": n,
        "t": t_arr,
        "IE": _col("IE"),
        "KE": _col("KE"),
        "XMOM": _col("XMOM"),
        "YMOM": _col("YMOM"),
        "ZMOM": _col("ZMOM"),
        "MASS": _col("MASS"),
        "DT": _col("DT"),
        "RKE": _col("RKE"),
        "EW": _col("EXT_WORK"),
        "HE": _col("HE"),
        "CE": _col("CE"),
        "CE_FRIC": _col("CE_FRIC"),
    }


def _find_prefix_and_tfiles(model_dir: Path) -> tuple[Path, str, list[Path]]:
    starters = sorted(model_dir.glob("*_0000.rad"))
    if not starters:
        raise FileNotFoundError(f"No *_0000.rad found in {model_dir}")
    rad0 = starters[0]
    prefix = rad0.name.replace("_0000.rad", "")
    tfiles = sorted(model_dir.glob(f"{prefix}T[0-9][0-9]"))
    return rad0, prefix, tfiles


def analyze_chongji(model_dir: Path, fig_dir: Path) -> dict[str, Any]:
    rad0, prefix, tfiles = _find_prefix_and_tfiles(model_dir)
    if not tfiles:
        raise FileNotFoundError(f"No {prefix}T01 found in {model_dir}. Solve the model first or pass --starter-only.")
    starter = parse_starter(rad0)
    engines = parse_engines(model_dir, prefix)
    t01 = parse_tfile(tfiles[0])

    t = t01["t"]
    ie, ke, rke, ew, ce, he = t01["IE"], t01["KE"], t01["RKE"], t01["EW"], t01["CE"], t01["HE"]
    mass = t01["MASS"]
    e0 = float(ie[0] + ke[0] + rke[0])

    # Impactor mass from /RBODY/96785 + PART 93 shell mass
    part93 = next((p for p in starter["parts"] if p["part_id"] == 93), None)
    imp_shell_mass = part93["est_shell_mass_kg"] if part93 and part93["est_shell_mass_kg"] else 0.0
    rbody_added = sum(r["added_mass"] for r in starter["rbodies_with_added_mass"])
    impactor_mass_kg = round(imp_shell_mass + rbody_added, 2)
    spring_mass_kg = sum(
        (p["n_springs"] * next((pr["Mass"] or 0.0 for pr in starter["props"] if pr["prop_id"] == p["prop_id"]), 0.0))
        for p in starter["parts"] if p["n_springs"] > 0
    )
    raw_guard_mass_kg = sum(
        (p["est_shell_mass_kg"] or 0.0) for p in starter["parts"] if p["part_id"] != 93
    ) + spring_mass_kg
    m0 = float(mass[0])
    m_end = float(mass[-1])
    guard_m0_kg = m0 - impactor_mass_kg
    cycle0_dm = guard_m0_kg - raw_guard_mass_kg
    dm = m_end - m0
    total_guard_dm = (m_end - impactor_mass_kg) - raw_guard_mass_kg

    # Energy error definitions:
    # Radioss standard printed ERR excludes contact friction dissipation: (IE + KE + RKE - E0 - EW) / denom
    # Full physical energy balance including contact/friction energy CE (ch10): (IE + KE + RKE + CE - E0 - EW) / denom
    denom = max(e0, float(ie.max()))
    err_no_he_pct = 100.0 * (ie + ke + rke - e0 - ew) / denom
    err_with_he_pct = 100.0 * (ie + ke + rke + ce - e0 - ew) / denom

    # Detect rebound separation & KE plateau (where |d(KE)/dt| stays tiny and KE ~ const)
    idx_ke_min = int(np.argmin(ke))
    t_ke_min = float(t[idx_ke_min])
    idx_ie_max = int(np.argmax(ie))
    t_ie_max = float(t[idx_ie_max])
    # Check when KE reaches within 2% of its final value after t_ke_min
    ke_end = float(ke[-1])
    post_min = np.where((t > t_ke_min) & (np.abs(ke - ke_end) < 0.02 * max(ke_end, 1.0)))[0]
    t_rebound_steady = float(t[post_min[0]]) if len(post_min) else float(t[-1])

    idx_200 = int(np.argmin(np.abs(t - 200.0)))

    dt_cfg = engines[0].get("dt_noda_cst") if engines else None
    dt_min = dt_cfg["dt_min"] if dt_cfg else 0.0016
    scale = dt_cfg["scale"] if dt_cfg else 0.9
    l_crit = dt_min * starter["steel_wave_speed_mm_ms"] / scale
    edges_raw = starter["_min_edges_raw"]
    below_cnt = int(np.sum(edges_raw < l_crit)) if len(edges_raw) else 0
    below_pct = round(100.0 * below_cnt / max(starter["total_shell_elems"], 1), 2)

    # Plot diagnostic figure
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), dpi=160)
    fig.suptitle(f"{model_dir.name} Impact Drop Test - Radioss Model & T01 Audit", fontsize=13, fontweight="bold")

    ax = axes[0, 0]
    ax.plot(t, ie / 1000.0, label="IE (Internal)", lw=1.8)
    ax.plot(t, ke / 1000.0, label="KE (Kinetic)", lw=1.8)
    ax.plot(t, he / 1000.0, label="HE (Hourglass, ch9)", lw=1.5)
    ax.plot(t, ce / 1000.0, label="CE (Contact/Fric, ch10)", lw=1.3)
    ax.plot(t, ew / 1000.0, label="EW (Ext. Work)", lw=1.3, ls="--")
    ax.axvline(t_rebound_steady, color="gray", ls=":", lw=1.2, label=f"Rebound steady ~{t_rebound_steady:.0f} ms")
    ax.set_title(f"Global Energy Time History (0 - {t[-1]:.0f} ms)")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("Energy [kJ]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="right")

    ax = axes[0, 1]
    ax.plot(t, err_no_he_pct, label="Radioss ERR (excl. Contact Fric)", lw=1.7, color="#d62728")
    ax.plot(t, err_with_he_pct, label="Full Balance Residual (incl. CE)", lw=1.7, color="#1f77b4")
    ax.axhline(-5.0, color="orange", ls="--", lw=1.0, label="Red line (+/-5%)")
    ax.axhline(5.0, color="orange", ls="--", lw=1.0)
    if t[-1] >= 200.0:
        ax.axvline(200.0, color="gray", ls=":", lw=1.1, label=f"t=200 ms (Full res={err_with_he_pct[idx_200]:.2f}%)")
    ax.set_title(f"Energy Balance Error Over {t[-1]:.0f} ms")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("Energy Error [%]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    dm_series = mass - m0
    ax.plot(t, 100.0 * dm_series / m0, label=f"Total Mass Scaling vs M0 ({100*dm/m0:.2f}%)", lw=1.8)
    ax.plot(t, 100.0 * dm_series / guard_m0_kg, label=f"Guard Runtime Scaling vs M0 ({100*dm/guard_m0_kg:.2f}%)", lw=1.8, color="#d62728")
    ax.axhline(2.0, color="orange", ls="--", lw=1.1, label="Red line: Total < 2%")
    ax.axhline(5.0, color="purple", ls="--", lw=1.1, label="Red line: Guard/Local < 5%")
    ax.set_title(f"Mass Scaling (DT_min={dt_min} ms; Cycle-0 +{cycle0_dm:.1f} kg)")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("Added Mass [%]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1, 1]
    ax.hist(edges_raw[edges_raw <= 25.0], bins=25, color="#4c72b0", edgecolor="white", alpha=0.85)
    ax.axvline(l_crit, color="#d62728", ls="--", lw=1.6, label=f"L_crit={l_crit:.2f} mm ({below_pct:.1f}% below)")
    ax.set_title(f"Shell Min-Edge Distribution (N={starter['total_shell_elems']}, min={starter['min_edge_mm']} mm)")
    ax.set_xlabel("Element Min Edge Length [mm]")
    ax.set_ylabel("Element Count")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    fig_name = f"{model_dir.name}_audit.png"
    fig.tight_layout()
    fig.savefig(fig_dir / fig_name, dpi=160)
    plt.close(fig)

    starter_clean = {k: v for k, v in starter.items() if k != "_min_edges_raw"}
    return {
        "starter": starter_clean,
        "engines": engines,
        "t01_summary": {
            "solver_banner": t01["solver_banner"],
            "n_steps": t01["n_steps"],
            "t_end_ms": round(float(t[-1]), 3),
            "m0_kg": round(m0, 3),
            "impactor_mass_kg": impactor_mass_kg,
            "raw_guard_mass_kg": round(raw_guard_mass_kg, 3),
            "guard_m0_kg": round(guard_m0_kg, 3),
            "cycle0_added_mass_kg": round(cycle0_dm, 3),
            "m_end_kg": round(m_end, 3),
            "added_mass_kg": round(dm, 3),
            "total_guard_added_mass_kg": round(total_guard_dm, 3),
            "total_mass_scaling_pct": round(100.0 * dm / m0, 3),
            "guard_net_mass_scaling_pct": round(100.0 * dm / guard_m0_kg, 3),
            "total_guard_added_mass_vs_raw_pct": round(100.0 * total_guard_dm / raw_guard_mass_kg, 2),
            "E0_J": round(e0, 2),
            "IE_max_J": round(float(ie.max()), 2),
            "t_IE_max_ms": round(t_ie_max, 2),
            "IE_end_J": round(float(ie[-1]), 2),
            "KE_min_J": round(float(ke.min()), 2),
            "t_KE_min_ms": round(t_ke_min, 2),
            "KE_end_J": round(ke_end, 2),
            "t_rebound_steady_ms": round(t_rebound_steady, 2),
            "EW_end_J": round(float(ew[-1]), 2),
            "CE_max_J": round(float(ce.max()), 2),
            "CE_end_J": round(float(ce[-1]), 2),
            "HE_end_J": round(float(he[-1]), 2),
            "HE_over_IEmax_pct": round(100.0 * float(he[-1]) / float(ie.max()), 2),
            "CE_over_IEmax_pct": round(100.0 * float(ce.max()) / float(ie.max()), 2),
            "energy_err_no_HE_at_200ms_pct": round(float(err_no_he_pct[idx_200]), 2),
            "energy_err_with_HE_at_200ms_pct": round(float(err_with_he_pct[idx_200]), 2),
            "energy_err_no_HE_end_pct": round(float(err_no_he_pct[-1]), 2),
            "energy_err_with_HE_end_pct": round(float(err_with_he_pct[-1]), 2),
        },
    }


def analyze_dongzai(model_dir: Path, fig_dir: Path) -> dict[str, Any]:
    rad0, prefix, tfiles = _find_prefix_and_tfiles(model_dir)
    if not tfiles:
        raise FileNotFoundError(f"No {prefix}T01..T10 found in {model_dir}. Solve the model first or pass --starter-only.")
    starter = parse_starter(rad0)
    engines = parse_engines(model_dir, prefix)

    # Impactor mass: 10 cubes * 45 kg (RBODY added mass 44.178 * 10 + shell box mass ~ 8.22)
    cube_shell_mass = sum(
        (p["est_shell_mass_kg"] or 0.0) for p in starter["parts"] if p["part_id"] in range(8, 18)
    )
    rbody_added = sum(r["added_mass"] for r in starter["rbodies_with_added_mass"])
    impactor_total_mass_kg = round(cube_shell_mass + rbody_added, 2)
    spring_mass_kg = sum(
        (p["n_springs"] * next((pr["Mass"] or 0.0 for pr in starter["props"] if pr["prop_id"] == p["prop_id"]), 0.0))
        for p in starter["parts"] if p["n_springs"] > 0
    )
    raw_guard_mass_kg = sum(
        (p["est_shell_mass_kg"] or 0.0) for p in starter["parts"] if p["part_id"] not in range(8, 18)
    ) + spring_mass_kg

    t_files = [parse_tfile(tp) for tp in tfiles]

    t_all = np.concatenate([tf["t"] for tf in t_files])
    ie_all = np.concatenate([tf["IE"] for tf in t_files])
    ke_all = np.concatenate([tf["KE"] for tf in t_files])
    rke_all = np.concatenate([tf["RKE"] for tf in t_files])
    ew_all = np.concatenate([tf["EW"] for tf in t_files])
    ce_all = np.concatenate([tf["CE"] for tf in t_files])
    he_all = np.concatenate([tf["HE"] for tf in t_files])
    mass_all = np.concatenate([tf["MASS"] for tf in t_files])

    m0 = float(mass_all[0])
    m_end = float(mass_all[-1])
    guard_m0_kg = m0 - impactor_total_mass_kg
    cycle0_dm = guard_m0_kg - raw_guard_mass_kg
    dm = m_end - m0
    total_guard_dm = (m_end - impactor_total_mass_kg) - raw_guard_mass_kg

    drop_summaries = []
    for idx, tf in enumerate(t_files, start=1):
        eng = engines[idx - 1] if idx - 1 < len(engines) else {}
        drop_summaries.append({
            "drop": idx,
            "t_start_ms": round(float(tf["t"][0]), 2),
            "t_end_ms": round(float(tf["t"][-1]), 2),
            "vers": eng.get("vers"),
            "adyrel_tstart": eng.get("adyrel_tstart"),
            "KE_start_J": round(float(tf["KE"][0]), 2),
            "KE_max_J": round(float(tf["KE"].max()), 2),
            "KE_end_J": round(float(tf["KE"][-1]), 4),
            "IE_start_J": round(float(tf["IE"][0]), 2),
            "IE_max_J": round(float(tf["IE"].max()), 2),
            "IE_end_J": round(float(tf["IE"][-1]), 2),
            "CE_max_J": round(float(tf["CE"].max()), 2),
            "HE_end_J": round(float(tf["HE"][-1]), 2),
            "mass_start_kg": round(float(tf["MASS"][0]), 3),
            "mass_end_kg": round(float(tf["MASS"][-1]), 3),
        })

    dt_cfg = engines[0].get("dt_noda_cst") if engines else None
    dt_min = dt_cfg["dt_min"] if dt_cfg else 0.0016
    scale = dt_cfg["scale"] if dt_cfg else 0.9
    l_crit = dt_min * starter["steel_wave_speed_mm_ms"] / scale
    edges_raw = starter["_min_edges_raw"]
    below_cnt = int(np.sum(edges_raw < l_crit)) if len(edges_raw) else 0
    below_pct = round(100.0 * below_cnt / max(starter["total_shell_elems"], 1), 2)

    # Plot diagnostic figure
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), dpi=160)
    fig.suptitle(f"{model_dir.name} Dynamic Test 10x45kg - Radioss Model & T01-T10 Audit", fontsize=13, fontweight="bold")

    ax = axes[0, 0]
    ax.plot(t_all, ie_all / 1000.0, label="IE (Cumulative Internal)", lw=1.6)
    ax.plot(t_all, ke_all / 1000.0, label="KE (Kinetic)", lw=1.2)
    ax.plot(t_all, he_all / 1000.0, label="HE / Num.Stab (ch10)", lw=1.4)
    ax.plot(t_all, ce_all / 1000.0, label="CE (Contact, ch9)", lw=1.1)
    ax.set_title("10-Drop Stitched Energy Time History (0 - 1100 ms)")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("Energy [kJ]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[0, 1]
    drops_x = [d["drop"] for d in drop_summaries]
    ke_end_list = [d["KE_end_J"] for d in drop_summaries]
    he_inc = [drop_summaries[0]["HE_end_J"]] + [
        drop_summaries[k]["HE_end_J"] - drop_summaries[k - 1]["HE_end_J"] for k in range(1, 10)
    ]
    ax2 = ax.twinx()
    b1 = ax.bar([x - 0.18 for x in drops_x], he_inc, width=0.35, color="#ff7f0e", alpha=0.85, label="Delta HE per drop [J]")
    b2 = ax2.bar([x + 0.18 for x in drops_x], ke_end_list, width=0.35, color="#1f77b4", alpha=0.85, label="Residual KE at end [J]")
    ax.set_title("Per-Drop Numerical Loss (HE) & Post-ADYREL Residual KE")
    ax.set_xlabel("Drop Number (1..10)")
    ax.set_ylabel("Delta HE [J]", color="#ff7f0e")
    ax2.set_ylabel("Residual KE [J]", color="#1f77b4")
    ax.set_xticks(drops_x)
    ax.grid(True, alpha=0.3)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, fontsize=8, loc="upper right")

    ax = axes[1, 0]
    dm_series = mass_all - m0
    ax.plot(t_all, 100.0 * dm_series / m0, label=f"Total Mass Scaling vs M0 ({100*dm/m0:.2f}%)", lw=1.8)
    ax.plot(t_all, 100.0 * dm_series / guard_m0_kg, label=f"Guard Runtime Scaling vs M0 ({100*dm/guard_m0_kg:.2f}%)", lw=1.8, color="#d62728")
    ax.axhline(2.0, color="orange", ls="--", lw=1.1, label="Red line: Total < 2%")
    ax.axhline(5.0, color="purple", ls="--", lw=1.1, label="Red line: Guard/Local < 5%")
    ax.set_title(f"Mass Scaling Across 10 Drops (Cycle-0 +{cycle0_dm:.1f} kg)")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("Added Mass [%]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1, 1]
    ax.hist(edges_raw[edges_raw <= 25.0], bins=25, color="#4c72b0", edgecolor="white", alpha=0.85)
    ax.axvline(l_crit, color="#d62728", ls="--", lw=1.6, label=f"L_crit={l_crit:.2f} mm ({below_pct:.1f}% below)")
    ax.set_title(f"Shell Min-Edge Distribution (N={starter['total_shell_elems']}, min={starter['min_edge_mm']} mm)")
    ax.set_xlabel("Element Min Edge Length [mm]")
    ax.set_ylabel("Element Count")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    fig_name = f"{model_dir.name}_audit.png"
    fig.tight_layout()
    fig.savefig(fig_dir / fig_name, dpi=160)
    plt.close(fig)

    starter_clean = {k: v for k, v in starter.items() if k != "_min_edges_raw"}
    return {
        "starter": starter_clean,
        "engines": engines,
        "t01_t10_summary": {
            "solver_banner": t_files[0]["solver_banner"],
            "m0_kg": round(m0, 3),
            "impactor_total_mass_kg": impactor_total_mass_kg,
            "raw_guard_mass_kg": round(raw_guard_mass_kg, 3),
            "guard_m0_kg": round(guard_m0_kg, 3),
            "cycle0_added_mass_kg": round(cycle0_dm, 3),
            "m_end_kg": round(m_end, 3),
            "added_mass_kg": round(dm, 3),
            "total_guard_added_mass_kg": round(total_guard_dm, 3),
            "total_mass_scaling_pct": round(100.0 * dm / m0, 3),
            "guard_net_mass_scaling_pct": round(100.0 * dm / guard_m0_kg, 3),
            "total_guard_added_mass_vs_raw_pct": round(100.0 * total_guard_dm / raw_guard_mass_kg, 2),
            "IE_end_J": round(float(ie_all[-1]), 2),
            "HE_end_J": round(float(he_all[-1]), 2),
            "HE_over_IEend_pct": round(100.0 * float(he_all[-1]) / float(ie_all[-1]), 2),
            "CE_max_J": round(float(ce_all.max()), 2),
            "drops": drop_summaries,
        },
    }


def analyze_starter_only(model_dir: Path) -> dict[str, Any]:
    """Perform pre-run static quality check on any Radioss Starter + Engine directory."""
    starters = sorted(model_dir.glob("*_0000.rad"))
    if not starters:
        raise FileNotFoundError(f"No *_0000.rad found in {model_dir}")
    rad0 = starters[0]
    prefix = rad0.name.replace("_0000.rad", "")
    starter = parse_starter(rad0)
    engines = parse_engines(model_dir, prefix)

    # Determine engine dt_min and compute exact critical edge length L_crit = dt_min * c / scale
    dt_min = 0.0016
    scale = 0.9
    for eng in engines:
        if eng.get("dt_noda_cst"):
            dt_min = eng["dt_noda_cst"]["dt_min"]
            scale = eng["dt_noda_cst"]["scale"]
            break

    c_steel = starter["steel_wave_speed_mm_ms"]
    l_crit = dt_min * c_steel / scale
    edges_raw = starter["_min_edges_raw"]
    below_cnt = int(np.sum(edges_raw < l_crit)) if len(edges_raw) else 0
    below_pct = round(100.0 * below_cnt / max(starter["total_shell_elems"], 1), 2)

    has_th_spring = any(t["card"].startswith("/TH/SPRING") for t in starter["th_blocks"])
    has_fail = len(starter["fails"]) > 0
    has_self_contact = any(
        it.get("type") == "TYPE7" or (it.get("type") == "TYPE24" and it.get("surf_id2") == 0)
        for it in starter["inters"]
    )
    small_strain_props = [
        p["prop_id"]
        for p in starter["props"]
        if p.get("type") == "SHELL" and p.get("Ismstr") in (None, 0, 1, 2)
    ]
    unit_ok = (starter["begin_info"].get("input_units") == "kg mm ms")
    eng_versions = sorted({e["vers"] for e in engines if e.get("vers")})

    starter_clean = {k: v for k, v in starter.items() if k != "_min_edges_raw"}
    return {
        "starter": starter_clean,
        "engines": engines,
        "precheck": {
            "unit_header": starter["begin_info"].get("input_units"),
            "unit_kg_mm_ms_ok": unit_ok,
            "engine_dt_min_ms": dt_min,
            "l_crit_mm": round(l_crit, 3),
            "elems_below_l_crit": below_cnt,
            "elems_below_l_crit_pct": below_pct,
            "has_th_spring": has_th_spring,
            "has_fail_card": has_fail,
            "has_self_contact": has_self_contact,
            "small_strain_shell_props": small_strain_props,
            "engine_versions": eng_versions,
            "engine_count": len(engines),
        },
    }


KEY_STARTER_WARNINGS = {
    "1079": "TYPE2 Tied 从节点未投影/漏绑（冲击区会导致开口、提前撕裂、变形偏大）",
    "1186": "接触初始穿透（优先排查落锤/台架与护顶架之间初始穿透）",
    "1637": "因初始穿透从接触中踢掉从节点",
    "1053": "同一批节点重复作为多套接触的从面",
    "327": "SPR_BEAM 弹簧缺少局部坐标系 Skew（轴线平行全局轴时弯剪方向错误）",
    "432": "弹簧单元几何/定义异常，需单独排查",
    "1220": "材料开启应变率效应但未激活 Fsmooth=1 + F_cut 滤波",
}

_NUM_PAT = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?"
_CYCLE_RE = re.compile(
    rf"^\s*(\d+)\s+({_NUM_PAT})\s+({_NUM_PAT})\s+(\S+)\s+(\d+)\s+"
    rf"([+-]?\d*\.?\d+)%\s+({_NUM_PAT})\s+({_NUM_PAT})\s+({_NUM_PAT})\s+({_NUM_PAT})"
    rf"(?:\s+({_NUM_PAT})\s+({_NUM_PAT})\s+({_NUM_PAT}))?"
)


def check_radioss_out_files(target: Path, guard_raw_mass_kg: float = 78.9) -> int:
    """Audit Radioss *_0000.out (Starter) and *_0001..*.out (Engine) logs."""
    out_files = sorted(target.glob("*.out")) if target.is_dir() else ([target] if target.is_file() else [])
    if not out_files:
        print(f"[WARN] No .out files found at: {target}")
        return 1

    has_fail = False
    for f in out_files:
        txt = f.read_text(encoding="utf-8", errors="ignore")
        if f.name.endswith("_0000.out"):
            m_unit = re.search(r"WORK UNIT SYSTEM[\s.]*\(([^)]+)\)", txt)
            units = re.sub(r"\s+", " ", m_unit.group(1)).strip() if m_unit else "未知"
            warn_ids = Counter(re.findall(r"WARNING\s+ID\s*:\s*(\d+)", txt))
            err_ids = Counter(re.findall(r"ERROR\s+ID\s*:\s*(\d+)", txt))
            m_err = re.search(r"(\d+)\s*ERROR\(S\)", txt)
            n_err = int(m_err.group(1)) if m_err else sum(err_ids.values())
            no_syn = "NO SYNTAX ERROR DETECTED" in txt
            dmm_rows = [
                (float(m.group(1)), float(m.group(2)), float(m.group(3)))
                for m in re.finditer(
                    r"^\s*([0-9.]+[Ee][+-]\d+)\s*\|\s*([0-9.]+[Ee][+-]\d+)\s*\|\s*([0-9.]+[Ee][+-]\d+)",
                    txt,
                    re.MULTILINE,
                )
            ]
            print("=" * 74)
            print(f"[STARTER .OUT 体检] {f}")
            print("=" * 74)
            print(f"  单位制       : ({units})  |  语法校验: {'PASS' if no_syn else 'FAIL'}")
            print(f"  错误 / 警告  : {n_err} Errors / {sum(warn_ids.values())} Warnings")
            if dmm_rows:
                print("  推荐节点时间步 (/DT/NODA/CST, SF=0.9):")
                for dmm, dt09, dt067 in dmm_rows[:3]:
                    print(f"    DM/M = {dmm*100:4.1f}% -> dt(0.9) = {dt09:.4E} ms | dt(0.67) = {dt067:.4E} ms")
            issues = []
            if n_err > 0 or not no_syn:
                issues.append(("FAIL", f"存在 {n_err} 个 Starter 错误，禁止提交 Engine！"))
            if "kg" not in units.lower() or "mm" not in units.lower() or "ms" not in units.lower():
                issues.append(("WARN", f"工作单位制为 ({units})，请确认是否符合标准 (kg, mm, ms)"))
            for wid, desc in KEY_STARTER_WARNINGS.items():
                if warn_ids[wid] > 0:
                    issues.append(("WARN", f"重点警告 ID {wid} ({warn_ids[wid]} 次) -> {desc}"))
            for lvl, msg in issues:
                print(f"  [{lvl}] {msg}")
            if not issues:
                print("  [PASS] Starter 检查无高风险问题，可提交求解。")
            if any(lvl == "FAIL" for lvl, _ in issues):
                has_fail = True
        else:
            is_dynamic = "dongzai" in f.name.lower() or "dynamic" in f.name.lower()
            norm_term = "NORMAL TERMINATION" in txt
            m_ady = re.search(
                r"ADAPTIVE DYNAMIC RELAXATION[\s\S]{0,200}?START TIME[\s.]*([+-]?\d*\.?\d+(?:[Ee][+-]?\d+)?)",
                txt,
            )
            ady_active = m_ady is not None
            ady_start = float(m_ady.group(1)) if m_ady else None
            cycles = []
            for ln in txt.splitlines():
                m = _CYCLE_RE.match(ln)
                if m:
                    cycles.append({
                        "cycle": int(m.group(1)),
                        "time": float(m.group(2)),
                        "err": float(m.group(6)),
                        "ie": float(m.group(7)),
                        "ke": float(m.group(8)) + float(m.group(9)),
                        "ext": float(m.group(10)),
                        "mas_err": float(m.group(11)) * 100.0 if m.group(11) else 0.0,
                        "mass_added": float(m.group(13)) if m.group(13) else 0.0,
                    })
            print("=" * 74)
            print(f"[ENGINE .OUT 体检] {f}")
            print("=" * 74)
            print(f"  终止状态     : {'NORMAL TERMINATION' if norm_term else '运行中或异常终止'}")
            print(f"  /ADYREL 松弛 : {'已开启 (Start=' + str(ady_start) + ' ms)' if ady_active else '关闭'}")
            issues = []
            if not norm_term:
                issues.append(("WARN", "尚未检测到 NORMAL TERMINATION（可能仍在计算中或异常中断）。"))
            if cycles:
                c0, cl = cycles[0], cycles[-1]
                max_err = max(abs(c["err"]) for c in cycles)
                max_mas = max(c["mas_err"] for c in cycles)
                min_ext = min(c["ext"] for c in cycles)
                max_ie = max(c["ie"] for c in cycles)
                guard_pct = (cl["mass_added"] / guard_raw_mass_kg * 100.0) if guard_raw_mass_kg > 0 else 0.0
                print(f"  计算进度     : {c0['time']:.3f} -> {cl['time']:.3f} ms (Cycle {cl['cycle']})")
                print(f"  能量误差 ERR : 最大 |ERR| = {max_err:.2f}%  |  当前/步末 ERR = {cl['err']:.2f}%")
                print(f"  质量缩放     : 总 MAS.ERR = {max_mas:.3f}% | 附加质量 = {cl['mass_added']:.3f} kg (占护顶架净重约 {guard_pct:.2f}%)")
                print(f"  能量账本     : KE0 = {c0['ke']:.1f} J | 峰值 IE = {max_ie:.1f} J | 末 KE = {cl['ke']:.1f} J | min EXT-WORK = {min_ext:.1f} J")
                if max_err > 5.0:
                    issues.append(("FAIL", f"能量误差超标: 最大 |ERR| = {max_err:.2f}% (> 5%)"))
                if max_mas > 2.0:
                    issues.append(("FAIL", f"总质量缩放超标: MAS.ERR = {max_mas:.2f}% (> 2%)"))
                if guard_pct > 5.0:
                    issues.append(("WARN", f"护顶架净增重偏高: {guard_pct:.2f}% (> 5%)，建议清理 <4 mm 碎单元"))
                if not is_dynamic and ady_active:
                    issues.append(("FAIL", "单次冲击工况严禁开启 /ADYREL（会抽空冲击动能）！"))
                if is_dynamic and ady_active and ady_start is not None and (ady_start % 100.0) < 40.0:
                    issues.append(("FAIL", f"10次动载 /ADYREL 启动过早 (Start={ady_start} ms)，可能抽空落锤撞击动能！"))
                if c0["ke"] > 0 and min_ext < -0.25 * c0["ke"]:
                    issues.append(("FAIL", f"出现巨额负外功 (min EXT-WORK = {min_ext:.1f} J)，疑似误开阻尼/ADYREL！"))
            for lvl, msg in issues:
                print(f"  [{lvl}] {msg}")
            if not issues:
                print("  [PASS] 求解质量全部达标！")
            if any(lvl == "FAIL" for lvl, _ in issues):
                has_fail = True
    return 1 if has_fail else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Radioss forklift overhead guard models, .out logs, and T01 outputs.")
    parser.add_argument("--model-dir", type=Path, help="Model directory to audit")
    parser.add_argument("--starter-only", action="store_true", help="Run pre-solve Starter+Engine audit without requiring T01")
    parser.add_argument("--check-out", type=Path, default=None, help="Audit Starter/Engine .out file or directory (6-warning & ADYREL check)")
    parser.add_argument("--guard-mass", type=float, default=78.9, help="Raw guard mass [kg] for net mass-scaling %% in --check-out (default: 78.9)")
    parser.add_argument("--fig-dir", type=Path, default=Path("docs/figures"), help="Output directory for figures")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON summary output path")
    args = parser.parse_args()

    if args.check_out is not None:
        rc = check_radioss_out_files(args.check_out, guard_raw_mass_kg=args.guard_mass)
        sys.exit(rc)

    summary: dict[str, Any] = {}

    if args.starter_only:
        if not args.model_dir:
            raise ValueError("--starter-only requires --model-dir")
        summary[args.model_dir.name] = analyze_starter_only(args.model_dir)
    else:
        args.fig_dir.mkdir(parents=True, exist_ok=True)
        if args.model_dir is None:
            parser.error("Please specify --model-dir <DIR> or --check-out <PATH>.")
        else:
            _, prefix, tfiles = _find_prefix_and_tfiles(args.model_dir)
            if not tfiles:
                print(f"[Info] No {prefix}T01 output files found yet in {args.model_dir}; running pre-solve audit.")
                summary[args.model_dir.name] = analyze_starter_only(args.model_dir)
            elif len(tfiles) == 1:
                summary[args.model_dir.name] = analyze_chongji(args.model_dir, args.fig_dir)
            else:
                summary[args.model_dir.name] = analyze_dongzai(args.model_dir, args.fig_dir)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

    for key, val in summary.items():
        st = val["starter"]
        print(f"\n==================== {key.upper()} AUDIT ====================")
        print(f"Starter: {st['file']}")
        print(f"Mesh: nodes={st['n_nodes']}, quads={st['n_quads']}, trias={st['n_trias']}, springs={st['n_springs']}")
        print(
            f"Edge lengths [mm]: min={st['min_edge_mm']}, p01={st['p01_edge_mm']}, p05={st['p05_edge_mm']}, "
            f"median={st['median_edge_mm']}, max={st['max_edge_mm']}, max_AR={st['max_aspect_ratio']}"
        )
        print(
            f"Natural explicit dt (steel c={st['steel_wave_speed_mm_ms']} mm/ms): "
            f"min={st['dt_nat_min_ms']:.6f} ms, p05={st['dt_nat_p05_ms']:.6f} ms"
        )
        print(
            f"Elements < 9.64 mm (critical length for dt=0.0016 ms): "
            f"{st['elems_below_9p64mm']} / {st['total_shell_elems']} ({st['elems_below_9p64mm_pct']}%)"
        )
        if "precheck" in val:
            pc = val["precheck"]
            print(
                f"Pre-run checks: units={pc['unit_header']!r} (kg-mm-ms ok={pc['unit_kg_mm_ms_ok']}), "
                f"dt_min={pc['engine_dt_min_ms']} ms -> L_crit={pc['l_crit_mm']} mm "
                f"({pc['elems_below_l_crit']}/{st['total_shell_elems']} = {pc['elems_below_l_crit_pct']}% below)"
            )
            print(
                f"SOP readiness: /TH/SPRING={pc['has_th_spring']}, /FAIL={pc['has_fail_card']}, "
                f"SelfContact={pc['has_self_contact']}, SmallStrainProps={pc['small_strain_shell_props']}, "
                f"engines={pc['engine_count']} (vers={pc['engine_versions']})"
            )
        if "t01_summary" in val:
            ts = val["t01_summary"]
            print(
                f"Mass scaling: raw_guard={ts['raw_guard_mass_kg']} kg, M0={ts['m0_kg']} kg (impactor={ts['impactor_mass_kg']} kg, "
                f"cycle0_added=+{ts['cycle0_added_mass_kg']} kg) -> M_end={ts['m_end_kg']} kg (runtime +{ts['added_mass_kg']} kg | "
                f"Total={ts['total_mass_scaling_pct']}%, Guard-runtime={ts['guard_net_mass_scaling_pct']}%, "
                f"Guard-total-vs-raw=+{ts['total_guard_added_mass_vs_raw_pct']}%)"
            )
            print(
                f"Energy: E0={ts['E0_J']} J, IE_max={ts['IE_max_J']} J (@{ts['t_IE_max_ms']} ms), "
                f"IE_end={ts['IE_end_J']} J, KE_end={ts['KE_end_J']} J (rebound steady @{ts['t_rebound_steady_ms']} ms)"
            )
            print(
                f"HE_end={ts['HE_end_J']} J ({ts['HE_over_IEmax_pct']}% of IE_max), "
                f"CE_max={ts['CE_max_J']} J ({ts['CE_over_IEmax_pct']}% of IE_max), "
                f"E-err(200ms)={ts['energy_err_no_HE_at_200ms_pct']}% / w-HE={ts['energy_err_with_HE_at_200ms_pct']}%, "
                f"E-err(end)={ts['energy_err_no_HE_end_pct']}% / w-HE={ts['energy_err_with_HE_end_pct']}%"
            )
        if "t01_t10_summary" in val:
            ts = val["t01_t10_summary"]
            print(
                f"Mass scaling: raw_guard={ts['raw_guard_mass_kg']} kg, M0={ts['m0_kg']} kg (10x45kg={ts['impactor_total_mass_kg']} kg, "
                f"cycle0_added=+{ts['cycle0_added_mass_kg']} kg) -> M_end={ts['m_end_kg']} kg (runtime +{ts['added_mass_kg']} kg | "
                f"Total={ts['total_mass_scaling_pct']}%, Guard-runtime={ts['guard_net_mass_scaling_pct']}%, "
                f"Guard-total-vs-raw=+{ts['total_guard_added_mass_vs_raw_pct']}%)"
            )
            print(
                f"Cumulative 10-drop: IE_end={ts['IE_end_J']} J, HE_end={ts['HE_end_J']} J "
                f"({ts['HE_over_IEend_pct']}% of IE_end), CE_max={ts['CE_max_J']} J"
            )


if __name__ == "__main__":
    main()
