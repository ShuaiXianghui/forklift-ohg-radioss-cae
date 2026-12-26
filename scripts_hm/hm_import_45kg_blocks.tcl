# ==============================================================================
# HyperMesh 2026.1 Tcl GUI: Standard 45 kg Pure-Hex8 R10 Drop Block Importer
#   - Mode 1: Import 1 reusable 300x300x300 mm R10 Pure-Hex8 block (Z_bot = 0)
#   - Mode 2: Generate & import 10 GB/T 5143-2026 Cl. 4.4.2.3 positioned blocks
#             (SIP center + R=300 mm top-down CW 40 deg, with RBODY & loads)
#   - Unit system: kg - mm - ms (Radioss 2022-2026, {#radioss\radiossblk})
# ==============================================================================

namespace eval ::OHGBlock45 {
    variable script_dir [file dirname [file normalize [info script]]]
    variable repo_root  [file dirname $script_dir]
    variable std_rad    [file join $repo_root "templates" "06_impactors" "block_45kg_hex8_r10_std.rad"]
    variable gen_py     [file join $repo_root "tools" "gen_45kg_block_hex.py"]

    # Default example parameters (update to your vehicle SIP & roof top Z)
    variable sip_x      0.0
    variable sip_y      1000.0
    variable sip_z      1050.0
    variable z_bottom   2050.0
    variable fwd_dir    "+Y"
    variable inc_loads  1
    variable base_id    900001
    variable part_id    901
}

proc ::OHGBlock45::import_rad_file {rad_path title_str} {
    if {![file exists $rad_path]} {
        tk_messageBox -title $title_str -icon error -message "找不到 Radioss 文件:\n$rad_path"
        return 0
    }
    set c_before [llength [hm_entitylist comps id]]
    set e_before [llength [hm_entitylist elems id]]

    # Verified HyperMesh 2026.1 Radioss Block reader: {#radioss\radiossblk}
    set imported 0
    set err_msg ""
    set attempts [list \
        [list {#radioss\radiossblk} 1] \
        [list {#radioss\radiossblk} 0] \
        [list "#radioss/radiossblk" 1] \
    ]
    foreach att $attempts {
        lassign $att rdr off_flag
        set rc [catch {
            *createstringarray 1 " "
            *feinputwithdata2 $rdr $rad_path 0 0 0 0 $off_flag 1 0 1 0
        } res]
        set c_after [llength [hm_entitylist comps id]]
        set e_after [llength [hm_entitylist elems id]]
        if {$rc == 0 && ($c_after > $c_before || $e_after > $e_before)} {
            set imported 1
            break
        }
        if {$rc != 0} { set err_msg $res }
    }

    if {$imported} {
        set dc [expr {[llength [hm_entitylist comps id]] - $c_before}]
        set de [expr {[llength [hm_entitylist elems id]] - $e_before}]
        tk_messageBox -title $title_str -icon info -message "导入成功！(纯六面体 R10 圆角 45 kg 标准块，kg-mm-ms)\n\n新增 Component: $dc 个\n新增 BRICK 单元: $de 个\n源文件: $rad_path\n\n提示: 每个重块已自带 /RBODY 与精确等效密度，无需手填 Mass 或转动惯量！"
        return 1
    } else {
        tk_messageBox -title $title_str -icon warning -message "已生成标准 Radioss 纯六面体文件:\n$rad_path\n\n自动调用内置导入接口未匹配当前版本 ($err_msg)。\n请手动点击 HyperMesh 菜单 File -> Import -> Solver Deck 导入该文件（勾选 ID Offset）。"
        return 0
    }
}

proc ::OHGBlock45::import_single {} {
    variable std_rad
    variable gen_py
    if {![file exists $std_rad]} {
        catch { exec python $gen_py --mode single --out $std_rad }
    }
    import_rad_file $std_rad "45 kg Standard Block (Single)"
}

proc ::OHGBlock45::run_ten_drop {do_import} {
    variable gen_py
    variable sip_x
    variable sip_y
    variable sip_z
    variable z_bottom
    variable fwd_dir
    variable inc_loads
    variable base_id
    variable part_id

    if {$do_import} {
        set tmp_dir [file join $::env(TEMP) "ohg_block45"]
        file mkdir $tmp_dir
        set out_path [file join $tmp_dir "OHG_10Drop_45kg_Hex8_R10_0000.rad"]
        set no_hdr_args {}
    } else {
        set out_path [tk_getSaveFile -title "保存 10 锤纯六面体 45 kg 重块 Include 文件" \
            -defaultextension ".inc" \
            -initialfile "03_10drop_45kg_blocks_hex8.inc" \
            -filetypes {{"Radioss Include" {.inc}} {"Radioss Starter" {.rad}} {"All Files" {*}}}]
        if {$out_path eq ""} { return }
        if {[string tolower [file extension $out_path]] eq ".inc"} {
            set no_hdr_args [list "--no-header"]
        } else {
            set no_hdr_args {}
        }
    }

    set cmd [list python $gen_py --mode ten-drop \
        --sip $sip_x $sip_y $sip_z \
        --z-bottom $z_bottom \
        "--fwd=$fwd_dir" \
        --base-id $base_id \
        --part-id $part_id \
        --out $out_path]
    if {$inc_loads} { lappend cmd "--include-loads" }
    foreach a $no_hdr_args { lappend cmd $a }

    set rc [catch { exec {*}$cmd } output]
    if {$rc != 0} {
        tk_messageBox -title "生成失败" -icon error -message "调用 Python 生成脚本失败:\n$output\n\n请确认系统 PATH 中可用 python，或手动运行:\ntools/gen_45kg_block_hex.py"
        return
    }

    if {$do_import} {
        import_rad_file $out_path "GB/T 5143 10-Drop 45 kg Hex8 Blocks"
    } else {
        tk_messageBox -title "导出成功" -icon info -message "已成功生成 10 锤 45 kg 纯六面体 R10 重块文件:\n$out_path\n\n$output"
    }
}

proc ::OHGBlock45::launch_dialog {} {
    set w ".ohg_block45_dlg"
    if {[winfo exists $w]} { destroy $w }
    toplevel $w
    wm title $w "45 kg 动载重块生成器 (纯六面体 3D O-Grid + 全 R10 圆角)"
    wm attributes $w -topmost 1

    # Section 1: Single Standard Reusable Block
    set f1 [labelframe $w.f1 -text " 1. 单个标准重块模板 (300x300x300 mm, 全12棱+8角 R10, 底面 Z=0) " -padx 8 -pady 6]
    pack $f1 -fill x -padx 10 -pady 6
    label $f1.info -text "2800 个纯六面体 /BRICK + 自带 /RBODY + 精确密度 (45.000 kg) + /SURF/PART/EXT，可永久复用。" -anchor w
    pack $f1.info -fill x -pady 2
    button $f1.btn -text "一键导入 1 块标准 45 kg 重块到原点" -width 42 -command { ::OHGBlock45::import_single }
    pack $f1.btn -pady 4

    # Section 2: 10-Drop GB/T 5143-2026 Array
    set f2 [labelframe $w.f2 -text " 2. 一键生成 GB/T 5143-2026 全部 10 锤落点重块 (请填写实车 SIP 与顶面高度) " -padx 8 -pady 6]
    pack $f2 -fill x -padx 10 -pady 6

    set r 0
    foreach {lbl var} {
        "SIP X (mm):"                         ::OHGBlock45::sip_x
        "SIP Y (mm):"                         ::OHGBlock45::sip_y
        "SIP Z (mm):"                         ::OHGBlock45::sip_z
        "重块底面 Z = 顶板最高 Z + 10 (mm):"   ::OHGBlock45::z_bottom
        "起始节点/单元 ID:"                    ::OHGBlock45::base_id
        "起始 Part / RBODY ID:"               ::OHGBlock45::part_id
    } {
        label $f2.l$r -text $lbl -anchor w
        entry $f2.e$r -textvariable $var -width 16
        grid $f2.l$r -row $r -column 0 -padx 6 -pady 3 -sticky w
        grid $f2.e$r -row $r -column 1 -padx 6 -pady 3 -sticky w
        incr r
    }

    label $f2.lf -text "车辆正前进方向 (第2锤锚定):" -anchor w
    frame $f2.rf
    foreach d {+Y -Y +X -X} {
        radiobutton $f2.rf.r_$d -text $d -variable ::OHGBlock45::fwd_dir -value $d
        pack $f2.rf.r_$d -side left -padx 4
    }
    grid $f2.lf -row $r -column 0 -padx 6 -pady 4 -sticky w
    grid $f2.rf -row $r -column 1 -padx 6 -pady 4 -sticky w
    incr r

    checkbutton $f2.cl -text "同时附带 10 锤无假推力载荷 (/GRAV + /INIVEL + 9x/IMPVEL + /TH/RBODY)" \
        -variable ::OHGBlock45::inc_loads -anchor w
    grid $f2.cl -row $r -column 0 -columnspan 2 -padx 6 -pady 4 -sticky w
    incr r

    label $f2.note -text "注: 若某圆周块中心超出护顶架顶面外缘，导入后按 4.4.2.3 沿半径向圆心平移即可。" -fg "#444444" -anchor w
    grid $f2.note -row $r -column 0 -columnspan 2 -padx 6 -pady 2 -sticky w

    # Bottom action buttons
    frame $w.bf
    pack $w.bf -fill x -padx 10 -pady 8
    button $w.bf.b1 -text "生成并导入 10 块到当前模型" -width 24 -command { ::OHGBlock45::run_ten_drop 1 }
    button $w.bf.b2 -text "仅导出 .inc/.rad 文件"      -width 20 -command { ::OHGBlock45::run_ten_drop 0 }
    button $w.bf.b3 -text "关闭"                       -width 8  -command { destroy .ohg_block45_dlg }
    pack $w.bf.b1 $w.bf.b2 $w.bf.b3 -side left -padx 5
}

::OHGBlock45::launch_dialog
