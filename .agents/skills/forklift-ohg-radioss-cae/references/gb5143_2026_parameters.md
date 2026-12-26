# GB/T 5143-2026 (IDT ISO 6055:2023) Technical Parameters Reference

> Effective date: **2027-02-01** (replaces `GB/T 5143-2008`). Identical adoption (`IDT`) of `ISO 6055:2023`.

---

## 1. Test Sequence & Modeling Strategy (Cl. 4.4.1.2)

- **Physical test**: Uses the **same single overhead guard** and identical mounting hardware — **10-drop dynamic test (4.4.2) first**, followed by **single-drop heavy impact test (4.4.3)**.
- **Standard CAE practice**:
  - Run dynamic and heavy impact **in parallel** on clean meshes (heavy impact energy `32,640 J` is ~50× a single `662 J` drop; a passing dynamic guard has `≤ 20 mm` localized roof dent).
  - Reserve an internal safety margin of **`≥ 270 mm`** clearance (`250 mm` limit + `20 mm` dynamic allowance) during separate runs. Only chain `0001..0011` sequentially when impact clearance falls in the borderline `250–270 mm` band.

---

## 2. Dynamic Test — 45 kg × 10 Drops (Cl. 4.4.2 & 4.5.1)

### 2.1 Drop Object Specification (Cl. 4.4.2.2)
- **Mass**: **`45.0 kg`**
- **Impact face**: **`300 × 300 mm`** square, flat impact face substantially parallel to roof
- **Material**: Wood with density `≥ 600 kg/m³`, minimum thickness `50 mm` (standard solid cube `300×300×300 mm`, calibrated `E = 12 GPa`, `RHO = 1.6742E-6 kg/mm³` for `Isolid=24` Hex8 → exact `45.000 kg`, `Ixx = Iyy = Izz = 6.86E+05 kg·mm²`)
- **Edge & corner fillets**: Radius **`R = 10 (+5 / -0) mm`** on all edges and corners (model `R = 10.0 mm`)

### 2.2 Drop Height, Energy & Velocity (Cl. 4.4.2.3)
- **Free-fall height**: **`h = 1.50 m`** above top of OHG
- **Energy per drop**: $E = m g h = 45 \times 9.81 \times 1.50 = \mathbf{662.18\ \text{J}}$ (`661.5 J` at `g = 9.8`)
- **Contact impact speed**: $v_{\text{impact}} = \sqrt{2 \times 9.81 \times 1.50} = \mathbf{5.4249\ \text{mm/ms}}$
- **Air-gap compensation**: If block bottom sits at air gap $h_{\text{gap}}$ (`10–15 mm`) above roof with gravity active:
  $$v_{\text{launch}} = \sqrt{2 \times 9.81 \times (1.50 - h_{\text{gap}} / 1000)}$$
  (For `h_gap = 15 mm` → `v_launch = 5.3977 mm/ms`.)

### 2.3 Exact 10-Drop Locations (Cl. 4.4.2.3, Fig. 2 & Fig. 3)
- **Reference point**: Seat Index Point **`SIP`** (per `ISO 5353`, seat in mid-position) for seated trucks, or **`STIP`** (per `GB/T 32272.1-2015` Fig. 4) for stand-on trucks.
- **Drop 1**: Directly above `SIP` / `STIP` (center of circle).
- **Drops 2..10**: Evenly distributed (**`40°` spacing**) on a **`Ø600 mm` (`R = 300 mm`) circle** centered directly above `SIP` / `STIP`:
  - **Viewing direction**: **Top-down plan view (俯视图, looking from `+Z` toward `-Z`) — CLOCKWISE!**
  - **Anchor rule**: One of the 9 circle points (Drop 2) **MUST lie directly on the vehicle's forward travel axis** (Fig. 2 arrow `a`).
  - **In right-handed coordinates (`+Z` up, forward angle `θ₀ = atan2(u_y, u_x)`)**:
    $$x_k = x_{\text{SIP}} + 300 \cos(\theta_0 - 40^\circ \cdot (k-2)), \quad y_k = y_{\text{SIP}} + 300 \sin(\theta_0 - 40^\circ \cdot (k-2)) \quad (k = 2 \dots 10)$$
  - **Edge overhang rule (Fig. 3a/3b)**: If any circle point center falls outside the OHG roof outer edge, shift it **radially inward toward `SIP`** until the block center strikes the roof outer edge.

### 2.4 Pass/Fail Criteria (Cl. 4.5.1, Fig. 5 & Fig. 6)
1. **Zero structural separation** of OHG members or accessories.
2. **Permanent vertical deformation** measured within a `Ø600 mm` circle on the **underside of the roof** directly above `SIP` / `STIP`: **`≤ 20 mm`**.
3. **Minimum clearance under dynamic test** (especially for transparent glazing in Drop 1):
   - Seated truck: vertical distance from `SIP` to underside of roof **`≥ 863 mm`** (nominal undeformed design minimum `≥ 903 mm` per Cl. 4.3.3).
   - Stand-on truck: vertical distance from `STIP` to underside of roof **`≥ 1865 mm`** (undeformed minimum `≥ 1905 mm` per Cl. 4.3.4).

---

## 3. Heavy Drop Impact Test — Single Drop (Cl. 4.4.3 & 4.5.2)

### 3.1 Table 1 — Impact Energy, Mass & Velocity by Rated Capacity

| Rated Capacity `Q` (kg) | Impact Energy `E_test` (J) | Min Load Mass `m` (kg) | Drop Height `l_drop = E/(9.8m)` (m) | Exact Contact Speed `v = sqrt(2E/m)` (mm/ms) | Launch Speed `v_init` at `10 mm` Gap (mm/ms) |
|---|---:|---:|---:|---:|---:|
| `≤ 1000` | `3,600` | `340` | `1.080` | `4.6018` | `4.5804` |
| `1001 ~ 1500` | `5,400` | `340` | `1.621` | `5.6360` | `5.6186` |
| `1501 ~ 2500` | `10,800` | `680` | `1.621` | `5.6360` | `5.6186` |
| `2501 ~ 3500` | `21,760` | `1,360` | `1.633` | `5.6569` | `5.6395` |
| **`3501 ~ 6500` (5t)** | **`32,640`** | **`1,360`** | **`2.449`** | **`6.9282`** | **`6.9140`** |
| `6501 ~ 10000` | `43,520` | `1,360` | `3.265` | `8.0000` | `7.9877` |
| `> 10000` | `48,960` | `1,360` | `3.673` | `8.4853` | `8.4737` |

### 3.2 Impact Load Geometry & Positioning (Cl. 4.4.3.2, 4.4.3.3, Fig. 4)
- **Construction**: Timber planks (`40–50 mm` thick × `90–100 mm` wide) strapped with `≥ 3` metal bands (1 center + 2 within `900 mm` of ends); alternative steel/timber rig permitted if impact severity is not reduced.
- **Length**: **`3600 ~ 3700 mm`**, oriented **PERPENDICULAR to the vehicle longitudinal centerline** (`X` axis when `Y` is front/rear).
- **Width**: **`≤ 1000 mm`** (standard `1000 mm` along vehicle front-rear `Y` axis).
- **Positioning**: Centered directly above the **OHG geometric centerline** (Fig. 4, label `1`), impact face horizontal, dropping freely once.
- **Doors**: Non-self-closing or removable cab doors must be excluded from the test/model (Cl. 4.4.3.1).

### 3.3 Pass/Fail Criteria (Cl. 4.5.2, Fig. 7 & Fig. 8)
- **Seated truck**: Permanent vertical clearance between horizontal plane tangent to **underside of OHG at operator position** and horizontal plane tangent to **top surface of steering wheel**: **`≥ 250 mm`**.
- **Stand-on truck**: Permanent vertical clearance between underside of OHG and operator standing platform: **`≥ 1625 mm`**.
- **Roof opening rule (Cl. 4.3.1)**: Roof openings must not allow a **`Ø150 mm`** sphere to pass through.
