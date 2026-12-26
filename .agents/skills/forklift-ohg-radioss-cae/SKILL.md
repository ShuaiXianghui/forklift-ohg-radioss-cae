---
name: forklift-ohg-radioss-cae
description: >-
  End-to-end Altair HyperMesh + Radioss (2022–2026) explicit CAE workflow for
  forklift overhead guard (OHG) 45 kg × 10-drop dynamic testing and single-drop
  heavy impact testing under GB/T 5143-2026 (IDT ISO 6055:2023). Use whenever
  the user wants to set up, inspect, fix, calibrate, or post-process a forklift
  OHG dynamic/impact Radioss deck, generate pure-Hex8 45 kg / 1360 kg impactors,
  configure materials/BIQUAD/welds/bolts/contacts, or debug Radioss Starter/Engine
  errors and test-vs-CAE discrepancies.
---

# Forklift Overhead Guard (OHG) Dynamic & Impact CAE Workflow (Altair Radioss)

Use this skill to take a forklift OHG model from HyperMesh export to a Starter-
and smoke-test-verified Altair Radioss deck (both 10-drop 45 kg dynamic and
heavy single-drop impact) compliant with **GB/T 5143-2026 / ISO 6055:2023**.

## Unit System & Non-Negotiable Iron Rules

Always use **`kg - mm - ms`** (Force = `kN`, Stress/Modulus = `GPa`, Energy = `J`,
Density = `kg/mm³`, Gravity = `0.00981 mm/ms²`) and **`/VERS/2022`** (compatible
with Radioss 2022–2026).

Read these iron rules before touching any `.rad`/`.inc` file:

1. **1D Seam-Weld Springs (`SPR_BEAM`) MUST use `TYPE2 Spotflag = 27`**:
   - NEVER use `Spotflag = 25` on 1D spring weld tips (benchmark proved `14 mm`
     joint slip/penetration per seam!). Use `Spotflag = 27`, `Ignore = 1`,
     `dsearch = 10.0`, plus a blank Card 2 line.
   - Use `Spotflag = 25` (`Fscale_stiff = 1.0`) ONLY for direct shell-edge-to-shell-face
     ties with no 1D springs.
   - Deduplicate ALL `/INTER/TYPE2` slave nodes (assign each node strictly to its
     geometrically closest master `PART`) and verify zero overlap with `/RBODY`
     slave nodes to prevent `ERROR 1078` and `99.9%` rotational blowup.
   - Clear HyperMesh's default `/PROP/SPR_BEAM` seam-weld `DeltaMin/DeltaMax = ±1.25`
     to `0.0` (with `Ifail = 0`, `±1.25 mm` prematurely deletes welds!).
2. **Ductile BIQUAD for Thin-Wall Steel Tubes/Sheets**:
   - NEVER use `M_FLAG = 1 (C4 = 0.27)` + `P_THICKFAIL = 0.50` on Q235 tubes
     (falsely severs tubes under bending).
   - Use explicit `C4 = 0.48` (Q235) / `0.38` (Q355) / `0.25` (BS600),
     **`P_THICKFAIL = 0.80`**, and mesh regularization `/FUNCT` (`EL_REF = 5.0 mm`).
3. **True 3D Rotational Inertia on All Impactors**:
   - NEVER put lumped `Mass` on a thin-shell `/RBODY` with blank `J_XX/J_YY/J_ZZ`
     (loses 30–78× rotational inertia!).
   - Prefer generating pure-Hex8 solid rigidized impactors with exact `Isolid=24`
     1-point volume-calibrated density so Radioss computes mass & 3D inertia
     automatically (`Mass` & `J` blank).
4. **10-Drop Zero-Fake-Push Launch + Crane-Lift Removal**:
   - Initial gap `~10–15 mm` above roof (never `> 30 mm` air gap or `< 5 mm`
     penetration risk).
   - Drop 1: `/INIVEL/TRA`. Drops 2..10: `/IMPVEL` with `Tstart = 0.0` (freeze
     against gravity), ramp to calibrated `v_launch` at `t0`, and **`Tstop = t0 + 0.5 ms`**
     (releases BEFORE impact — zero fake pushing!).
   - After each drop rebounds (`0–45 ms`) and settles under `/ADYREL` (`45–72 ms`),
     add a non-overlapping crane-lift `/IMPVEL` (`72–79.5 ms`, `+9 mm/ms` → `+63 mm`
     lift, then `Vz = 0`) so finished blocks never stack `450 kg` on the roof.
5. **Heavy Impact = Pure Ballistic `250 ms` (NO `/ADYREL`)**:
   - Center the `3600 (X) × 1000 (Y) × 250 (Z) mm` load over the OHG roof
     geometric centerline (`GB/T 5143-2026` Fig. 4), `~10 mm` gap, gravity-compensated
     `v_init`, full-frame `TYPE7` self-contact, **NO `/ADYREL`**.
6. **Never Modify Raw User Exports**:
   - Keep raw HyperMesh exports read-only; assemble clean self-contained modular
     `#include` folders (`dynamic_10drop/` and `impact_1360kg/`).

---

## Standard 6-Step Execution Procedure

### Step 1: Collect Inputs & Compute Standard Parameters
Confirm with the user:
1. Forklift rated capacity `Q (kg)` (determines heavy impact energy & mass).
2. Coordinate system (standard: `+Z` up, `Y` front/rear, `X` left/right; confirm vehicle forward `+Y` or `-Y`).
3. Seat Index Point `SIP = (X, Y, Z)` (or `STIP` for stand-on trucks) and steering wheel top `Z` (for `≥ 250 mm` clearance check).
4. Mounting hardware: steel-to-steel vs rubber isolators, bolt spec & grade (e.g. `M14×1.5 / 10.9`), slotted-hole dimensions.

Compute exact energies, drop heights, and velocities with [gb5143_calc.py](./scripts/gb5143_calc.py):
```bash
python scripts/gb5143_calc.py --capacity 5000
```
For full tonnage tables, drop-point geometry, and pass/fail criteria, read [gb5143_2026_parameters.md](./references/gb5143_2026_parameters.md).

### Step 2: Generate Standard Pure-Hex8 Impactors
- **45 kg × 10-drop blocks** (`300×300×300 mm`, exact `R10` on all 12 edges + 8 spherical corners, 7-block O-Grid, 2,800 Hex8/block, `45.000 kg`):
  ```bash
  # Single reusable block (Z_bot = 0)
  python scripts/gen_45kg_block_hex.py --mode single --out block_45kg_std.rad

  # Full 10-drop GB/T 5143-2026 array (use --fwd=-Y with '=' for minus axes!)
  python scripts/gen_45kg_block_hex.py --mode ten-drop \
      --sip 60 1091.6 1059.3 --z-bottom 2015 --fwd=-Y --include-loads --out 10drop_blocks.rad
  ```
- **Heavy impact load** (`3600×1000×250 mm`, `1360 kg` / `680 kg` / `340 kg`):
  ```bash
  python scripts/gen_1360kg_impactor_hex.py --mass 1360 --center 0 1108 \
      --z-bottom 2020 --vz -6.9140 --gravity --no-header --out 03_impactor_1360kg_loads.inc
  ```

### Step 3: Audit Raw HyperMesh Export Before Assembly
When the user exports a meshed `.rad` from HyperMesh (with welds & bolts created), ALWAYS inspect it programmatically before building the production deck:
1. Run Starter dry-run (if Radioss is installed locally) and parse all cards.
2. Check for **empty PARTs** (`prop=0, mat=0`), **undefined PARTs** referenced by `/SPRING` (bolts!), and **small-strain shell props** (`Ismstr ≠ 4`).
3. Run a **structural graph connectivity check** (shared nodes + `TYPE2` + `/SPRING` + `/RBODY`) to catch floating/unwelded beams or plates.
4. Check for **duplicate `/INTER/TYPE2` slave nodes** and `/INTER/TYPE2 ↔ /RBODY` overlaps.
5. Check exact **air gap** between every drop block / impactor bottom face and local OHG roof height (`target: 10–15 mm`).
6. Check `INITIAL ADDED MASS ESTIMATION` at `/DT/NODA/CST = 0.0008 ms` (target `DM/M < 2%`).

### Step 4: Assemble Self-Contained Modular `#include` Decks
Keep raw export untouched and generate two self-contained run folders:
- `dynamic_10drop/`:
  - `*_0000.rad` (`/VERS/2022`, `kg mm ms`, `#include` 3 modules)
  - `01_ohg_pedestals_bolts.inc` (cleaned OHG + pedestals + welds + bolts + `ICoG=3` bolt spiders + deduplicated `TYPE2` sets — **shared unchanged with impact!**)
  - `02_mat_prop_bcs_contacts.inc` (materials, ductile BIQUAD, calibrated bolt `/PROP/SPR_BEAM`, `Spotflag=27` welds, upper-roof `TYPE7` drop & self-contact for 2× speed, mount flange `TYPE7`, pedestal base `/BCS`, `/TH`)
  - `03_10drop_blocks_loads.inc` (lowered `10–15 mm` gap blocks, `/SURF/PART/EXT`, gravity, calibrated `v_launch` + `Tstop = t0 + 0.5 ms`, crane-lift `/IMPVEL`)
  - `*_0001.rad .. *_0010.rad` (`80 ms/drop`, `/ADYREL` in `45–72 ms`, `/DT/NODA/CST 0.9 0.0008`, `/H3D/DT 2.5`)
- `impact_1360kg/`:
  - Same `01_ohg_pedestals_bolts.inc` (unused drop sets stripped)
  - Full-frame `TYPE7` (all OHG shell parts + self-contact + mount flange + pedestal safety guard)
  - `03_impactor_1360kg_loads.inc` + single `*_0001.rad` (`250 ms`, **NO `/ADYREL`**, `/H3D/DT 2.0`)

Exact Radioss card layouts are in [radioss_card_cheatsheet.md](./references/radioss_card_cheatsheet.md).

### Step 5: Mandatory Pre-Release Verification (Never Skip!)
Before handing any deck to the workstation:
1. Run [radioss_audit.py](./scripts/radioss_audit.py) (`--model-dir <folder>`): verify `kg-mm-ms`, zero small-strain props, `/FAIL`, `/TH/SPRING`, self-contact, engine versions.
2. Run **Radioss Starter** (`0 ERROR(S)` required; `0` weld `WARNING 312` required; verify exact `45.000 kg` / `1360.000 kg` mass & 3D inertia in `_0000.out`).
3. Run a **5 ms Engine smoke test** (in a scratch copy):
   - Confirm impactor strikes roof cleanly (`t ≈ 1.5–2.5 ms`);
   - Confirm `|ERR| < 2%`, `DM/M < 2%`, `HE < 5% IE`;
   - Confirm pedestal/mount weld pair relative slip `< 0.05 mm` (proves zero weld penetration!).

### Step 6: Post-Processing & Test Calibration
After workstation solve finishes, run:
```bash
python scripts/radioss_audit.py --model-dir <run_dir>
python scripts/parse_t01.py <run_dir>/<name>T01 --csv <run_dir>/curves.csv
python scripts/bolt_post_check.py --check-t01 <run_dir>/<name>T01 --config <run_dir>/bolt_config.json
```
Evaluate against **GB/T 5143-2026 Cl. 4.5**:
- **Dynamic (45 kg × 10)**: No structural separation; permanent vertical deflection inside `Ø600 mm` circle below roof above SIP **`≤ 20 mm`** (and SIP-to-roof clearance `≥ 863 mm` for seated trucks).
- **Heavy Impact**: Minimum vertical clearance between underside of OHG at operator position and steering wheel top plane **`≥ 250 mm`** (seated) or **`≥ 1625 mm`** above platform (stand-on); internal CAE design target `≥ 270 mm` when dynamic and impact are simulated separately.

---

## References & Bundled Tools

- **Standard parameters & rules**: [references/gb5143_2026_parameters.md](./references/gb5143_2026_parameters.md)
- **Verified Radioss card templates**: [references/radioss_card_cheatsheet.md](./references/radioss_card_cheatsheet.md)
- **Pitfalls, error codes & HyperMesh Tcl notes**: [references/pitfalls_and_diagnostics.md](./references/pitfalls_and_diagnostics.md)
- **Standalone prompt for Web LLMs**: [references/web_llm_portable_prompt.md](./references/web_llm_portable_prompt.md)
- **Bundled Python CLI scripts**: `./scripts/` (`gb5143_calc.py`, `gen_45kg_block_hex.py`, `gen_1360kg_impactor_hex.py`, `radioss_audit.py`, `parse_t01.py`, `bolt_post_check.py`)
