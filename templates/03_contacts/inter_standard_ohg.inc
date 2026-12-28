#RADIOSS STARTER
##==============================================================================
## Standard Contact Interface Templates for Forklift Overhead Guard Impact/Drop
## Replace surf_ID / grnod_ID placeholders (9001..9011) with model set IDs
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## 1) Impactor-to-OHG Primary Penalty Contact (/INTER/TYPE7)
##    Istf=4 (min master/slave stiffness), Igap=2 (variable gap), Inacti=6, Idel=2
##    Fric: 0.25 for steel rig, 0.35 for timber face
/INTER/TYPE7/301
Impactor_to_OHG_TYPE7
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
      9001      9002         4         0         2                   0         2         0         0
#         Fscale_gap             Gap_max             Fpenmax
                 0.0                 0.0                 0.8
#              Stmin               Stmax                                   dtmin  Irem_gap   Irem_i2
                 1.0                 0.0
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.2500              0.5000              0.0000              0.0000
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6              0.0500              1.0000              0.0000
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID
         0         0              0.0000         2         0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## 2) Edge-to-Edge Contact (/INTER/TYPE11) for Square Tube Corners & Impactor Edges
/INTER/TYPE11/302
Edge_to_Edge_TYPE11
# line_IDs  line_IDm      Istf      Ithe      Igap  Irem_gap      Idel
      9003      9004         4         0         0         0         2
#              Stmin               Stmax          %mesh_size               dtmin
              0.0000              0.0000              0.0000              0.0000
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.2000              0.5000              0.0000              0.0000
#      IBC                        Inacti                VisS                VisF
       000                             6              0.0500              1.0000
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID
         0         0              0.0000         2         0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## 3) OHG Self-Contact (/INTER/TYPE7) to Prevent Buckling Self-Penetration
/INTER/TYPE7/303
OHG_Self_Contact_TYPE7
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
      9005      9006         4         0         2                   0         2         0         0
#         Fscale_gap             Gap_max             Fpenmax
                 0.0                 0.0                 0.8
#              Stmin               Stmax                                   dtmin  Irem_gap   Irem_i2
                 1.0                 0.0
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.1500              0.5000              0.0000              0.0000
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6              0.0500              1.0000              0.0000
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID
         0         0              0.0000         2         0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## 4) Leg Flange-to-Rigid Bench Unilateral Contact (/INTER/TYPE7)
##    Allows tension-side uplift (prying action) while preventing bench penetration
##    CRITICAL: Keep Fscale_gap=1.0 + Inacti=6 (NEVER 0.5 on thick mid-surface flanges,
##    which collapses contact gap to 0 pairs and dumps fake compression into bolts!).
##    Use distinct slave/master /SET/GENERAL IDs (e.g., 812 / 822) for HM 2026.1 import.
/INTER/TYPE7/304
Flange_to_Bench_Unilateral_TYPE7
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
      9007      9008         4         0         2                   0         2         0         0
#         Fscale_gap             Gap_max             Fpenmax
              1.0000                 0.0                 0.8
#              Stmin               Stmax                                   dtmin  Irem_gap   Irem_i2
                 1.0                 0.0
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.2000              0.5000              0.0000              0.0000
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6              0.0500              1.0000              0.0000
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID
         0         0              0.0000         2         0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## 5a) Standard Tied Interface for 1D SPR_BEAM Seam/Spot Welds (/INTER/TYPE2, Spotflag=27, Ignore=1)
##     CRITICAL (Verified on 50 kN Pedestal Seam-Weld Benchmark):
##     - ALWAYS use Spotflag=27 (kinematic spot/seam-weld) for 1D /SPRING (/PROP/SPR_BEAM) weld tips!
##       Spotflag=27 gives 0.00 mm penetration, 0.0% energy error, and lowest DM/M (1.45-2.3%).
##     - NEVER use Spotflag=25 (penalty) on 1D spring weld tips — it allows >10 mm joint slip!
/INTER/TYPE2/305
SeamWeld_1DSpring_TYPE2_Spot27
# grnod_id   surf_id    Ignore  Spotflag     Level   Isearch     Idel2                       dsearch
      9009      9010         1        27         0         0         0                       10.0000

## 5b) Direct Shell-Edge-to-Shell-Face Penalty Tie (/INTER/TYPE2, Spotflag=25, Ignore=1)
##     Use ONLY when tying 2D shell nodes directly onto 2D shell surfaces (NO intermediate 1D spring).
/INTER/TYPE2/307
DirectShellTie_TYPE2_Spot25
# grnod_id   surf_id    Ignore  Spotflag     Level   Isearch     Idel2                       dsearch
      9009      9010         1        25         0         0         0                       10.0000
#       Fscale_stiff
                 1.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## 6) Single-Surface Self-Contact Alternative (/INTER/TYPE24, surf_id2=0, Iedge=1)
/INTER/TYPE24/306
#Title
OHG_Self_Contact_TYPE24
# surf_id1  surf_id2      Istf                       Irem_i2                Idel
      9011         0         4                                                 2
# Grnod_id                         Iedge                               Gap_max_s           Gap_max_m
                                       1
#                                            Igap0     Ipen0            Ipen_max

#              Stfac                Fric                                  Tstart               Tstop
              1.0000              0.1500
#      IBC                        Inacti               ViscS
       000                             5              0.0500
#    Ifric    Ifiltr               Xfreq             sens_ID                                 fric_ID

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
