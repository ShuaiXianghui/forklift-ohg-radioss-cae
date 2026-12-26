#RADIOSS STARTER
##==============================================================================
## Standard Shell, Bolt & Weld Property Library for Forklift Overhead Guards
## Unit System: kg - mm - ms (Force: kN, Stiffness: kN/mm, Moment: kN*mm)
## Note on Bolt Properties:
##   - Post-Processing Check Method: Ifail = 0 (do NOT delete bolts during run)
##   - Physical Axial Stiffness: K1 = E*As / L_eff (L_eff = 30 mm baseline)
##   - Physical Shear Stiffness: K2 = K3 = G*As / L_eff (G = 81.4 GPa)
##   - Recalculate for custom L_eff via: python tools/bolt_post_check.py --calc-stiffness
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## Standard QEPH Large-Strain Shell Properties (Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1)
## Note: Use Ismstr=4 (full geometric nonlinearity) — NEVER Ismstr=2 (small strain over-stiffens large dents!)
/PROP/SHELL/100
Shell_QEPH_t2p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           2.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/101
Shell_QEPH_t2p5
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           2.5                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/102
Shell_QEPH_t3p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           3.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/103
Shell_QEPH_t4p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           4.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/104
Shell_QEPH_t5p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           5.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/105
Shell_QEPH_t6p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           6.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/106
Shell_QEPH_t8p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                           8.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/107
Shell_QEPH_t10p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                          10.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/108
Shell_QEPH_t12p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                          12.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/109
Shell_QEPH_t16p0
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0         0
#                 Hm                  Hf                  Hr                  Dm                  Dn
                0.01                0.01                0.01                 0.0                 0.0
#        N                         Thick              Ashear              Ithick     Iplas
         5                          16.0                                       1         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## Standard HEPH Solid Property (Isolid=24) for Thick Mounting Blocks / Brackets / Bench
/PROP/SOLID/140
Solid_HEPH_ThickBlock
#   Isolid    Ismstr      Iale     Icpre  Itetra10     Inpts   Itetra4    Iframe                  Dn
        24
#                 qa                  qb                   h              Lambda                  Mu

#         deltaT_min            Vdef_min            Vdef_max             ASP_max             COL_min

#     Ndir sphpartID  Icontrol

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
##
## Bolt M10 (As = 58.0 mm^2, L_eff = 30 mm): K1=406.0 kN/mm, K2=K3=157.3 kN/mm
## Note: Mass=0.05 kg keeps spring natural dt > 0.0005 ms without excessive inertia error
/PROP/SPR_BEAM/110
Bolt_M10_Leff30_PostCheck
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
                0.05                 2.0         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
               406.0                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                         0.0                 0.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
               157.3                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                         0.0                 0.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
               157.3                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                         0.0                 0.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
              2000.0                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
              2000.0                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
              2000.0                 0.0                 0.0                 0.0                 0.0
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
##
## Bolt M12 (As = 84.3 mm^2, L_eff = 30 mm): K1=590.1 kN/mm, K2=K3=228.7 kN/mm
/PROP/SPR_BEAM/112
Bolt_M12_Leff30_PostCheck
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
                0.08                 3.0         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
               590.1                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                         0.0                 0.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
               228.7                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                         0.0                 0.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
               228.7                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                         0.0                 0.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
              3500.0                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
              3500.0                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
              3500.0                 0.0                 0.0                 0.0                 0.0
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
##
## Bolt M14x1.5 Fine Pitch, Grade 8.8 (As = 125.0 mm^2, L_eff = 30 mm)
## GB/T 3098.1: Ft_yield = 80.0 kN, V_yield = 48.0 kN, Ft_ult = 100.0 kN, V_ult = 60.0 kN
## Physical stiffness (E=210 GPa, G=81.4 GPa): K1=875.0, K2=K3=339.15 kN/mm; K4=6747.1, K5=K6=8703.8 kN*mm/rad
/PROP/SPR_BEAM/114
Bolt_M14x1p5_Gr8p8_Leff30
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
                0.10                 4.0         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
              875.00                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                         0.0                 0.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
              339.15                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                         0.0                 0.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
              339.15                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                         0.0                 0.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
              6747.1                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
              8703.8                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
              8703.8                 0.0                 0.0                 0.0                 0.0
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
##
## Bolt M16 Coarse Pitch (As = 157.0 mm^2, L_eff = 30 mm): K1=1099.0 kN/mm, K2=K3=425.9 kN/mm
/PROP/SPR_BEAM/116
Bolt_M16_Leff30_PostCheck
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
                0.15                 6.0         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
              1099.0                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                         0.0                 0.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
               425.9                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                         0.0                 0.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
               425.9                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                         0.0                 0.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
              6000.0                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
              6000.0                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
              6000.0                 0.0                 0.0                 0.0                 0.0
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
##
## Bolt M16x1.5 Fine Pitch, Grade 8.8 (As = 167.0 mm^2, L_eff = 30 mm)
## GB/T 3098.1: Ft_yield = 106.88 kN, V_yield = 64.13 kN, Ft_ult = 133.60 kN, V_ult = 80.16 kN
## Physical stiffness (E=210 GPa, G=81.4 GPa): K1=1169.0, K2=K3=453.10 kN/mm; K4=12042.9, K5=K6=15535.4 kN*mm/rad
/PROP/SPR_BEAM/117
Bolt_M16x1p5_Gr8p8_Leff30
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
                0.15                 6.0         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
             1169.00                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                         0.0                 0.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
              453.10                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                         0.0                 0.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
              453.10                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                         0.0                 0.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
             12042.9                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
             15535.4                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
             15535.4                 0.0                 0.0                 0.0                 0.0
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
##
## Standard Fillet Weld Spring Property (Prefer /INTER/TYPE2 Spotflag=25 or shared nodes)
/PROP/SPR_BEAM/120
Weld_Line_Standard_Stiff
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
                0.05                 1.0         0         0         0         0         0         0
#                 K1                  C1                  A1                  B1                  D1
               800.0                 0.0                 0.0                 0.0                 0.0
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1
                   0                                                         0.0                 0.0
#                 F1                  E1             Ascale1             Hscale1
                 0.0                 0.0                 0.0                 0.0
#                 K2                  C2                  A2                  B2                  D2
               600.0                 0.0                 0.0                 0.0                 0.0
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2
                   0                                                         0.0                 0.0
#                 F2                  E2             Ascale2             Hscale2
                 0.0                 0.0                 0.0                 0.0
#                 K3                  C3                  A3                  B3                  D3
               600.0                 0.0                 0.0                 0.0                 0.0
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3
                   0                                                         0.0                 0.0
#                 F3                  E3             Ascale3             Hscale3
                 0.0                 0.0                 0.0                 0.0
#                 K4                  C4                  A4                  B4                  D4
              5000.0                 0.0                 0.0                 0.0                 0.0
# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4
                   0                                                         0.0                 0.0
#                 F4                  E4             Ascale4             Hscale4
                 0.0                 0.0                 0.0                 0.0
#                 K5                  C5                  A5                  B5                  D5
              5000.0                 0.0                 0.0                 0.0                 0.0
# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5
                   0                                                         0.0                 0.0
#                 F5                  E5             Ascale5             Hscale5
                 0.0                 0.0                 0.0                 0.0
#                 K6                  C6                  A6                  B6                  D6
              5000.0                 0.0                 0.0                 0.0                 0.0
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
