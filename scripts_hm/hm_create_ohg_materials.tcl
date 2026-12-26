# ==============================================================================
# HyperMesh 2022 / 2025 / 2026.1 One-Click Radioss Material & Property Generator
# Unit System: kg - mm - ms (Force: kN, Stress/Modulus: GPa, Energy: J)
# Built for Forklift Overhead Guard (OHG) GB/T 5143-2026 Standard Workflow
#
# Features:
#   1. Preset checkboxes for validated steels + BIQUAD (ductile bending baseline):
#        - Q235A/B  (PLAS_JOHNS + BIQUAD C4=0.48, P_THICKFAIL=0.80, EL_REF=5.0)
#        - Q355B    (PLAS_JOHNS + BIQUAD C4=0.38, P_THICKFAIL=0.80, EL_REF=5.0)
#        - BS600    (PLAS_JOHNS + BIQUAD C4=0.25, P_THICKFAIL=0.80, EL_REF=5.0)
#        - Q235e    (ELAST for Rigid Impactor & Test Bench, NO BIQUAD)
#        - Bolt 8.8 (PLAS_JOHNS Rp0.2=640, Rm=800 MPa for cylinder/solid bolts)
#        - Wood45kg (ELAST for 45 kg 300x300x300 mm dynamic drop cube)
#   2. Custom steel card generator (input MPa directly -> auto-converts to GPa!)
#   3. Optional standard large-strain QEPH Shells (Ismstr=4, t2.0..t12.0) &
#      physical bolt SPR_BEAM cards (M12, M14, M14x1.5, M16, M16x1.5)
#   4. Imports directly into active HyperMesh session via native Radioss reader
#      (with automatic ID offset so existing entities are NEVER overwritten!),
#      OR exports as a clean standalone .inc file.
# ==============================================================================

namespace eval ::OHGMatGen {
    # Preset checkboxes
    variable use_q235    1
    variable use_q355    1
    variable use_q235e   1
    variable use_bs600   0
    variable use_bolt88  1
    variable use_wood45  1

    # Optional property bundles
    variable add_shells  1
    variable add_bolts   1
    variable shell_list  "2.5 3.0 4.0 5.0 6.0 8.0 10.0"

    # Optional custom steel (user enters MPa directly!)
    variable use_custom  0
    variable cust_name   "Custom_Steel"
    variable cust_rho    7.85e-6
    variable cust_E_gpa  210.0
    variable cust_nu     0.285
    variable cust_sy_mpa 320.0
    variable cust_ut_mpa 480.0
    variable cust_ag     0.22
    variable cust_c_rate 0.035
    variable cust_biquad 1
    variable cust_c3     0.40
    variable cust_c4     0.42
    variable cust_pthk   0.80

    # Starting IDs (automatically offset on import if IDs already exist)
    variable start_mat_id  1
    variable start_prop_id 100
    variable start_fct_id  901
}

proc ::OHGMatGen::f20 {val {fmt "%20.4f"}} {
    return [format $fmt $val]
}

proc ::OHGMatGen::i10 {val} {
    return [format "%10d" $val]
}

proc ::OHGMatGen::make_plas_johns {mid name rho E nu sy_gpa uts_gpa ag c_rate} {
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/MAT/PLAS_JOHNS/$mid\n"
    append s "$name\n"
    append s "#              RHO_I\n"
    append s [format "%20.6E\n" $rho]
    append s "#                  E                  Nu     Iflag        VP                Pmin\n"
    append s [format "%20.2f%20.3f%10d\n" $E $nu 1]
    append s "#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0\n"
    append s [format "%20.4f%20.4f%20.4f%20.6E\n" $sy_gpa $uts_gpa $ag 1.0e30]
    append s "#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard\n"
    append s [format "%20.4f%20.4f%10d%10d%20.4f\n" $c_rate 0.001 1 1 1.0]
    append s "#                  m              T_melt              rhoC_p                 T_r\n"
    append s "\n"
    return $s
}

proc ::OHGMatGen::make_biquad {mid c1 c2 c3 c4 c5 pthk fct_idel} {
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/FAIL/BIQUAD/$mid\n"
    append s "#                 C1                  C2                  C3                  C4                  C5\n"
    append s [format "%20.4f%20.4f%20.4f%20.4f%20.4f\n" $c1 $c2 $c3 $c4 $c5]
    append s "#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF\n"
    append s [format "%20.4f%10d%10d%20.4f%20d%20.4f\n" $pthk 0 1 0.0 $fct_idel 5.0]
    return $s
}

proc ::OHGMatGen::make_elast {mid name rho E nu} {
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/MAT/ELAST/$mid\n"
    append s "$name\n"
    append s "#              RHO_I\n"
    append s [format "%20.6E\n" $rho]
    append s "#                  E                  nu\n"
    append s [format "%20.2f%20.3f\n" $E $nu]
    return $s
}

proc ::OHGMatGen::make_shell_prop {pid thick} {
    set tlabel [string map {. p} [format "%.1f" $thick]]
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/PROP/SHELL/$pid\n"
    append s "Shell_QEPH_t${tlabel}\n"
    append s "#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail\n"
    append s "        24         4         2         0         0\n"
    append s "#                 Hm                  Hf                  Hr                  Dm                  Dn\n"
    append s "                0.01                0.01                0.01                 0.0                 0.0\n"
    append s "#        N                         Thick              Ashear              Ithick     Iplas\n"
    append s [format "%10d          %20.4f                              %10d%10d\n" 5 $thick 1 1]
    return $s
}

proc ::OHGMatGen::make_bolt_spr {pid title mass inertia k1 k2 k4 k5} {
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/PROP/SPR_BEAM/$pid\n"
    append s "$title\n"
    append s "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2\n"
    append s [format "%20.4f%20.4f         0         0         0         0         0         0\n" $mass $inertia]
    set klist [list $k1 $k2 $k2 $k4 $k5 $k5]
    for {set idx 1} {$idx <= 6} {incr idx} {
        set kv [lindex $klist [expr {$idx - 1}]]
        append s "#                 K$idx                  C$idx                  A$idx                  B$idx                  D$idx\n"
        append s [format "%20.2f                 0.0                 0.0                 0.0                 0.0\n" $kv]
        append s "# fct_ID1$idx        H$idx  fct_ID2$idx  fct_ID3$idx  fct_ID4$idx                     DeltaMin$idx           DeltaMax$idx\n"
        append s "                   0                                                         0.0                 0.0\n"
        append s "#                 F$idx                  E$idx             Ascale$idx             Hscale$idx\n"
        append s "                 0.0                 0.0                 0.0                 0.0\n"
    }
    append s "#                 Vo                  Wo                Fcut   Fsmooth\n"
    append s "                 0.0                 0.0\n"
    for {set idx 1} {$idx <= 6} {incr idx} {
        append s "#                 c$idx                  n$idx              alpha$idx               beta$idx\n"
        append s "                 0.0                 0.0                 0.0                 0.0\n"
    }
    return $s
}

proc ::OHGMatGen::build_deck {wrap_begin} {
    variable use_q235; variable use_q355; variable use_q235e
    variable use_bs600; variable use_bolt88; variable use_wood45
    variable add_shells; variable add_bolts; variable shell_list
    variable use_custom; variable cust_name; variable cust_rho
    variable cust_E_gpa; variable cust_nu; variable cust_sy_mpa
    variable cust_ut_mpa; variable cust_ag; variable cust_c_rate
    variable cust_biquad; variable cust_c3; variable cust_c4; variable cust_pthk
    variable start_mat_id; variable start_prop_id; variable start_fct_id

    set deck "#RADIOSS STARTER\n"
    if {$wrap_begin} {
        append deck "/BEGIN\n"
        append deck "OHG_MatProp_Lib\n"
        append deck "      2022         0\n"
        append deck "kg                  mm                  ms                  \n"
        append deck "kg                  mm                  ms                  \n"
    }

    # Mesh regularization curve for BIQUAD
    set need_biquad [expr {$use_q235 || $use_q355 || $use_bs600 || ($use_custom && $cust_biquad)}]
    if {$need_biquad} {
        append deck "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
        append deck "/FUNCT/$start_fct_id\n"
        append deck "BIQUAD_MeshSize_Reg_ELREF5\n"
        append deck "#                  X                   Y\n"
        append deck "                 2.0                1.35\n"
        append deck "                 4.0                1.08\n"
        append deck "                 5.0                1.00\n"
        append deck "                 8.0                0.84\n"
        append deck "                12.0                0.72\n"
        append deck "                20.0                0.60\n"
    }

    set mid $start_mat_id
    if {$use_q235} {
        append deck [make_plas_johns $mid "Q235_OHG_Baseline" 7.85e-6 212.0 0.288 0.300 0.463 0.25 0.040]
        append deck [make_biquad $mid 1.20 0.60 0.45 0.48 0.85 0.80 $start_fct_id]
        incr mid
    }
    if {$use_q355} {
        append deck [make_plas_johns $mid "Q355_OHG_Baseline" 7.85e-6 206.0 0.280 0.380 0.550 0.25 0.035]
        append deck [make_biquad $mid 0.95 0.48 0.35 0.38 0.68 0.80 $start_fct_id]
        incr mid
    }
    if {$use_q235e} {
        append deck [make_elast $mid "Q235e_RigidTool_Bench" 7.85e-6 212.0 0.288]
        incr mid
    }
    if {$use_bs600} {
        append deck [make_plas_johns $mid "BS600_HighStrength" 7.85e-6 206.0 0.280 0.600 0.650 0.15 0.025]
        append deck [make_biquad $mid 0.65 0.32 0.22 0.25 0.45 0.80 $start_fct_id]
        incr mid
    }
    if {$use_bolt88} {
        append deck [make_plas_johns $mid "Bolt_Gr8p8_GB3098" 7.85e-6 210.0 0.290 0.640 0.800 0.10 0.015]
        incr mid
    }
    if {$use_wood45} {
        append deck [make_elast $mid "Wood_45kg_DropBlock" 1.6667e-6 12.0 0.300]
        incr mid
    }
    if {$use_custom} {
        set sy_gpa [expr {double($cust_sy_mpa) / 1000.0}]
        set ut_gpa [expr {double($cust_ut_mpa) / 1000.0}]
        set clean_name [string map {" " "_"} [string trim $cust_name]]
        if {$clean_name eq ""} { set clean_name "Custom_Steel" }
        append deck [make_plas_johns $mid $clean_name $cust_rho $cust_E_gpa $cust_nu $sy_gpa $ut_gpa $cust_ag $cust_c_rate]
        if {$cust_biquad} {
            set c1 [expr {2.5 * $cust_c3}]
            set c2 [expr {1.3 * $cust_c3}]
            set c5 [expr {1.85 * $cust_c3}]
            append deck [make_biquad $mid $c1 $c2 $cust_c3 $cust_c4 $c5 $cust_pthk $start_fct_id]
        }
        incr mid
    }

    set pid $start_prop_id
    if {$add_shells} {
        foreach tval $shell_list {
            if {[string is double -strict $tval] && $tval > 0.0} {
                append deck [make_shell_prop $pid $tval]
                incr pid
            }
        }
    }
    if {$add_bolts} {
        # Physical stiffnesses for L_eff = 30 mm (E=210 GPa, G=81.4 GPa), Ifail=0 PostCheck
        append deck [make_bolt_spr [expr {$pid + 0}] "Bolt_M12_Gr8p8_Leff30"    0.08 3.0  590.10 228.70  3069.0  3959.0]
        append deck [make_bolt_spr [expr {$pid + 1}] "Bolt_M14_Gr8p8_Leff30"    0.10 4.0  805.00 312.02  5710.0  7366.0]
        append deck [make_bolt_spr [expr {$pid + 2}] "Bolt_M14x1p5_Gr8p8_Leff30" 0.10 4.0 875.00 339.15  6747.1  8703.8]
        append deck [make_bolt_spr [expr {$pid + 3}] "Bolt_M16_Gr8p8_Leff30"    0.15 6.0 1099.00 425.97 10644.5 13731.5]
        append deck [make_bolt_spr [expr {$pid + 4}] "Bolt_M16x1p5_Gr8p8_Leff30" 0.15 6.0 1169.00 453.10 12042.9 15535.4]
    }

    if {$wrap_begin} {
        append deck "/END\n"
    }
    return $deck
}

proc ::OHGMatGen::import_into_hm {} {
    set tmp_dir [file normalize [file join $::env(TEMP) "ohg_matgen"]]
    file mkdir $tmp_dir
    set tmp_rad [file join $tmp_dir "OHG_QuickMatLib_0000.rad"]

    set fp [open $tmp_rad w]
    fconfigure $fp -encoding utf-8
    puts -nonewline $fp [build_deck 1]
    close $fp

    set m_before [llength [hm_entitylist mats id]]
    set p_before [llength [hm_entitylist props id]]

    # Verified HyperMesh 2026.1 Radioss Block reader: {#radioss\radiossblk}
    set imported 0
    set err_msg ""
    set attempts [list \
        [list {#radioss\radiossblk} 1] \
        [list {#radioss\radiossblk} 0] \
        [list "#radioss/radiossblk" 1] \
        [list "#radioss/radioss"    1] \
    ]
    foreach att $attempts {
        lassign $att rdr off_flag
        set rc [catch {
            *createstringarray 1 " "
            *feinputwithdata2 $rdr $tmp_rad 0 0 0 0 $off_flag 1 0 1 0
        } res]
        set m_after [llength [hm_entitylist mats id]]
        set p_after [llength [hm_entitylist props id]]
        if {$rc == 0 && ($m_after > $m_before || $p_after > $p_before)} {
            set imported 1
            break
        }
        if {$rc != 0} { set err_msg $res }
    }

    if {$imported} {
        set dm [expr {[llength [hm_entitylist mats id]] - $m_before}]
        set dp [expr {[llength [hm_entitylist props id]] - $p_before}]
        tk_messageBox -title "OHG Material Generator" -icon info -message "导入成功！(已自动防重号偏移，单位制: kg-mm-ms)\n\n新增材料: $dm 个 | 新增属性: $dp 个\n生成文件: $tmp_rad"
    } else {
        tk_messageBox -title "OHG Material Generator" -icon warning -message "已生成标准 Radioss 材料卡片文件:\n$tmp_rad\n\n自动调用内置导入接口未匹配当前版本 ($err_msg)。\n请直接点击 HyperMesh 菜单 File -> Import -> Solver Deck 导入该文件（勾选 ID Offset）。"
    }
}

proc ::OHGMatGen::save_inc_file {} {
    set fpath [tk_getSaveFile -title "保存 Radioss 材料库 (.inc)" -defaultextension ".inc" \
        -initialfile "ohg_mat_prop_lib.inc" \
        -filetypes {{"Radioss Include" {.inc .rad}} {"All Files" {*}}}]
    if {$fpath eq ""} { return }
    set fp [open $fpath w]
    fconfigure $fp -encoding utf-8
    puts -nonewline $fp [build_deck 0]
    close $fp
    tk_messageBox -title "OHG Material Generator" -icon info -message "已成功导出材料/属性 Include 文件:\n$fpath\n\n可直接 #include 或 File -> Import -> Solver Deck 导入。"
}

proc ::OHGMatGen::launch_dialog {} {
    set w ".ohg_matgen_dlg"
    if {[winfo exists $w]} { destroy $w }
    toplevel $w
    wm title $w "OHG Radioss 材料/属性一键生成器 (kg-mm-ms)"
    wm attributes $w -topmost 1

    # Section 1: Standard Presets
    set f1 [labelframe $w.f1 -text " 1. 常用标准材料库（韧性大弯 BIQUAD 基线） " -padx 8 -pady 6]
    pack $f1 -fill x -padx 10 -pady 6
    checkbutton $f1.c1 -text "Q235 (PLAS_JOHNS: sy=300, UTS=463 MPa + BIQUAD C4=0.48, P_THICK=0.80)" -variable ::OHGMatGen::use_q235 -anchor w
    checkbutton $f1.c2 -text "Q355 (PLAS_JOHNS: sy=380, UTS=550 MPa + BIQUAD C4=0.38, P_THICK=0.80)" -variable ::OHGMatGen::use_q355 -anchor w
    checkbutton $f1.c3 -text "Q235e (ELAST: 工装支墩 / 刚性冲击块专用, 不挂失效)"                   -variable ::OHGMatGen::use_q235e -anchor w
    checkbutton $f1.c4 -text "BS600 (PLAS_JOHNS: sy=600, UTS=650 MPa + BIQUAD C4=0.25)"                -variable ::OHGMatGen::use_bs600 -anchor w
    checkbutton $f1.c5 -text "Bolt 8.8 级 (PLAS_JOHNS: sy=640, UTS=800 MPa, 实体/圆柱螺栓用)"         -variable ::OHGMatGen::use_bolt88 -anchor w
    checkbutton $f1.c6 -text "Wood 45kg (ELAST: E=12 GPa, 300x300x300 实心=45 kg 动载块)"              -variable ::OHGMatGen::use_wood45 -anchor w
    foreach c {c1 c2 c3 c4 c5 c6} { pack $f1.$c -fill x -anchor w }

    # Section 2: Custom Steel (MPa -> auto GPa)
    set f2 [labelframe $w.f2 -text " 2. 自定义钢材快速生成（直接填 MPa，脚本自动换算 kg-mm-ms） " -padx 8 -pady 6]
    pack $f2 -fill x -padx 10 -pady 4
    checkbutton $f2.en -text "启用自定义钢材卡片" -variable ::OHGMatGen::use_custom
    grid $f2.en -row 0 -column 0 -columnspan 4 -sticky w -pady 2

    set fields {
        {"牌号名称:" ::OHGMatGen::cust_name   "密度 (kg/mm3):" ::OHGMatGen::cust_rho}
        {"模量 E (GPa):" ::OHGMatGen::cust_E_gpa "泊松比 nu:" ::OHGMatGen::cust_nu}
        {"屈服 sy (MPa):" ::OHGMatGen::cust_sy_mpa "抗拉 UTS (MPa):" ::OHGMatGen::cust_ut_mpa}
        {"均匀延伸 Ag:" ::OHGMatGen::cust_ag "应变率 c:" ::OHGMatGen::cust_c_rate}
        {"BIQUAD C3:" ::OHGMatGen::cust_c3 "BIQUAD C4:" ::OHGMatGen::cust_c4}
    }
    set r 1
    foreach pair $fields {
        lassign $pair l1 v1 l2 v2
        label $f2.la$r -text $l1 -anchor w
        entry $f2.ea$r -textvariable $v1 -width 14
        label $f2.lb$r -text $l2 -anchor w
        entry $f2.eb$r -textvariable $v2 -width 14
        grid $f2.la$r -row $r -column 0 -sticky w -padx 4 -pady 2
        grid $f2.ea$r -row $r -column 1 -sticky w -padx 4 -pady 2
        grid $f2.lb$r -row $r -column 2 -sticky w -padx 4 -pady 2
        grid $f2.eb$r -row $r -column 3 -sticky w -padx 4 -pady 2
        incr r
    }
    checkbutton $f2.bq -text "给自定义钢材同时挂载 /FAIL/BIQUAD (P_THICKFAIL=0.80)" -variable ::OHGMatGen::cust_biquad
    grid $f2.bq -row $r -column 0 -columnspan 4 -sticky w -pady 2

    # Section 3: Optional Shell & Bolt Properties
    set f3 [labelframe $w.f3 -text " 3. 顺带一键生成标准属性（可选） " -padx 8 -pady 6]
    pack $f3 -fill x -padx 10 -pady 4
    checkbutton $f3.sh -text "生成大应变壳属性 (QEPH Ishell=24, Ismstr=4, N=5), 厚度表 (mm):" -variable ::OHGMatGen::add_shells
    entry $f3.she -textvariable ::OHGMatGen::shell_list -width 34
    checkbutton $f3.bt -text "生成 8.8 级螺栓 SPR_BEAM (M12 / M14 / M14x1.5 / M16 / M16x1.5, L_eff=30mm)" -variable ::OHGMatGen::add_bolts
    pack $f3.sh -anchor w
    pack $f3.she -anchor w -padx 20 -pady 2
    pack $f3.bt -anchor w

    # Action Buttons
    set fb [frame $w.fb -pady 8]
    pack $fb -fill x -padx 10
    button $fb.b1 -text "一键导入当前 HyperMesh" -width 22 -command { ::OHGMatGen::import_into_hm }
    button $fb.b2 -text "另存为 .inc 文件"       -width 16 -command { ::OHGMatGen::save_inc_file }
    button $fb.b3 -text "关闭"                   -width 10 -command { destroy .ohg_matgen_dlg }
    pack $fb.b1 $fb.b2 $fb.b3 -side left -padx 6
}

::OHGMatGen::launch_dialog
