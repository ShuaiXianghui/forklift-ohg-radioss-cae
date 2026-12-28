# Forklift Overhead Guard (OHG) Explicit CAE Workflow & Agent Skill

> **Altair HyperMesh + Altair Radioss (2022–2026.1)** standardized explicit simulation workflow, portable **AI Agent Skill**, **HyperMesh Tcl GUI scripts**, **verified Radioss card templates**, and **pure-Python CLI tools** for forklift overhead guard dynamic (**45 kg × 10 drops**) and heavy impact (**340 / 680 / 1360 kg**) testing under **`GB/T 5143-2026`** (IDT **`ISO 6055:2023`**).

---

## Key Engineering Highlights

All modeling rules and templates in this repository have been verified in **Altair Radioss 2026.1** (Starter `0 ERROR(S)` + Engine smoke/full runs) under the consistent **`kg - mm - ms`** unit system (`/VERS/2022`):

1. **1D Seam-Weld Springs (`/PROP/SPR_BEAM`)**: Uses `/INTER/TYPE2` with **`Spotflag = 27`**, `Ignore = 1`, exact **100-column `dsearch = 10.0`** (columns `81–100` for strict HyperMesh 2026.1 import), off-axis `/SKEW/FIX` (`0 × WARNING 327/432`), and a blank Card 2 line (`0.00 mm` pedestal weld slip & lowest `DM/M`, avoiding the `>10 mm` penetration caused by `Spotflag = 25` on 1D spring weld tips), with HyperMesh default `DeltaMin/DeltaMax = ±1.25 mm` cleared to `0.0`.
2. **Ductile Steel Plasticity + BIQUAD Failure**: `/MAT/PLAS_JOHNS` + `/FAIL/BIQUAD` (`Q235 C4=0.48`, `Q355 C4=0.38`, `BS600 C4=0.25`, **`P_THICKFAIL = 0.80`**, `/FUNCT` mesh-size regularization `EL_REF = 5.0 mm`) and large-strain QEPH shells (`Ishell = 24`, **`Ismstr = 4`**, `Ish3n = 2`, `N = 5`, `Ithick = 1`, `Iplas = 1`).
3. **True 3D Solid Pure-Hex8 Impactors & HyperMesh 2026.1 Hygiene**: Conformal 7-block O-Grid **`45 kg` R10-filleted cube** (`300 × 300 × 300 mm`) and **`1360 kg` heavy impactor** (`3600 × 1000 × 250 mm`) with `Isolid = 24` exact mass/inertia calibration, supporting both standalone `/SURF/PART/EXT` and pure **`/SET/GENERAL`** (`--use-set-general`) for zero-error `hmbatch.exe` import.
4. **10-Drop Dynamic vs Heavy Impact & Flange Contact**:
   - **Mount Flange `TYPE7`**: Uses **`Fscalegap = 1.0` + `Inacti = 6`** (distinct slave/master `/SET/GENERAL` IDs) to prevent thick mid-surface flanges from collapsing to `0` contact pairs and dumping fake compression into bolts.
   - **Dynamic (45 kg × 10)**: SIP center + 9 points clockwise on Ø600 mm circle (`40°` spacing), `10–15 mm` gap, `Tstart = 0.0` freeze, **`Tstop = t0 + 0.5 ms`** release before contact, **`100 ms/drop`** (Stage 10 → `1020 ms`), crane-lift **all 10 blocks** (`+60.75 mm`, frozen `Vz = 0`) at **`t_rel = 48–55.5 ms` BEFORE `/ADYREL` (`t_rel = 56 ms`)**; accounts for `CE_FRIC` friction dissipation when interpreting negative `.out` `ERROR`.
   - **Heavy Impact**: Single `250 ms` ballistic run, **NO `/ADYREL`**, full-frame `TYPE7` self-contact, exact roof geometric centerline alignment.

---

## Repository Structure

```text
.
├── AGENTS.md                                     # Universal cross-agent workspace rules (3.4 KB)
├── .agents/skills/forklift-ohg-radioss-cae/      # Self-contained portable Agent Skill (173 KB)
│   ├── SKILL.md                                  # Core workflow, iron rules & verification gate
│   ├── references/
│   │   ├── gb5143_2026_parameters.md             # GB/T 5143-2026 / ISO 6055:2023 tables & criteria
│   │   ├── radioss_card_cheatsheet.md            # Verified Radioss 2022–2026 card syntax
│   │   ├── pitfalls_and_diagnostics.md           # 12 real-world pitfalls & Radioss error fixes
│   │   └── web_llm_portable_prompt.md            # Copy-paste prompt pack for Web LLMs
│   └── scripts/                                  # 6 bundled standalone Python CLI utilities
├── scripts_hm/                                   # HyperMesh 2026.1 Tcl GUI helpers
│   ├── hm_create_ohg_materials.tcl               # One-click steel + BIQUAD + wood material import
│   ├── hm_create_ohg_properties.tcl              # One-click QEPH shell / bolt / weld properties
│   ├── hm_auto_assign_part_props.tcl             # Auto-assign shell thickness properties to PARTs
│   ├── hm_import_45kg_blocks.tcl                 # GUI importer for single / 10-drop pure-Hex8 45 kg blocks
│   ├── hm_mesh_timestep_check.tcl                # Pre-export element quality & timestep check
│   └── hm_ohg_setup_helper.tcl                   # General OHG setup helper
├── templates/                                    # Verified Radioss include & engine templates
│   ├── 01_materials/                             # Steel (Q235/Q355/BS600/LAW36) & laminated glass
│   ├── 02_properties/                            # QEPH shells, M10–M16 bolts, 1D seam welds
│   ├── 03_contacts/                              # TYPE7 impact/self-contact & TYPE2 Spotflag=27/25
│   ├── 04_engines/                               # Dynamic 10-drop, ballistic impact & AMS engines
│   ├── 05_modular_includes/                      # Clean modular #include placeholders
│   └── 06_impactors/                             # Ready-to-import 45 kg & 1360 kg pure-Hex8 impactors
└── tools/                                        # Standalone Python & PowerShell CLI toolkit
    ├── gb5143_calc.py                            # Standard energy, drop velocity & 10-drop coordinate calculator
    ├── gen_45kg_block_hex.py                     # Pure-Hex8 R10 45 kg drop block / 10-drop generator
    ├── gen_1360kg_impactor_hex.py                # Pure-Hex8 1360 kg heavy impactor generator
    ├── gen_ohg_deck.py                           # Modular #include Starter/Engine deck scaffolder
    ├── patch_rad_quality.py                      # One-click .rad/.inc standardization patcher
    ├── radioss_audit.py                          # Pre-solve deck, .out log & T01 quality auditor
    ├── parse_t01.py                              # Pure-Python Radioss binary T01 parser & CSV exporter
    ├── bolt_post_check.py                        # Bolt axial/shear interaction & safety factor checker
    ├── doe_generator.py                          # Thickness × yield strength DOE suite generator
    └── run_batch.ps1                             # Windows Radioss Starter-gated batch runner
```

---

## Using the Portable AI Agent Skill

| Environment / AI Tool | How to Load |
| :--- | :--- |
| **Antigravity / Codex / Cursor / OpenCode / Gemini CLI** | Clone this repo (`.agents/skills/forklift-ohg-radioss-cae/` + `AGENTS.md` are discovered automatically). For global installation in Antigravity across all projects, copy `.agents/skills/forklift-ohg-radioss-cae/` into `~/.gemini/config/skills/`. |
| **Claude Code** | Copy `.agents/skills/forklift-ohg-radioss-cae/` into `~/.claude/skills/forklift-ohg-radioss-cae/` (or `.claude/skills/` in your project). |
| **Web LLMs (ChatGPT / Claude / Gemini / DeepSeek / Qwen)** | Paste [web_llm_portable_prompt.md](.agents/skills/forklift-ohg-radioss-cae/references/web_llm_portable_prompt.md) as system instructions and optionally attach the other three Markdown files in `references/`. |

---

## Quick CLI Examples

```bash
# 1. Calculate GB/T 5143-2026 impact energy, velocity, and 10-drop SIP coordinates (e.g. 5-ton forklift)
python tools/gb5143_calc.py --capacity 5000 --sip 0 1000 1050 --fwd +Y

# 2. Generate 10 positioned pure-Hex8 45 kg drop blocks with R10 fillets + loads
python tools/gen_45kg_block_hex.py --mode ten-drop --include-loads \
    --sip 0 1000 1050 --z-bottom 2050 --fwd +Y --out 03_10drop_blocks.inc

# 3. Generate a 1360 kg pure-Hex8 heavy impactor centered above the roof (add --use-set-general for HM 2026.1)
python tools/gen_1360kg_impactor_hex.py --center 0 1100 --z-bottom 2020 \
    --use-set-general --out 02_impactor_1360kg.inc

# 4. Audit Starter/Engine .out logs for errors, mass scaling, energy error, and ADYREL
python tools/radioss_audit.py --check-out ./your_run_dir

# 5. Parse Radioss binary T01 time-history files to CSV
python tools/parse_t01.py ./your_run_dir/runT01 --csv-dir ./csv_out
```

---

## Requirements

- **Python 3.9+** (standard library for generators & `parse_t01.py`; `numpy` + `matplotlib` for `radioss_audit.py` plotting)
- **Altair HyperMesh 2022–2026.1** (for `scripts_hm/*.tcl`)
- **Altair Radioss 2022–2026.1** (for solving generated `.rad` decks)
