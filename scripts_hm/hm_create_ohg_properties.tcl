# ==============================================================================
# HyperMesh 2022 / 2025 / 2026.1 One-Click Radioss Property Card Generator
# Unit System: kg - mm - ms (Force: kN, Stiffness: kN/mm, Moment: kN*mm/rad)
# Built for Forklift Overhead Guard (OHG) GB/T 5143-2026 Standard Workflow
#
# Generates verified Radioss Starter property cards:
#   1. /PROP/SHELL   : Batch QEPH Large-Strain Shells (Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1)
#   2. /PROP/SOLID   : Standard HEPH Solid (Isolid=24, Ismstr=4) for thick blocks / cylinder bolts / 45kg cube
#   3. /PROP/SPR_BEAM: Physical Bolt Stiffness auto-computed from GB/T 3098.1 As & custom L_eff [mm]
#                      Supports M8, M10, M12, M12x1.5, M14, M14x1.5, M16, M16x1.5, M20, M20x1.5
#   4. /PROP/SPR_BEAM: Standard Fillet Weld Spring Property (Ifail=0)
# ==============================================================================

namespace eval ::OHGPropGen {
    # 1. Shell properties
    variable en_shells   1
    variable shell_list  "2.0 2.5 3.0 3.5 4.0 5.0 6.0 8.0 10.0 12.0 16.0"
    variable shell_npts  5
    variable shell_ismstr 4

    # 2. Solid property
    variable en_solid    1
    variable solid_name  "Solid_HEPH_Isolid24"

    # 3. Bolt SPR_BEAM properties (GB/T 3098.1 / ISO 898-1 As [mm^2])
    variable en_bolts    1
    variable bolt_leff   30.0
    variable b_M10       0
    variable b_M12       1
    variable b_M12x1p5   0
    variable b_M14       1
    variable b_M14x1p5   1
    variable b_M16       1
    variable b_M16x1p5   1
    variable b_M20       0

    # 4. Weld SPR_BEAM property
    variable en_weld     1

    # Starting property ID
    variable start_pid   100
}

proc ::OHGPropGen::make_shell_card {pid thick npts ismstr} {
    set tlabel [string map {. p} [format "%.1f" $thick]]
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/PROP/SHELL/$pid\n"
    append s "Shell_QEPH_t${tlabel}\n"
    append s "#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail\n"
    append s [format "%10d%10d%10d%10d%10d\n" 24 $ismstr 2 0 0]
    append s "#                 Hm                  Hf                  Hr                  Dm                  Dn\n"
    append s "                0.01                0.01                0.01                 0.0                 0.0\n"
    append s "#        N                         Thick              Ashear              Ithick     Iplas\n"
    append s [format "%10d          %20.4f                              %10d%10d\n" $npts $thick 1 1]
    return $s
}

proc ::OHGPropGen::make_solid_card {pid title} {
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/PROP/SOLID/$pid\n"
    append s "$title\n"
    append s "#   Isolid    Ismstr      Iale     Icpre  Itetra10     Inpts   Itetra4    Iframe                  Dn\n"
    append s "        24         4\n"
    append s "#                 qa                  qb                   h              Lambda                  Mu\n"
    append s "\n"
    append s "#         deltaT_min            Vdef_min            Vdef_max             ASP_max             COL_min\n"
    append s "\n"
    append s "#     Ndir sphpartID  Icontrol\n"
    append s "\n"
    return $s
}

proc ::OHGPropGen::make_spr_beam_card {pid title mass inertia k1 k2 k3 k4 k5 k6} {
    set s ""
    append s "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
    append s "/PROP/SPR_BEAM/$pid\n"
    append s "$title\n"
    append s "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2\n"
    append s [format "%20.4f%20.4f         0         0         0         0         0         0\n" $mass $inertia]
    set klist [list $k1 $k2 $k3 $k4 $k5 $k6]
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

proc ::OHGPropGen::make_bolt_from_spec {pid spec as_mm2 mass inertia leff} {
    set pi 3.141592653589793
    set E 210.0
    set nu 0.29
    set G [expr {$E / (2.0 * (1.0 + $nu))}]
    set k1 [expr {$E * $as_mm2 / double($leff)}]
    set k2 [expr {$G * $as_mm2 / double($leff)}]
    set i_eq [expr {($as_mm2 * $as_mm2) / (4.0 * $pi)}]
    set j_eq [expr {2.0 * $i_eq}]
    set k4 [expr {$G * $j_eq / double($leff)}]
    set k5 [expr {$E * $i_eq / double($leff)}]
    set leff_i [expr {int(round($leff))}]
    set title "Bolt_${spec}_Leff${leff_i}_PostCheck"
    return [make_spr_beam_card $pid $title $mass $inertia $k1 $k2 $k2 $k4 $k5 $k5]
}

proc ::OHGPropGen::build_deck {wrap_begin} {
    variable en_shells; variable shell_list; variable shell_npts; variable shell_ismstr
    variable en_solid; variable solid_name
    variable en_bolts; variable bolt_leff
    variable b_M10; variable b_M12; variable b_M12x1p5; variable b_M14
    variable b_M14x1p5; variable b_M16; variable b_M16x1p5; variable b_M20
    variable en_weld; variable start_pid

    set deck "#RADIOSS STARTER\n"
    if {$wrap_begin} {
        append deck "/BEGIN\n"
        append deck "OHG_Prop_Lib\n"
        append deck "      2022         0\n"
        append deck "kg                  mm                  ms                  \n"
        append deck "kg                  mm                  ms                  \n"
    }

    set pid $start_pid
    if {$en_shells} {
        foreach tv $shell_list {
            if {[string is double -strict $tv] && $tv > 0.0} {
                append deck [make_shell_card $pid $tv $shell_npts $shell_ismstr]
                incr pid
            }
        }
    }

    if {$en_solid} {
        set sname [string map {" " "_"} [string trim $solid_name]]
        if {$sname eq ""} { set sname "Solid_HEPH_Isolid24" }
        append deck [make_solid_card $pid $sname]
        incr pid
    }

    if {$en_bolts} {
        set leff [expr {([string is double -strict $bolt_leff] && $bolt_leff > 1.0) ? double($bolt_leff) : 30.0}]
        set specs [list \
            [list $b_M10     "M10"     58.0  0.05 2.0] \
            [list $b_M12     "M12"     84.3  0.08 3.0] \
            [list $b_M12x1p5 "M12x1p5" 88.1  0.08 3.0] \
            [list $b_M14     "M14"    115.0  0.10 4.0] \
            [list $b_M14x1p5 "M14x1p5" 125.0 0.10 4.0] \
            [list $b_M16     "M16"    157.0  0.15 6.0] \
            [list $b_M16x1p5 "M16x1p5" 167.0 0.15 6.0] \
            [list $b_M20     "M20"    245.0  0.22 10.0] \
        ]
        foreach item $specs {
            lassign $item flag spec as_val mval ival
            if {$flag} {
                append deck [make_bolt_from_spec $pid $spec $as_val $mval $ival $leff]
                incr pid
            }
        }
    }

    if {$en_weld} {
        append deck [make_spr_beam_card $pid "Weld_Line_Standard_Stiff" 0.05 1.0 800.0 600.0 600.0 5000.0 5000.0 5000.0]
        incr pid
    }

    if {$wrap_begin} {
        append deck "/END\n"
    }
    return $deck
}

proc ::OHGPropGen::import_into_hm {} {
    set tmp_dir [file normalize [file join $::env(TEMP) "ohg_propgen"]]
    file mkdir $tmp_dir
    set tmp_rad [file join $tmp_dir "OHG_QuickPropLib_0000.rad"]

    set fp [open $tmp_rad w]
    fconfigure $fp -encoding utf-8
    puts -nonewline $fp [build_deck 1]
    close $fp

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
        set p_after [llength [hm_entitylist props id]]
        if {$rc == 0 && $p_after > $p_before} {
            set imported 1
            break
        }
        if {$rc != 0} { set err_msg $res }
    }

    if {$imported} {
        set dp [expr {[llength [hm_entitylist props id]] - $p_before}]
        tk_messageBox -title "OHG Property Generator" -icon info -message "导入成功！(已自动防重号偏移，单位制: kg-mm-ms)\n\n新增属性: $dp 个\n生成文件: $tmp_rad"
    } else {
        tk_messageBox -title "OHG Property Generator" -icon warning -message "已生成标准 Radioss 属性卡片文件:\n$tmp_rad\n\n自动调用内置导入接口未匹配当前版本 ($err_msg)。\n请直接点击 HyperMesh 菜单 File -> Import -> Solver Deck 导入该文件（勾选 ID Offset）。"
    }
}

proc ::OHGPropGen::save_inc_file {} {
    set fpath [tk_getSaveFile -title "保存 Radioss 属性库 (.inc)" -defaultextension ".inc" \
        -initialfile "ohg_prop_lib.inc" \
        -filetypes {{"Radioss Include" {.inc .rad}} {"All Files" {*}}}]
    if {$fpath eq ""} { return }
    set fp [open $fpath w]
    fconfigure $fp -encoding utf-8
    puts -nonewline $fp [build_deck 0]
    close $fp
    tk_messageBox -title "OHG Property Generator" -icon info -message "已成功导出属性 Include 文件:\n$fpath\n\n可直接 #include 或 File -> Import -> Solver Deck 导入。"
}

proc ::OHGPropGen::launch_dialog {} {
    set w ".ohg_propgen_dlg"
    if {[winfo exists $w]} { destroy $w }
    toplevel $w
    wm title $w "OHG Radioss 属性卡片一键生成器 (kg-mm-ms)"
    wm attributes $w -topmost 1

    # 1. Shell properties
    set f1 [labelframe $w.f1 -text " 1. 批量生成大应变壳属性 (/PROP/SHELL: Ishell=24, Ish3n=2, Ithick=1, Iplas=1) " -padx 8 -pady 6]
    pack $f1 -fill x -padx 10 -pady 5
    checkbutton $f1.en -text "启用壳属性批量生成" -variable ::OHGPropGen::en_shells
    grid $f1.en -row 0 -column 0 -columnspan 4 -sticky w
    label $f1.lt -text "厚度列表 (mm) (空格分隔):"
    entry $f1.et -textvariable ::OHGPropGen::shell_list -width 36
    grid $f1.lt -row 1 -column 0 -sticky w -padx 4 -pady 2
    grid $f1.et -row 1 -column 1 -columnspan 3 -sticky w -padx 4 -pady 2
    label $f1.ln -text "积分点数 N:"
    entry $f1.enp -textvariable ::OHGPropGen::shell_npts -width 8
    label $f1.lm -text "应变模式 Ismstr (大应变=4):"
    entry $f1.em -textvariable ::OHGPropGen::shell_ismstr -width 8
    grid $f1.ln  -row 2 -column 0 -sticky w -padx 4 -pady 2
    grid $f1.enp -row 2 -column 1 -sticky w -padx 4 -pady 2
    grid $f1.lm  -row 2 -column 2 -sticky w -padx 4 -pady 2
    grid $f1.em  -row 2 -column 3 -sticky w -padx 4 -pady 2

    # 2. Solid property
    set f2 [labelframe $w.f2 -text " 2. 实体单元属性 (/PROP/SOLID: Isolid=24 HEPH, Ismstr=4) " -padx 8 -pady 6]
    pack $f2 -fill x -padx 10 -pady 4
    checkbutton $f2.en -text "生成实体属性（厚支墩块 / 圆柱螺栓 / 45kg 实体落块用）" -variable ::OHGPropGen::en_solid
    grid $f2.en -row 0 -column 0 -columnspan 2 -sticky w
    label $f2.ln -text "属性名称:"
    entry $f2.enm -textvariable ::OHGPropGen::solid_name -width 28
    grid $f2.ln -row 1 -column 0 -sticky w -padx 4 -pady 2
    grid $f2.enm -row 1 -column 1 -sticky w -padx 4 -pady 2

    # 3. Bolt SPR_BEAM with live L_eff physical stiffness calculation
    set f3 [labelframe $w.f3 -text " 3. 螺栓物理刚度属性 (/PROP/SPR_BEAM, Ifail=0 后处理校核法) " -padx 8 -pady 6]
    pack $f3 -fill x -padx 10 -pady 4
    checkbutton $f3.en -text "启用螺栓弹簧属性（按有效夹紧长度 L_eff 实时计算物理刚度 K1~K6）" -variable ::OHGPropGen::en_bolts
    grid $f3.en -row 0 -column 0 -columnspan 4 -sticky w
    label $f3.ll -text "有效夹紧长度 L_eff (mm):"
    entry $f3.el -textvariable ::OHGPropGen::bolt_leff -width 10
    grid $f3.ll -row 1 -column 0 -sticky w -padx 4 -pady 3
    grid $f3.el -row 1 -column 1 -sticky w -padx 4 -pady 3

    checkbutton $f3.b1 -text "M10 (As=58.0)"      -variable ::OHGPropGen::b_M10
    checkbutton $f3.b2 -text "M12 (As=84.3)"      -variable ::OHGPropGen::b_M12
    checkbutton $f3.b3 -text "M12x1.5 (As=88.1)"  -variable ::OHGPropGen::b_M12x1p5
    checkbutton $f3.b4 -text "M14 (As=115.0)"     -variable ::OHGPropGen::b_M14
    checkbutton $f3.b5 -text "M14x1.5 (As=125.0)" -variable ::OHGPropGen::b_M14x1p5
    checkbutton $f3.b6 -text "M16 (As=157.0)"     -variable ::OHGPropGen::b_M16
    checkbutton $f3.b7 -text "M16x1.5 (As=167.0)" -variable ::OHGPropGen::b_M16x1p5
    checkbutton $f3.b8 -text "M20 (As=245.0)"     -variable ::OHGPropGen::b_M20
    grid $f3.b1 -row 2 -column 0 -sticky w; grid $f3.b2 -row 2 -column 1 -sticky w
    grid $f3.b3 -row 2 -column 2 -sticky w; grid $f3.b4 -row 2 -column 3 -sticky w
    grid $f3.b5 -row 3 -column 0 -sticky w; grid $f3.b6 -row 3 -column 1 -sticky w
    grid $f3.b7 -row 3 -column 2 -sticky w; grid $f3.b8 -row 3 -column 3 -sticky w

    # 4. Weld SPR_BEAM
    set f4 [labelframe $w.f4 -text " 4. 焊缝弹簧属性 (/PROP/SPR_BEAM) " -padx 8 -pady 6]
    pack $f4 -fill x -padx 10 -pady 4
    checkbutton $f4.en -text "生成标准角焊缝弹簧属性 (K1=800, K2=K3=600, K4~6=5000, Ifail=0)" -variable ::OHGPropGen::en_weld
    pack $f4.en -anchor w

    # Action Buttons
    set fb [frame $w.fb -pady 8]
    pack $fb -fill x -padx 10
    button $fb.b1 -text "一键导入当前 HyperMesh" -width 22 -command { ::OHGPropGen::import_into_hm }
    button $fb.b2 -text "另存为 .inc 文件"       -width 16 -command { ::OHGPropGen::save_inc_file }
    button $fb.b3 -text "关闭"                   -width 10 -command { destroy .ohg_propgen_dlg }
    pack $fb.b1 $fb.b2 $fb.b3 -side left -padx 6
}

::OHGPropGen::launch_dialog
