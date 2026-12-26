#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Radioss .rad / .inc Quality Audit & One-Click Standardization Patcher.

Standardizes Radioss decks for Forklift OHG explicit impact/dynamic CAE (GB/T 5143-2026):
  1. /INTER/TYPE2: audit & patch blank/0 Spotflag -> 27 (1D spring welds) or 25 (direct shell ties)
  2. /FAIL/BIQUAD: audit & patch overly brittle P_THICKFAIL (< 0.49) -> 0.80
  3. /PROP/SHELL : audit & patch Ishell != 24 or small-strain Ismstr == 2 / blank -> Ismstr = 4 (large strain)
  4. --to-include: strip /BEGIN header and /END footer cleanly for modular #include assembly

Default mode is read-only audit (--dry-run). Pass -o <OUTPUT> to write patched output safely.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Tuple


def patch_int_field(line: str, col_idx: int, new_val: int) -> str:
    """Patch a 10-column right-aligned Radioss integer field (0-based col_idx)."""
    raw = line.rstrip("\r\n")
    start = col_idx * 10
    end = start + 10
    if len(raw) < end:
        raw = raw.ljust(end)
    return raw[:start] + f"{new_val:>10d}" + raw[end:] + "\n"


def patch_float_field(line: str, start_col: int, new_val: float, width: int = 20) -> str:
    """Patch a fixed-width right-aligned Radioss float field."""
    raw = line.rstrip("\r\n")
    end = start_col + width
    if len(raw) < end:
        raw = raw.ljust(end)
    return raw[:start_col] + f"{new_val:>{width}.4f}" + raw[end:] + "\n"


def process_rad(
    lines: List[str],
    fix_spotflag: int = 0,
    fix_pthickfail: float = 0.0,
    fix_ismstr: int = 0,
    to_include: bool = False,
) -> Tuple[List[str], dict]:
    stats = {
        "type2_total": 0,
        "type2_blank_or_0": 0,
        "type2_fixed": 0,
        "biquad_total": 0,
        "biquad_low_pthick": 0,
        "biquad_fixed": 0,
        "shell_total": 0,
        "shell_non_qeph": [],
        "shell_small_strain": [],
        "shell_ismstr_fixed": 0,
        "stripped_begin_end": False,
    }

    out = list(lines)
    i = 0
    n = len(out)
    while i < n:
        s = out[i].strip()

        # 1. /INTER/TYPE2: data row 1 (after title) col_idx=3 [30:40] is Spotflag
        if s.startswith("/INTER/TYPE2/"):
            stats["type2_total"] += 1
            j = i + 1
            data_row = 0
            while j < n and not (out[j].startswith("/") and not out[j].startswith("//")):
                if not out[j].startswith("#"):
                    if data_row == 1:
                        sf_str = out[j][30:40].strip() if len(out[j]) >= 31 else ""
                        if sf_str == "" or sf_str == "0":
                            stats["type2_blank_or_0"] += 1
                            if fix_spotflag > 0:
                                out[j] = patch_int_field(out[j], 3, fix_spotflag)
                                stats["type2_fixed"] += 1
                        break
                    data_row += 1
                j += 1

        # 2. /FAIL/BIQUAD: data row 1 (0-based: row 0 = C1..C5, row 1 = P_THICKFAIL[0:20]..)
        elif s.startswith("/FAIL/BIQUAD/"):
            stats["biquad_total"] += 1
            j = i + 1
            data_row = 0
            while j < n and not (out[j].startswith("/") and not out[j].startswith("//")):
                if not out[j].startswith("#"):
                    if data_row == 1:
                        pt_str = out[j][0:20].strip()
                        try:
                            pt_val = float(pt_str) if pt_str else 0.0
                        except ValueError:
                            pt_val = 0.0
                        if pt_val < 0.49:
                            stats["biquad_low_pthick"] += 1
                            if fix_pthickfail > 0:
                                out[j] = patch_float_field(out[j], 0, fix_pthickfail, 20)
                                stats["biquad_fixed"] += 1
                        break
                    data_row += 1
                j += 1

        # 3. /PROP/SHELL: data row 0 = title, data row 1 = Ishell[0:10], Ismstr[10:20], Ish3n[20:30]
        elif s.startswith("/PROP/SHELL/"):
            stats["shell_total"] += 1
            pid = s.split("/")[3] if len(s.split("/")) > 3 else "?"
            j = i + 1
            data_row = 0
            while j < n and not (out[j].startswith("/") and not out[j].startswith("//")):
                if not out[j].startswith("#"):
                    if data_row == 1:
                        ishell = out[j][0:10].strip()
                        ismstr = out[j][10:20].strip() if len(out[j]) >= 11 else ""
                        if ishell != "24":
                            stats["shell_non_qeph"].append((pid, ishell or "default"))
                        if ismstr in ("", "0", "1", "2"):
                            stats["shell_small_strain"].append((pid, ismstr or "blank"))
                            if fix_ismstr > 0:
                                out[j] = patch_int_field(out[j], 1, fix_ismstr)
                                if not out[j][20:30].strip():
                                    out[j] = patch_int_field(out[j], 2, 2)
                                stats["shell_ismstr_fixed"] += 1
                        break
                    data_row += 1
                j += 1
        i += 1

    if to_include:
        cleaned = ["#RADIOSS STARTER\n"]
        skip_begin = False
        for line in out:
            st = line.strip()
            if st == "#RADIOSS STARTER":
                continue
            if st == "/BEGIN":
                skip_begin = True
                stats["stripped_begin_end"] = True
                continue
            if skip_begin:
                if st.startswith("/") and not st.startswith("//") and st != "/BEGIN":
                    skip_begin = False
                else:
                    continue
            if st == "/END":
                stats["stripped_begin_end"] = True
                break
            cleaned.append(line)
        out = cleaned

    return out, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit & patch Radioss .rad/.inc decks to Forklift OHG SOP standards.")
    parser.add_argument("input_file", type=Path, help="Input .rad or .inc file")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output file path (omit for dry-run audit)")
    parser.add_argument("--fix-spotflag", type=int, default=0, help="Patch blank/0 /INTER/TYPE2 Spotflag (27 for 1D spring welds, 25 for direct shell ties)")
    parser.add_argument("--fix-pthickfail", type=float, default=0.0, help="Patch low /FAIL/BIQUAD P_THICKFAIL (recommended: 0.80)")
    parser.add_argument("--fix-ismstr", type=int, default=0, help="Patch /PROP/SHELL Ismstr (recommended: 4 for large strain)")
    parser.add_argument("--to-include", action="store_true", help="Strip /BEGIN and /END (plus HM XML tail) to create clean .inc")
    args = parser.parse_args()

    lines = args.input_file.read_text(encoding="utf-8", errors="ignore").splitlines(keepends=True)
    patched, st = process_rad(
        lines,
        fix_spotflag=args.fix_spotflag,
        fix_pthickfail=args.fix_pthickfail,
        fix_ismstr=args.fix_ismstr,
        to_include=args.to_include,
    )

    print("=" * 72)
    print(f"  Radioss 模型规范体检报告: {args.input_file.name}")
    print("=" * 72)
    print(f"  /INTER/TYPE2 总数       : {st['type2_total']}  (Spotflag为空/0: {st['type2_blank_or_0']}, 已修复: {st['type2_fixed']})")
    print(f"  /FAIL/BIQUAD 总数       : {st['biquad_total']}  (P_THICKFAIL<0.5: {st['biquad_low_pthick']}, 已修复: {st['biquad_fixed']})")
    print(f"  /PROP/SHELL 总数        : {st['shell_total']}")
    print(f"    - 非 QEPH(24) 属性    : {st['shell_non_qeph'] if st['shell_non_qeph'] else '无 (全部合规)'}")
    print(f"    - 非大应变(Ismstr!=4) : {st['shell_small_strain'] if st['shell_small_strain'] else '无 (全部合规)'} (已修复: {st['shell_ismstr_fixed']})")
    if args.to_include:
        print(f"  剥离 /BEGIN & /END      : {'已执行' if st['stripped_begin_end'] else '未含 /BEGIN 或 /END'}")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text("".join(patched), encoding="utf-8")
        print(f"\n[OK] 已写出规范化文件: {args.output}")
    else:
        print("\n[提示] 当前为只读体检模式；加 -o <输出路径> 及 --fix-spotflag 25 --fix-ismstr 4 可写出修复文件。")


if __name__ == "__main__":
    main()
