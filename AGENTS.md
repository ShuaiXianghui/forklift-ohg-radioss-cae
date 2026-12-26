---
description: Forklift Overhead Guard (OHG) GB/T 5143-2026 & Altair Radioss explicit CAE workspace rules.
---

# Forklift OHG Explicit Impact & Dynamic CAE Workspace (`AGENTS.md`)

> Universal cross-agent instructions (read automatically by Antigravity, Codex, Cursor, Claude Code, Copilot, Gemini CLI, and Windsurf).
> For full step-by-step procedures, card templates, and bundled standalone Python scripts, load the workspace skill:
> **[.agents/skills/forklift-ohg-radioss-cae/SKILL.md](./.agents/skills/forklift-ohg-radioss-cae/SKILL.md)**

## 1. Read-Only Originals (NEVER Modify)
- Standard PDFs and historical test/CAE PDF reports in workspace root
- Legacy reference archives and raw HyperMesh exports inside project folders (e.g., `projects/<model>/<raw_export>_0000.rad`) — always assemble cleaned modular `#include` decks into dedicated run subfolders (`dynamic_10drop/`, `impact_1360kg/`).

## 2. Non-Negotiable Radioss CAE Iron Rules (`kg - mm - ms`, `/VERS/2022`)
1. **1D Seam-Weld Springs (`/PROP/SPR_BEAM`)**: MUST use `/INTER/TYPE2` with **`Spotflag = 27`**, `Ignore = 1`, `dsearch = 10.0`, and a blank Card 2 line. **NEVER use `Spotflag = 25` on 1D spring weld tips** (causes `>10 mm` joint penetration). Clear HyperMesh default seam-weld `DeltaMin/DeltaMax = ±1.25` to `0.0`.
2. **Zero Duplicate `TYPE2` Slave Nodes**: Always programmatically deduplicate `/INTER/TYPE2` slave nodes (nearest master `PART` wins) and verify `0` overlap with `/RBODY` slave nodes + full structural graph connectivity (catch floating parts).
3. **Ductile Steel BIQUAD**: Q235 `C4=0.48`, Q355 `C4=0.38`, BS600 `C4=0.25`, **`P_THICKFAIL = 0.80`**, `/FUNCT` mesh regularization (`EL_REF = 5.0`). Never use `M_FLAG = 1 (C4 = 0.27) + P_THICKFAIL = 0.50` on thin-wall tubes.
4. **Shell Properties**: `Ishell = 24`, **`Ismstr = 4`** (never `1` or `2`), `Ish3n = 2`, `N = 5`, `Ithick = 1`, `Iplas = 1`.
5. **True 3D Impactor Inertia**: Use solid pure-Hex8 impactors (`tools/gen_45kg_block_hex.py`, `tools/gen_1360kg_impactor_hex.py`) with `Isolid = 24` calibrated density + `/SURF/PART/EXT` + `/RBODY` (`Mass/J` blank), never thin shells with blank `J_XX/J_YY/J_ZZ`.
6. **10-Drop Dynamic vs Heavy Impact**:
   - **Dynamic (45 kg × 10)**: `10–15 mm` gap, `Tstart = 0.0` freeze, **`Tstop = t0 + 0.5 ms`** release before contact, `80 ms/drop`, `/ADYREL` ONLY in `45–72 ms`, crane-lift `/IMPVEL` in `72–79.5 ms` (`+63 mm` lift, prevent `450 kg` pile-up).
   - **Heavy Impact (340/680/1360 kg)**: Single `250 ms` ballistic run, **NO `/ADYREL`**, full-frame `TYPE7` self-contact, exact roof centerline alignment (`GB/T 5143-2026` Fig. 4).
7. **Mandatory Verification Gate**: Every assembled deck MUST pass `tools/radioss_audit.py`, local **Radioss Starter (`0 ERROR(S)`)**, and a **5 ms Engine smoke test** (`|ERR| < 2%`, `DM/M < 2%`, `0.00 mm` pedestal weld slip) before workstation submission.

## 3. Key Workspace Directories
- `.agents/skills/forklift-ohg-radioss-cae/` — Self-contained portable Agent Skill (copy this single folder to migrate to another computer or AI tool)
- `tools/` — Python CLI generators, deck auditor, binary `T01` parser, bolt safety checker
- `scripts_hm/` — HyperMesh 2026.1 Tcl GUI helpers (reader token `{#radioss\radiossblk}`)
- `templates/` — Verified materials, properties, contacts, engines, and pure-Hex8 impactors
