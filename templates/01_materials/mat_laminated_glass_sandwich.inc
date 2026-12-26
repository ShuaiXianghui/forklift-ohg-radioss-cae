#RADIOSS STARTER
##==============================================================================
## Tempered Laminated Glass Sandwich Model Template (GB/T 5143-2026 Cl. 4.4.4)
## Unit System: kg - mm - ms (Force: kN, Stress/Modulus: GPa, Energy: J)
## Architecture:
##   Layer 1 (Outer Tempered Glass Shell) -> /MAT/LAW27 (Brittle Glass)
##   Layer 2 (Middle PVB Interlayer)      -> /MAT/LAW42 (Ogden) or /MAT/LAW36
##   Layer 3 (Inner Tempered Glass Shell) -> /MAT/LAW27 (Brittle Glass)
##   Perimeter Bonding (PU Adhesive)      -> /MAT/LAW59 (Cohesive) or /PROP/SPR_BEAM
## IMPORTANT: Parameter values below are initial engineering baselines awaiting
##            Phase 2 small-sample calibration (-20 C / +23 C / +60 C, ISO 16936-1 P4A).
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## MAT 201: Outer & Inner Tempered Glass (/MAT/LAW27 Brittle Elasto-Plastic)
## Soda-lime tempered glass: rho=2.5e-6 kg/mm^3, E=70 GPa, nu=0.22
## Tensile brittle failure parameters (Eps_t1/Eps_m1/d_max1) require ball-drop tuning
/MAT/LAW27/201
Tempered_Glass_Brittle_LAW27
#              RHO_I
          2.5000E-06
#                  E                  Nu
                70.0               0.220
#                  a                   b                   n            SIG_max0
               0.085               0.010                 1.0               0.120
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut
                 0.0                 1.0         0         0                 0.0
#             Eps_t1              Eps_m1              d_max1              Eps_f1
             0.00120             0.00160               0.999             0.00180
#             Eps_t2              Eps_m2              d_max2              Eps_f2
             0.00120             0.00160               0.999             0.00180
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## Temperature-Dependent PVB Interlayer Hardening Curves (True Stress [GPa] vs Strain)
## MUST test dumbbell tensile coupons at -20 C, +23 C, and +60 C (GB/T 5143-2026 4.4.4)
/FUNCT/2001
PVB_23C_Baseline_Curve
#                  X                   Y
                 0.0              0.0060
                0.20              0.0120
                0.50              0.0180
                1.00              0.0280
                1.50              0.0420
                2.00              0.0600
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FUNCT/2002
PVB_Plus60C_Softened_Curve_Placeholder
#                  X                   Y
                 0.0              0.0020
                0.20              0.0045
                0.50              0.0070
                1.00              0.0110
                1.50              0.0160
                2.00              0.0220
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FUNCT/2003
PVB_Minus20C_Stiffened_Curve_Placeholder
#                  X                   Y
                 0.0              0.0220
                0.15              0.0380
                0.40              0.0520
                0.80              0.0720
                1.20              0.0900
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## MAT 202: PVB Interlayer (/MAT/LAW36 Elasto-Plastic Viscoelastic Equivalent)
## rho=1.07e-6 kg/mm^3, E_23C=0.050 GPa (50 MPa dynamic effective), nu=0.49
## Switch F1 between 2001 (23C), 2002 (+60C), 2003 (-20C) and update E accordingly
/MAT/LAW36/202
PVB_Interlayer_23C_Baseline
#              RHO_I
          1.0700E-06
#                  E                  Nu           Eps_p_max               Eps_t               Eps_m
               0.050               0.490                 0.0                 1.6                 1.9
#  N_funct  F_smooth              C_hard               F_cut               Eps_f        VP
         1         1                 0.0                 0.0                 2.1         1
#  fct_IDp              Fscale   fct_IDE                EInf                  CE

# func_ID1  func_ID2  func_ID3  func_ID4  func_ID5
      2001
#           Fscale_1            Fscale_2            Fscale_3            Fscale_4            Fscale_5
                 1.0
#          Eps_dot_1           Eps_dot_2           Eps_dot_3           Eps_dot_4           Eps_dot_5
                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## MAT 203: Polyurethane Structural Adhesive Cohesive Solid (/MAT/LAW59 CONNECT)
## For perimeter bonding between glass assembly and steel OHG frame (8-node solid layer)
## Calibrate E, G and normal/tangent yield curves via lap-shear & T-peel tests at 23C and +60C
/MAT/LAW59/203
PU_Adhesive_Cohesive_Baseline
#              RHO_I
          1.2000E-06
#                  E                   G     Imass     Icomp               Ecomp
               0.015               0.005         0         0                 0.0
#   NB_fct   Fsmooth                Fcut
         0         0                 0.0
# YFun_IDN  YFun_IDT              SR_ref          Fscale_yld
         0         0                 0.0                 1.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## PROP 201: Equivalent Perimeter PU Adhesive Spring (/PROP/SPR_BEAM)
## Alternative to solid cohesive layer when bonding shell edge nodes to frame
/PROP/SPR_BEAM/201
PU_Adhesive_Equiv_Spring
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
              0.0005               0.001         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
                0.50                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                        -2.0                 4.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
                0.20                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                        -4.0                 4.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
                0.20                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                        -4.0                 4.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
                 1.0                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
                 1.0                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
                 1.0                 0.0                 0.0                 0.0                 0.0
# fct_ID16        H6  fct_ID26  fct_ID36  fct_ID46                     DeltaMin6           DeltaMax6
                   0                                                         0.0                 0.0
#                 F6                  E6             Ascale6             Hscale6
                 0.0                 0.0                 0.0                 0.0
#                 Vo                  Wo                Fcut   Fsmooth
                 0.0                 0.0
#                 c1                  n1              alpha1               beta1
                 0.0                 0.0                 0.0                 0.0
#                 c2                  n2              alpha2               beta2
                 0.0                 0.0                 0.0                 0.0
#                 c3                  n3              alpha3               beta3
                 0.0                 0.0                 0.0                 0.0
#                 c4                  n4              alpha4               beta4
                 0.0                 0.0                 0.0                 0.0
#                 c5                  n5              alpha5               beta5
                 0.0                 0.0                 0.0                 0.0
#                 c6                  n6              alpha6               beta6
                 0.0                 0.0                 0.0                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
