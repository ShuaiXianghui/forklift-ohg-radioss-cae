# Altair Radioss (2022–2026) Verified Card Cheatsheet — Forklift OHG

> **Consistent Unit System**: **`kg - mm - ms`**
> Length=`mm` | Mass=`kg` | Time=`ms` | Velocity=`mm/ms` (= `m/s`) | Force=`kN` | Stress/Modulus=`GPa` (`1 MPa = 0.001 GPa`) | Energy=`J` (= `kN·mm`) | Density=`kg/mm³` (steel `7.85E-6`) | Gravity=`0.00981 mm/ms²`.
> **Deck Version**: `/BEGIN` → `2022`, Engine → `/VERS/2022` (runs identically on Radioss 2022–2026.1 with zero `/INIVEL` version warnings).

---

## 1. Steel Plasticity + Ductile BIQUAD Failure (Verified Baseline)

```radioss
/MAT/PLAS_JOHNS/1
Q235_OHG_Baseline
#              RHO_I
         7.85000E-06
#                  E                  nu     Iflag
               212.0               0.288         1
#                  a                   b                   n             EPS_max            SIG_max0
               0.300               0.463                0.25            1.00E+30
#                  c               EPS_0       ICC  Fsmooth               F_cut               Chard
                0.04               0.001         1         1                 1.0
#                  m              T_melt          rhoC_p                 T_r

/FAIL/BIQUAD/1
#                 C1                  C2                  C3                  C4                  C5
                1.20                0.60                0.45                0.48                0.85
#        P_THICKFAIL    M_FLAG    S_FLAG            INST_STA          Funct_IDEL              EL_REF
                0.80         0         1                 0.0                 901                 5.0
/FUNCT/901
BIQUAD_MeshSize_Reg_ELREF5
#                  X                   Y
                 2.0                1.35
                 4.0                1.08
                 5.0                1.00
                 8.0                0.84
                12.0                0.72
                20.0                0.60
```

| Steel Grade | `E` (GPa) | `a` (`Rp0.2`, GPa) | `b` (`UTS`, GPa) | `n` (`Iflag=1`) | `c` (Cowper/JC) | BIQUAD `C1 / C2 / C3 / C4 / C5` | `P_THICKFAIL` |
|---|---:|---:|---:|---:|---:|---|---:|
| **Q235** | `212.0` | `0.300` | `0.463` | `0.25` | `0.040` | `1.20 / 0.60 / 0.45 / 0.48 / 0.85` | `0.80` |
| **Q355** | `206.0` | `0.380` | `0.550` | `0.25` | `0.035` | `0.95 / 0.48 / 0.35 / 0.38 / 0.68` | `0.80` |
| **BS600** | `210.0` | `0.600` | `0.650` | `0.15` | `0.025` | `0.65 / 0.33 / 0.24 / 0.25 / 0.45` | `0.80` |
| **Tooling / Bench (`ELAST`)** | `212.0` | — | — | — | — | No `/FAIL` | — |

---

## 2. Shell Property (QEPH Large-Strain Bending)

```radioss
/PROP/SHELL/103
Shell_QEPH_t5p0
#   Ishell    Ismstr     Ish3n    Idrill                            P_thickfail
        24         4         2         0
#                 hm                  hf                  hr                  dm                  dn
                0.01                0.01                0.01                 0.0                 0.0
#        N   Istrain               Thick              Ashear              Ithick     Iplas
         5                           5.0                                       1         1
```
- **Always**: `Ishell=24` (QEPH), **`Ismstr=4` (full geometric nonlinearity — NEVER `1` or `2`!)**, `Ish3n=2`, `N=5` integration points, `Ithick=1`, `Iplas=1`.

---

## 3. Mounting Bolts (`/PROP/SPR_BEAM`, Elastic + Post-Check via `/TH/SPRING`)

Stiffness formulas (`E = 210 GPa = 210 kN/mm²`, `G = 81.4 GPa = 81.4 kN/mm²`, effective clamped grip `L_eff` in `mm`):
$$K_1 = \frac{E \cdot A_s}{L_{\text{eff}}},\qquad K_2 = K_3 = \frac{G \cdot A_s}{L_{\text{eff}}}$$

| Bolt Spec | `A_s` (`mm²`) | `K1` (`L=30`, kN/mm) | `K2=K3` (`L=30`, kN/mm) | Grade 8.8 `Fy_t / Fu_t / Fu_s` (kN) | Grade 10.9 `Fy_t / Fu_t / Fu_s` (kN) |
|---|---:|---:|---:|---|---|
| `M12` | `84.3` | `590.1` | `228.7` | `54.0 / 67.4 / 40.5` | `79.2 / 87.7 / 52.6` |
| `M14` | `115.0` | `805.0` | `312.0` | `73.6 / 92.0 / 55.2` | `108.1 / 119.6 / 71.8` |
| **`M14×1.5`** | **`125.0`** | **`875.0`** | **`339.15`** | **`80.0 / 100.0 / 60.0`** | **`117.5 / 130.0 / 78.0`** |
| `M16` | `157.0` | `1099.0` | `426.0` | `100.5 / 125.6 / 75.4` | `147.6 / 163.3 / 98.0` |
| **`M16×1.5`** | **`167.0`** | **`1169.0`** | **`453.10`** | **`106.9 / 133.6 / 80.2`** | **`157.0 / 173.7 / 104.2`** |

- Set `Mass = 0.10`, `Inertia = 4.0`, `K4 = 10000`, `K5 = K6 = 25000`, `H1..H6 = 1`, `DeltaMin/DeltaMax = 0.0` (elastic).
- Set **`ICoG = 3`** on both hole-edge `/RBODY` spiders so hole centers never drift.
- **CRITICAL for HyperMesh Seam Weld Springs (`/PROP/SPR_BEAM/909`)**: HyperMesh writes `DeltaMin1..3 = -1.25`, `DeltaMax1..3 = +1.25` with `Ifail = 0` (uncoupled failure!) — **ALWAYS clear to `0.0`** unless calibrated weld fracture is explicitly intended!

---

## 4. Tied Welds (`/INTER/TYPE2`) — THE GOLDEN RULE

### 4.1 1D Seam/Spot Weld Springs (`SPR_BEAM`) → **MUST USE `Spotflag = 27`!**
```radioss
/INTER/TYPE2/1
SeamWeld_1DSpring_Spot27
# grnd_IDs  surf_IDm    Ignore  Spotflag     Level     Idel2             dsearch
      1022      1021         1        27         0         0             10.0000

```
*(Include the trailing blank Card 2 line to avoid `WARNING 100217`!)*
- **NEVER use `Spotflag = 25` on 1D spring weld tips** (50 kN benchmark proved `13.9 mm` penetration vs `0.00 mm` for `Spotflag = 27`, and `Spotflag = 27` had LOWER mass scaling `1.45%` than `Spotflag = 25` `1.67%`!).
- **Prerequisite**: Deduplicate ALL slave nodes across all `TYPE2` sets first so `Spotflag = 27` produces **0** `WARNING 312`.

### 4.2 Direct 2D Shell-Edge-to-Shell-Face Tie (NO 1D springs) → `Spotflag = 25` or `27`
```radioss
/INTER/TYPE2/70
DirectShellTie_Spot25
# grnd_IDs  surf_IDm    Ignore  Spotflag     Level     Idel2             dsearch
      1201      1202         1        25         0         0             10.0000
#       Fscale_stiff
            1.000000
```

---

## 5. General Contact (`/INTER/TYPE7`) & Solid Exterior Surfaces

- **Solid PART master surface**: MUST use **`/SURF/PART/EXT/<id>`** (plain `/SURF/PART/<id>` throws fatal `ERROR 1104` on solid parts!).
- Standard `/INTER/TYPE7`:
```radioss
/INTER/TYPE7/201
Type7_Impactor_to_OHG
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
       810       901         4         0         2                   0         2
#          Fscalegap             GAP_MAX             Fpenmax
              0.8000
#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap
              1.0000                                                                     2
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.2500              1.0000
#      IBC                        Inacti                VisS                VisF              Bumult
                                       6
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID
         0         0                                       2
```
- **Friction (`Fric`)**: Wood-on-steel impactor `0.25` (or `0.30`); OHG self-contact `0.15`; Steel-to-steel mount flanges `0.20` (`Fscalegap=0.5, Gapmin=0.5`).
- **Performance tip**: For 45 kg 10-drop dynamic, put only upper roof/rail parts (`Z_max > Z_roof - 300 mm`) into drop & self-contact `TYPE7` (~2× faster sorting). For 1360 kg heavy impact, include **ALL OHG shell parts** in both `TYPE7` impact and self-contact.

---

## 6. Loads: 10-Drop Ballistic Launch + Crane Lift vs Heavy Impact

- **Gravity**: `/FUNCT` constant `0.00981`, `/GRAV` Dir `Z`, `Fscale_Y = -1.0`.
- **10-Drop (`STAGE_MS = 80.0 ms`, `10` stages = `800 ms`)**:
  - Drop 1: `/INIVEL/TRA` `Vz = -5.3977` (at `15 mm` gap).
  - Drops `k = 2..10`: Launch `/IMPVEL` with `Tstart = 0.0`, **`Tstop = 80*(k-1) + 0.5`** (holds `Vz = 0` from `0` to `t0 - 0.1`, ramps to `5.3977` at `t0`, releases at `t0 + 0.5` BEFORE touching roof!).
  - Drops `k = 1..9`: Crane-lift `/IMPVEL` with `Tstart = 80*k - 8.0`, `Tstop = 1100.0` (ramps `0 → +9.0 mm/ms` over `1 ms`, lifts `+63 mm` clear off roof, returns to `Vz = 0` and holds frozen until end!).
- **Engine files**:
  - **Dynamic (`0001..0010.rad`)**: `/RUN/<name>/<k>/` to `80*k`, `/DT/NODA/CST/0` `0.9  0.0008`, `/ADYREL` ONLY in settling tail `[80*(k-1)+45, 80*k-8]`, `/TFILE/0 0.2`, `/H3D/DT 0.0  2.5`.
  - **Heavy Impact (`0001.rad`)**: `/RUN/<name>/1/` to `250.0`, `/DT/NODA/CST/0` `0.9  0.0008`, **NO `/ADYREL`**, `/TFILE/0 0.2`, `/H3D/DT 0.0  2.0`.
