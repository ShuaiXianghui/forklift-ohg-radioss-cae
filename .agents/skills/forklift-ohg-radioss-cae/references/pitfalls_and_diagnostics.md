# Battle-Tested Pitfalls, Radioss Error Codes & HyperMesh 2026 Diagnostics

> Distilled directly from real forklift overhead guard dynamic & impact calibration runs in Altair HyperMesh 2026.1 + Altair Radioss 2026.1.

---

## 1. Sixteen High-Impact Pitfalls (Never Repeat These!)

| # | Symptom / Failure | Root Cause | Verified Fix |
|---|---|---|---|
| 1 | **Pedestal / weld joints penetrate by `10–30 mm`!** | Using `/INTER/TYPE2 Spotflag = 25` on 1D seam-weld springs (`PART` of `/PROP/SPR_BEAM`) | Switch ALL 1D spring weld `TYPE2` interfaces to **`Spotflag = 27`** (+ deduplicate slave nodes + blank Card 2). Proved `0.00 mm` slip & lower `DM/M` (`1.45%`)! |
| 2 | **Engine explodes `ERROR = 99.9%` (`K-ENERGY R → 1E25`)** | Even 4 duplicate slave nodes shared across two `/INTER/TYPE2` interfaces (HyperMesh Connectors often create `10–100` duplicates at 3-part junctions!) | Programmatically deduplicate EVERY `TYPE2` slave node by assigning it strictly to its geometrically nearest master `PART`; confirm `0` overlap with `/RBODY` slave nodes. |
| 3 | **Square tubes falsely shear cleanly in half during bending** | `/FAIL/BIQUAD` with `M_FLAG = 1 (C4 = 0.27)` + `P_THICKFAIL = 0.50` on thin-wall Q235 tubes | Use explicit ductile `C4 = 0.48` (Q235) / `0.38` (Q355) + **`P_THICKFAIL = 0.80`** + `/FUNCT` mesh regularization (`EL_REF = 5.0 mm`). |
| 4 | **Impactor flips/bounces wildly like an empty box** | Thin shell impactor (`0.2 mm`) + lumped `Mass` on `/RBODY` with blank `J_XX/J_YY/J_ZZ` (loses 30–78× rotational inertia!) | Use rigidized pure-Hex8 solid impactors (`gen_45kg_block_hex.py`, `gen_1360kg_impactor_hex.py`) with `Isolid=24` 1-point volume-calibrated `RHO` and blank `Mass/J`, OR enter exact analytical `J_XX/J_YY/J_ZZ`. |
| 5 | **Dynamic 10-drop deflection `+50%` higher than physical test** | `/IMPVEL` held active for `5 ms` (`27 mm` > `5 mm` gap!), force-pushing the block through the roof | Use `10–15 mm` initial gap + `Tstart = 0.0` freeze + **`Tstop = t0 + 0.5 ms`** release BEFORE contact! |
| 6 | **Later drops sag extra, Drop 10 re-impacts, or `/ADYREL` barely damps the roof** | Leaving blocks on the roof (`450 kg` deadweight), omitting lift on Drop 10, OR turning on `/ADYREL` BEFORE lifting the rebounding block (rigid block KE poisons the global Rayleigh quotient!) | Crane-lift **ALL 10 blocks** (`+60.75 mm`, frozen `Vz = 0`) at **`t_rel = 48.0–55.5 ms`**, then turn on `/ADYREL` at **`t_rel = 56.0 ms`**, and use **`100 ms/drop`** (Stage 10 → `1020 ms`, `64 ms` quiet settling)! |
| 7 | **Weld beads randomly snap off under load** | HyperMesh Seam Connector default `/PROP/SPR_BEAM` has `Ifail = 0` (uncoupled failure!) + `DeltaMin/DeltaMax = ±1.25 mm` | Clear `DeltaMin1..3` and `DeltaMax1..3` to `0.0` in `/PROP/SPR_BEAM` for non-failing elastic welds. |
| 8 | **Unwelded cross-beam falls under gravity** | Missed seam connector on 1 sub-part (e.g., `PART 203` front roof header) | Always run a full graph connected-component audit (shared nodes + `TYPE2` + `SPRING` + `RBODY`) before solving! |
| 9 | **Hidden OHG mass scaling (`> 5%` of OHG net mass) or huge `DM/M`** | Checking `MAS.ERR` only against total mass (which hides OHG scaling behind `450 kg` / `1360 kg` impactors!), or using `dt_min = 0.0016 ms` on `3–5 mm` mesh | Always divide added mass by **OHG net structural mass**! Use `/DT/NODA/CST/0 0.9 0.00074` (cut OHG net `DM/M` from `5.39% → 3.10%`, total `MAS.ERR = 0.84%`) or `0.00080` if already `< 2%`. |
| 10 | **Heavy impact mode shape differs from test (legs lean backwards in test, buckle forward in CAE)** | Physical mounting legs have horizontal **slotted holes** (e.g., `Ø18×40 mm`) that slip under shear once friction is exceeded, whereas rigid `/BCS` locks leg bases | Check physical CAD mounting holes (`slotted` vs `round`), include real test pedestals, and check bolt shear vs preload friction (`μ·F_pre`). |
| 11 | **10-drop solve takes 2× longer than needed** | All 10 drop `TYPE7` contacts sort against all 60+ OHG parts (including dashboard & lower pillars) | For 45 kg dynamic, restrict drop & self-contact `TYPE7` to upper roof/rail parts (`Z_max > Z_roof - 300 mm`). Keep full-frame 60 parts for 1360 kg impact. |
| 12 | **Heavy impact stiffness/rebound corrupted** | Leaving `/ADYREL` turned on during the `250 ms` heavy impact crash | **NEVER enable `/ADYREL` during heavy impact** (`impact_1360kg`). Use `/ADYREL` ONLY after crane-lift (`t_rel ≥ 56 ms`) in each 45 kg dynamic drop. |
| 13 | **Mount flange `TYPE7` has `0` contact pairs & bolts carry `-16 ~ -20 kN` fake compression!** | Setting `Fscalegap = 0.5` on thick steel-to-steel mount flanges (`Igap = 2`) halves the true mid-surface gap (e.g. `15 mm → 7.5 mm`), so faces never touch! | Set **`Fscalegap = 1.0`** + `Inacti = 6` + distinct slave/master `/SET/GENERAL` IDs (`812 / 822`) → restores `8,600+` contact pairs, real flange bearing (`~82 kN`), and pure bolt tension prying! |
| 14 | **Apparent `-15% ~ -20%` negative `ERROR` in `.out` triggers false panic/abort** | Radioss `.out` omits sliding friction dissipation **`CE_FRIC`** from `I-ENERGY`, and `/ADYREL` removes KE as negative `EXT-WORK` (shrinking the energy denominator!) | NEVER abort solely on negative `.out` `ERROR`! Check `T01`: verify friction-adjusted error `(IE + KE + CE_FRIC - E0 - EXT_WORK)/E_ref < 2%` (e.g. `0.82%`), `CE_NORM ≈ 0`, and `HE/IE < 2%`. |
| 15 | **HyperMesh 2026.1 (`hmbatch` / `radiossblk`) rejects valid Radioss `.rad` with integer-field error or silent exit** | (a) `/INTER/TYPE2` `dsearch` placed in col 61–80 instead of col 81–100; (b) mixing `/SET/GENERAL` with `/GRNOD/*` or `/SURF/*`; (c) splitting `/MAT` & `/PROP` into a later `#include` | (a) Use exact **100-col `/INTER/TYPE2`** (`Isearch` + `Idel2` + 10-space gap + `dsearch` at col 81–100); (b) convert ALL sets to pure **`/SET/GENERAL`** (distinct slave/master IDs on `TYPE7`); (c) consolidate all `/MAT` & `/PROP` into `02_mat_prop_*.inc`. |
| 16 | **Final frame permanent deflection still oscillating (`±2 mm` uncertainty near `20 mm` limit)** | Stopping Stage 10 at `800 ms` with too short a post-lift `/ADYREL` settling window | Extend Stage 10 to **`1020 ms`** (`64 ms` pure-OHG `/ADYREL` after Drop 10 lift at `948–955.5 ms`) and cross-check both final frame and minimum-IE equilibrium frame. |

---

## 2. Common Radioss 2026.1 Starter Error & Warning Quick Lookup

| Code | Meaning | Action |
|---|---|---|
| `ERROR 178 / 179` | Empty `/PART` with `prop_ID = 0` or `mat_ID = 0` | Delete unused empty placeholder PART cards. |
| `ERROR 402` | Elements (e.g. `/SPRING/1002`) reference non-existent `/PART` | Create matching `/PART` card pointing to calibrated `/PROP/SPR_BEAM`. |
| `ERROR 1078` | `/INTER/TYPE2` slave node outside `dsearch` with `Ignore = 0` | Deduplicate stray slave nodes + set `Ignore = 1`, `dsearch = 10.0`. |
| `ERROR 1104` | `/SURF/PART` used on a solid (`/BRICK`) PART | Use **`/SURF/PART/EXT/<surf_ID>`** (standalone legacy decks) OR pure **`/SET/GENERAL`** (`KEY=PART`) for HyperMesh 2026.1 compatibility! |
| `WARNING 312` | Incompatible kinematic conditions | **If from `TYPE2`**: FATAL risk — deduplicate slave nodes & fix `Spotflag=27`! **If from non-overlapping launch + crane-lift `/IMPVEL`s**: Verified harmless in Engine. |
| `WARNING 327 / 432` | Collinear local axis / spring inertia warning on 1D `/PROP/SPR_BEAM` seam welds | Bind an off-axis `/SKEW/FIX` (`X1=(0.3,0.7,0.648074)`, `X2=(0.919145,-0.393919,0)`) to `/PROP/SPR_BEAM/909` and set `Inertia = 0.05`. |
| `WARNING 343` | Initial penetrations in `TYPE7` | Normal on welded shell-corner self-contact when `Inacti = 6`; MUST be `0` on all impactor-to-OHG `TYPE7` interfaces! |
| `WARNING 448` | `/RBODY` main node connected to 1D `/SPRING` | Expected & harmless for bolt `RBODY + SPR_BEAM` spiders; set `ICoG = 3`. |
| `WARNING 1079` | `/INTER/TYPE2` slave node outside `dsearch` (ignored because `Ignore = 1`) | Reassign valid boundary nodes to their true adjacent master `PART` and prune stray overhanging edge nodes to reach `0 × WARNING 1079`. |
| `WARNING 100217` | Missing optional card (e.g. `/INIVEL/TRA` in `Invers=2026`, or `/INTER/TYPE2` Card 2) | Use `/BEGIN` version `2022` and keep blank Card 2 line on `/INTER/TYPE2`. |

---

## 3. HyperMesh 2026.1 Automation & Geometry Tips

- **Exact Radioss Block Importer Reader in HyperMesh 2026.1 Tcl**:
  ```tcl
  *createstringarray 1 " "
  *feinputwithdata2 {#radioss\radiossblk} $rad_path 0 0 0 0 1 1 0 1 0
  ```
- **Tcl Square-Bracket Trap**: NEVER write `[mm]` inside double-quoted Tcl strings (`"SIP X [mm]:"` executes command `mm` and crashes!). Always write `(mm)`.
- **Python `argparse` Negative-Axis Trap**: When passing `-Y` or `-X` to `--fwd`, ALWAYS use `--fwd=-Y` (with `=`) or `--fwd negY`.
- **Broken CAD Surface Won't Auto-Midsurface**: Switch to `By Topo` (must be 100% green edges — 0 red, 0 yellow), convert closed surfaces via `Geometry → Create → Solids → From Bounding Surfaces`, try `Skin Offset`, OR simply select the intact outer skin (`by face`) and `Offset` inward by `t/2`.
- **Auto-Assign Shell Thickness**: Use HyperMesh `Geometry → Midmesh → Thickness` (assigns per-component `Thick`), then upgrade all generated `P1_SHELL` cards to `Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1`.
- **Verify Starter Before Copying to Workstation**: Run `"<Altair>/hwsolvers/scripts/radioss.bat" <name>_0000.rad` (with no `_0001.rad` in folder for Starter-only, or with a 5 ms `_0001.rad` for live smoke test).
