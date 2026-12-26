#RADIOSS STARTER
##==============================================================================
## Standard Steel Material & Failure Library for Forklift Overhead Guards (OHG)
## Unit System: kg - mm - ms (Force: kN, Stress/Modulus: GPa, Energy: J)
## Compatible with Radioss 2022 / 2024 / 2025 / 2026.1
##
## Unified Three-Tier Material Strategy (Verified Ductile BIQUAD Baseline):
##   - IDs 1..6  (Engineering Validated Baseline):
##       MAT 1 = Q235  (/MAT/PLAS_JOHNS + /FAIL/BIQUAD explicit C4=0.48, P_THICKFAIL=0.80, EL_REF=5.0)
##       MAT 2 = Q355  (/MAT/PLAS_JOHNS + /FAIL/BIQUAD explicit C4=0.38, P_THICKFAIL=0.80, EL_REF=5.0)
##       MAT 3 = Q235e (/MAT/ELAST Rigid Impactor / Bench — NEVER attach /FAIL/BIQUAD!)
##       MAT 4 = BS600 (/MAT/PLAS_JOHNS + /FAIL/BIQUAD explicit C4=0.25, P_THICKFAIL=0.80, EL_REF=5.0)
##       MAT 5 = Bolt_Gr8.8 (/MAT/PLAS_JOHNS for solid/cylinder bolts, Rp0.2=0.64, Rm=0.80 GPa)
##       MAT 6 = Wood_45kg  (/MAT/ELAST 45kg hardwood dynamic drop block, 300x300x300 mm -> 45.0 kg)
##   - IDs 101..103 (Dual-Track Tabulated /MAT/LAW36):
##       MAT 101 = Q235B Design Lower-Bound (conservative yield + DOE)
##       MAT 102 = Q235B Calibration Baseline (replace /FUNCT/1002 with GB/T 228.1 test)
##       MAT 103 = Q355B Design Lower-Bound
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## Mesh-Size Regularization Scale Curve for /FAIL/BIQUAD (EL_REF = 5.0 mm)
/FUNCT/1010
BIQUAD_Mesh_Scale_ELREF5
#                  X                   Y
                 2.0                1.35
                 4.0                1.08
                 5.0                1.00
                 8.0                0.84
                12.0                0.72
                20.0                0.60
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## ==================== TIER 1: VALIDATED ENGINEERING BASELINE (IDs 1..4) ====================
##
## MAT 1: Q235 (/MAT/PLAS_JOHNS + Cowper-Symonds Strain Rate with Fsmooth=1, F_cut=1.0 kHz)
/MAT/PLAS_JOHNS/1
Q235_OHG_Baseline
#              RHO_I
7.80000000000000E-06
#                  E                  Nu     Iflag        VP                Pmin
               212.0               0.288         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
                0.30                0.46                0.251.00000000000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0400              0.0010         1         1              1.0000
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## FAIL 1: Q235 Ductile BIQUAD (verified: explicit C4=0.48, P_THICKFAIL=0.80, FCT_IDEL=1010)
/FAIL/BIQUAD/1
#                 C1                  C2                  C3                  C4                  C5
              1.2000              0.6000              0.4500              0.4800              0.8500
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 2: Q355 (/MAT/PLAS_JOHNS + Strain Rate)
/MAT/PLAS_JOHNS/2
Q355_OHG_Baseline
#              RHO_I
7.85000000000000E-06
#                  E                  Nu     Iflag        VP                Pmin
               206.0               0.280         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
                0.38                0.55                0.251.00000000000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0350              0.0010         1         1              1.0000
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## FAIL 2: Q355 Ductile BIQUAD (explicit C4=0.38, P_THICKFAIL=0.80, FCT_IDEL=1010)
/FAIL/BIQUAD/2
#                 C1                  C2                  C3                  C4                  C5
              0.9500              0.4800              0.3500              0.3800              0.6800
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 3: Rigid Steel Impactor / Test Bench Structural Elastic Material (NO BIQUAD!)
/MAT/ELAST/3
Q235e_RigidTool
#              RHO_I
7.85000000000000E-06
#                  E                  nu
               212.0               0.288
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 4: BS600 High-Strength Steel (/MAT/PLAS_JOHNS + Strain Rate)
/MAT/PLAS_JOHNS/4
BS600_OHG_Baseline
#              RHO_I
7.85000000000000E-06
#                  E                  Nu     Iflag        VP                Pmin
               206.0               0.280         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
                0.60                0.65                0.151.00000000000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0250              0.0010         1         1              1.0000
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## FAIL 4: BS600 BIQUAD (explicit C4=0.25, P_THICKFAIL=0.80, FCT_IDEL=1010)
/FAIL/BIQUAD/4
#                 C1                  C2                  C3                  C4                  C5
              0.6500              0.3200              0.2200              0.2500              0.4500
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 5: Bolt Grade 8.8 (GB/T 3098.1: Rp0.2=640 MPa, Rm=800 MPa) for Cylinder/Solid Bolts
/MAT/PLAS_JOHNS/5
Bolt_Gr8p8_GB3098
#              RHO_I
7.85000000000000E-06
#                  E                  Nu     Iflag        VP                Pmin
               210.0               0.290         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
                0.64                0.80                0.101.00000000000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0150              0.0010         1         1              1.0000
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 6: 45 kg Hardwood Dynamic Drop Block (300x300x300 mm solid = 2.7e7 mm^3 -> rho=1.6667e-6 -> 45.0 kg)
/MAT/ELAST/6
Wood_45kg_DropBlock
#              RHO_I
1.66670000000000E-06
#                  E                  nu
                12.0               0.300
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## ==================== TIER 2: TABULATED /MAT/LAW36 DUAL-TRACK (IDs 101..103) ====================
##
## 1) Hardening Curve: Q235B Design Lower-Bound (True Stress [GPa] vs Plastic Strain)
##    ReL >= 0.235 GPa (235 MPa), Rm >= 0.375 GPa (engineering) -> ~0.46 GPa true
/FUNCT/1001
Q235B_Design_LowerBound_Hardening
#                  X                   Y
                 0.0               0.235
               0.015               0.240
               0.050               0.335
               0.100               0.395
               0.180               0.455
               0.250               0.480
               0.500               0.510
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 2) Hardening Curve: Q235B Calibration Baseline (Replace with GB/T 228.1 coupon tests!)
/FUNCT/1002
Q235B_Calibration_Baseline_Hardening
#                  X                   Y
                 0.0               0.285
               0.012               0.292
               0.050               0.385
               0.100               0.445
               0.180               0.505
               0.250               0.535
               0.500               0.565
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 3) Hardening Curve: Q355B Design Lower-Bound (ReL >= 0.355 GPa)
/FUNCT/1003
Q355B_Design_LowerBound_Hardening
#                  X                   Y
                 0.0               0.355
               0.010               0.362
               0.050               0.465
               0.100               0.535
               0.160               0.585
               0.220               0.610
               0.500               0.640
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 101: Q235B Design Lower-Bound (/MAT/LAW36 PLAS_TAB, Official 2022/2026 Format)
## Note: Set N_funct=2..4 and append dynamic coupon curves (Eps_dot = 0.001, 0.01, 0.1 ms^-1)
##       once Phase 2 high-speed tensile tests are completed.
/MAT/LAW36/101
Q235B_Design_LowerBound
#              RHO_I
7.80000000000000E-06
#                  E                  Nu           Eps_p_max               Eps_t               Eps_m
               212.0               0.288                 0.0                 0.0                 0.0
#  N_funct  F_smooth              C_hard               F_cut               Eps_f        VP
         1         1                 0.0                 1.0                 0.0         1
#  fct_IDp              Fscale   fct_IDE                EInf                  CE

# func_ID1  func_ID2  func_ID3  func_ID4  func_ID5
      1001
#           Fscale_1            Fscale_2            Fscale_3            Fscale_4            Fscale_5
                 1.0
#          Eps_dot_1           Eps_dot_2           Eps_dot_3           Eps_dot_4           Eps_dot_5
                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 102: Q235B Calibration Baseline (/MAT/LAW36 PLAS_TAB)
/MAT/LAW36/102
Q235B_Calibration_Baseline
#              RHO_I
7.80000000000000E-06
#                  E                  Nu           Eps_p_max               Eps_t               Eps_m
               212.0               0.288                 0.0                 0.0                 0.0
#  N_funct  F_smooth              C_hard               F_cut               Eps_f        VP
         1         1                 0.0                 1.0                 0.0         1
#  fct_IDp              Fscale   fct_IDE                EInf                  CE

# func_ID1  func_ID2  func_ID3  func_ID4  func_ID5
      1002
#           Fscale_1            Fscale_2            Fscale_3            Fscale_4            Fscale_5
                 1.0
#          Eps_dot_1           Eps_dot_2           Eps_dot_3           Eps_dot_4           Eps_dot_5
                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 103: Q355B Design Lower-Bound (/MAT/LAW36 PLAS_TAB)
/MAT/LAW36/103
Q355B_Design_LowerBound
#              RHO_I
7.80000000000000E-06
#                  E                  Nu           Eps_p_max               Eps_t               Eps_m
               206.0               0.280                 0.0                 0.0                 0.0
#  N_funct  F_smooth              C_hard               F_cut               Eps_f        VP
         1         1                 0.0                 1.0                 0.0         1
#  fct_IDp              Fscale   fct_IDE                EInf                  CE

# func_ID1  func_ID2  func_ID3  func_ID4  func_ID5
      1003
#           Fscale_1            Fscale_2            Fscale_3            Fscale_4            Fscale_5
                 1.0
#          Eps_dot_1           Eps_dot_2           Eps_dot_3           Eps_dot_4           Eps_dot_5
                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## FAIL 101: Explicit BIQUAD Card for LAW36 MAT 101 (M_FLAG=0, C4=0.48, P_THICKFAIL=0.80, EL_REF=5.0)
/FAIL/BIQUAD/101
#                 C1                  C2                  C3                  C4                  C5
              1.2000              0.6000              0.4500              0.4800              0.8500
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
