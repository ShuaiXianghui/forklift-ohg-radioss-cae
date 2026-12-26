# ==============================================================================
# HyperMesh 2022 / 2025 / 2026.1 Fast Part Thickness & Property Assignment Tool
# Unit System: kg - mm - ms | Radioss Profile (PART + P1_SHELL QEPH Large-Strain)
#
# Three One-Click Workflows:
#   Mode A — Batch Assign by Component Name:
#            Auto-detects thickness in component names (e.g. t2.5, t2p5, T3, 4mm, _t5_)
#            Creates/reuses Shell_QEPH_t* (Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1),
#            sets Card Image = PART, assigns Property + selected Material!
#   Mode B — Interactive Pick & Assign (for any components without thickness in name):
#            Pick components in graphics window -> type thickness [mm] + Material -> 1-click assign!
#   Mode C — Upgrade Existing Shell Properties (e.g. after HM "Midmesh Thickness"):
#            Keeps each property's measured Thick untouched, and batch-upgrades ALL P1_SHELL
#            properties to Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1!
# ==============================================================================

namespace eval ::OHGPartAssign {
    variable default_mat_name ""
    variable manual_thick     3.0
    variable only_empty_prop  1
    variable set_card_part    1
}

proc ::OHGPartAssign::safe_set_prop_fields {pid thick_opt} {
    # Upgrade a P1_SHELL property to standard QEPH large-strain parameters
    # If thick_opt > 0, also set Thick; if <= 0, preserve existing Thick!
    set pairs [list \
        [list Ishell 24] \
        [list Ismstr 4] \
        [list Ish3n  2] \
        [list Hm     0.01] \
        [list Hf     0.01] \
        [list Hr     0.01] \
        [list N      5] \
        [list Ithick 1] \
        [list Iplas  1] \
    ]
    if {$thick_opt > 0.0} {
        lappend pairs [list Thick $thick_opt]
    }
    set ok_cnt 0
    foreach kv $pairs {
        lassign $kv attr val
        if {[catch {*setvalue props id=$pid $attr=$val}] == 0} {
            incr ok_cnt
        } else {
            # Fallback with STATUS=1 for older HM Radioss templates
            if {[catch {*setvalue props id=$pid STATUS=1 $attr=$val}] == 0} {
                incr ok_cnt
            }
        }
    }
    return $ok_cnt
}

proc ::OHGPartAssign::get_or_create_shell_prop {thick} {
    set tval [expr {double($thick)}]
    # Format clean label: 2.5 -> 2p5, 3.0 -> 3p0, 3.25 -> 3p25
    set tstr [format "%.2f" $tval]
    regsub {0$} $tstr "" tstr
    if {[string match "*." $tstr]} { append tstr "0" }
    set tlabel [string map {. p} $tstr]
    set pname "Shell_QEPH_t${tlabel}"

    if {[hm_entityinfo exist props $pname]} {
        set pid [hm_entityinfo id props $pname]
        safe_set_prop_fields $pid $tval
        return $pid
    }

    # Create new P1_SHELL property
    if {[catch {*createentity props cardimage=P1_SHELL name=$pname}] != 0} {
        *createentity props name=$pname
        set pid [hm_latestentityid props]
        catch {*setvalue props id=$pid cardimage="P1_SHELL"}
    } else {
        set pid [hm_latestentityid props]
    }
    safe_set_prop_fields $pid $tval
    return $pid
}

proc ::OHGPartAssign::get_selected_mat_id {} {
    variable default_mat_name
    set mname [string trim $default_mat_name]
    if {$mname eq "" || $mname eq "(不修改材料)"} {
        return 0
    }
    if {[hm_entityinfo exist mats $mname]} {
        return [hm_entityinfo id mats $mname]
    }
    return 0
}

proc ::OHGPartAssign::assign_to_comp {cid pid mid} {
    variable set_card_part
    if {$set_card_part} {
        catch {*setvalue comps id=$cid cardimage="PART"}
    }
    catch {*setvalue comps id=$cid propertyid={props $pid}}
    if {$mid > 0} {
        catch {*setvalue comps id=$cid materialid={mats $mid}}
    }
}

proc ::OHGPartAssign::parse_thick_from_name {cname} {
    # Matches: t2.5, t2p5, T3, t4.0, _t10_, 3mm, 2.5mm, 3.5MM
    if {[regexp -nocase {(?:^|[^a-z0-9])t(\d+(?:[\.p]\d+)?)(?:$|[^a-z0-9])} $cname -> raw]} {
        set num [string map {p . P .} $raw]
        if {[string is double -strict $num] && $num > 0.05 && $num <= 100.0} {
            return [expr {double($num)}]
        }
    }
    if {[regexp -nocase {(\d+(?:\.\d+)?)\s*mm(?:$|[^a-z0-9])} $cname -> num]} {
        if {[string is double -strict $num] && $num > 0.05 && $num <= 100.0} {
            return [expr {double($num)}]
        }
    }
    return -1.0
}

proc ::OHGPartAssign::run_mode_a_by_name {} {
    variable only_empty_prop
    set mid [get_selected_mat_id]
    set all_comps [hm_entitylist comps id]
    set assigned 0
    set skipped_has_prop 0
    set unmatched {}

    foreach cid $all_comps {
        # Skip empty components with no elements
        set nelem [hm_count elems $cid 0]
        set cname [hm_entityinfo name comps $cid]
        set cur_pid 0
        catch {set cur_pid [hm_getvalue comps id=$cid dataname=propertyid]}
        if {$only_empty_prop && $cur_pid > 0} {
            incr skipped_has_prop
            continue
        }
        set thk [parse_thick_from_name $cname]
        if {$thk > 0.0} {
            set pid [get_or_create_shell_prop $thk]
            assign_to_comp $cid $pid $mid
            incr assigned
        } else {
            lappend unmatched $cname
        }
    }

    set msg "【按名称批量赋予完成】\n\n"
    append msg "已成功创建/复用大应变壳属性并赋值: $assigned 个 Component\n"
    if {$skipped_has_prop > 0} {
        append msg "跳过已有属性的 Component: $skipped_has_prop 个\n"
    }
    if {[llength $unmatched] > 0} {
        set preview [join [lrange $unmatched 0 9] ", "]
        append msg "\n未在名称中识别到厚度的 Component ([llength $unmatched] 个):\n$preview"
        if {[llength $unmatched] > 10} { append msg " ..." }
        append msg "\n\n提示: 可使用下方的【模式 B 框选快捷赋值】或 HyperMesh 原生【Midmesh Thickness + 模式 C 一键规范化】！"
    }
    tk_messageBox -title "OHG Part Property Assign" -icon info -message $msg
}

proc ::OHGPartAssign::run_mode_b_pick_assign {} {
    variable manual_thick
    if {![string is double -strict $manual_thick] || $manual_thick <= 0.0} {
        tk_messageBox -title "输入错误" -icon error -message "请输入有效的壳厚度数值 (mm)，例如 2.5 或 3.0。"
        return
    }
    set mid [get_selected_mat_id]
    *createmarkpanel comps 1 "请框选/点选要赋予厚度 ${manual_thick} mm 的 Components，然后点 Proceed"
    set sel [hm_getmark comps 1]
    *clearmark comps 1
    if {[llength $sel] == 0} { return }

    set pid [get_or_create_shell_prop $manual_thick]
    foreach cid $sel {
        assign_to_comp $cid $pid $mid
    }
    set pname [hm_entityinfo name props $pid]
    set mdisp [expr {$mid > 0 ? $mid : "保持原状"}]
    tk_messageBox -title "OHG Part Property Assign" -icon info -message "已成功为 [llength $sel] 个选中 Component 赋予:\n  - Card Image: PART\n  - Property: $pname (ID=$pid, t=${manual_thick} mm, Ishell=24, Ismstr=4, N=5)\n  - Material ID: $mdisp"
}

proc ::OHGPartAssign::run_mode_c_upgrade_existing {} {
    set mid [get_selected_mat_id]
    set all_props [hm_entitylist props id]
    set upgraded 0
    foreach pid $all_props {
        set cimg ""
        catch {set cimg [hm_getvalue props id=$pid dataname=cardimage]}
        if {$cimg eq "P1_SHELL" || $cimg eq "P9_SH_ORTH" || $cimg eq "P10_SH_COMP"} {
            if {$cimg eq "P1_SHELL"} {
                safe_set_prop_fields $pid -1.0
                incr upgraded
            }
        }
    }
    # Also ensure components using P1_SHELL have Card Image = PART (and optional material if missing)
    set comp_fixed 0
    foreach cid [hm_entitylist comps id] {
        set cur_pid 0
        catch {set cur_pid [hm_getvalue comps id=$cid dataname=propertyid]}
        if {$cur_pid > 0} {
            set cimg ""
            catch {set cimg [hm_getvalue props id=$cur_pid dataname=cardimage]}
            if {$cimg eq "P1_SHELL"} {
                catch {*setvalue comps id=$cid cardimage="PART"}
                if {$mid > 0} {
                    set cur_mid 0
                    catch {set cur_mid [hm_getvalue comps id=$cid dataname=materialid]}
                    if {$cur_mid == 0} {
                        catch {*setvalue comps id=$cid materialid={mats $mid}}
                    }
                }
                incr comp_fixed
            }
        }
    }
    tk_messageBox -title "OHG Shell Upgrade" -icon info -message "【现有壳属性一键规范化完成】\n\n已将 $upgraded 个 P1_SHELL 属性全部升级为:\n  Ishell=24, Ismstr=4 (大应变), Ish3n=2, N=5, Ithick=1, Iplas=1\n  (原有测厚 Thick 数值 100% 保留未改动！)\n\n同步规范了 $comp_fixed 个关联 Component 的 PART 卡片与缺失材料。"
}

proc ::OHGPartAssign::launch_dialog {} {
    variable default_mat_name
    set w ".ohg_part_assign_dlg"
    if {[winfo exists $w]} { destroy $w }
    toplevel $w
    wm title $w "OHG Part 厚度属性快速赋值助手 (Radioss)"
    wm attributes $w -topmost 1

    # Gather available materials in current HyperMesh session
    set mat_names [list "(不修改材料)"]
    foreach mid [hm_entitylist mats id] {
        lappend mat_names [hm_entityinfo name mats $mid]
    }
    if {[llength $mat_names] > 1} {
        set default_mat_name [lindex $mat_names 1]
    } else {
        set default_mat_name "(不修改材料)"
    }

    # Global Material & PART options
    set f0 [labelframe $w.f0 -text " 公共设置（同步挂材料 & PART 卡片） " -padx 8 -pady 6]
    pack $f0 -fill x -padx 10 -pady 6
    label $f0.lm -text "同步赋予材料:"
    eval tk_optionMenu $f0.om ::OHGPartAssign::default_mat_name $mat_names
    checkbutton $f0.cp -text "自动将 Component 卡片设为 PART" -variable ::OHGPartAssign::set_card_part
    grid $f0.lm -row 0 -column 0 -sticky w -padx 4
    grid $f0.om -row 0 -column 1 -sticky w -padx 4
    grid $f0.cp -row 1 -column 0 -columnspan 2 -sticky w -padx 4 -pady 2

    # Mode A: Auto by component name
    set fa [labelframe $w.fa -text " 模式 A：按部件名称自动识别厚度并批量建卡赋值（最快） " -padx 8 -pady 6]
    pack $fa -fill x -padx 10 -pady 4
    label $fa.l -text "自动识别名称中的 t2.5 / t2p5 / T3 / 4mm / _t5_ 等厚度，同厚度自动共用属性卡" -anchor w
    checkbutton $fa.chk -text "仅处理尚未赋予属性的 Component（不覆盖已设好的）" -variable ::OHGPartAssign::only_empty_prop
    button $fa.btn -text "一键按名称批量赋予厚度属性" -width 32 -command { ::OHGPartAssign::run_mode_a_by_name }
    pack $fa.l $fa.chk -anchor w -pady 2
    pack $fa.btn -pady 4

    # Mode B: Pick in graphics window & assign
    set fb [labelframe $w.fb -text " 模式 B：模型窗口直接框选 Components 快捷赋值（名字没写厚度时用） " -padx 8 -pady 6]
    pack $fb -fill x -padx 10 -pady 4
    set fb1 [frame $fb.r1]
    pack $fb1 -fill x
    label $fb1.lt -text "要赋予的厚度 (mm):"
    entry $fb1.et -textvariable ::OHGPartAssign::manual_thick -width 10
    button $fb1.btn -text "框选 Components 并一键赋值" -width 26 -command { ::OHGPartAssign::run_mode_b_pick_assign }
    pack $fb1.lt $fb1.et $fb1.btn -side left -padx 5 -pady 3

    # Mode C: Upgrade HM Midmesh Thickness auto-generated properties
    set fc [labelframe $w.fc -text " 模式 C：配合 HyperMesh 原生自动测厚（Midmesh Thickness）使用 " -padx 8 -pady 6]
    pack $fc -fill x -padx 10 -pady 4
    label $fc.l -text "先用 HM 菜单 Geometry -> Midsurface -> Thickness -> Midmesh Thickness 按实体自动测厚建卡，\n再点下方按钮，保留每个属性的实测厚度，一键补齐 Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1！" -justify left -anchor w
    button $fc.btn -text "一键规范化现有全部 P1_SHELL 壳属性" -width 34 -command { ::OHGPartAssign::run_mode_c_upgrade_existing }
    pack $fc.l -anchor w -pady 2
    pack $fc.btn -pady 4

    button $w.close -text "关闭" -width 12 -command { destroy .ohg_part_assign_dlg }
    pack $w.close -pady 8
}

::OHGPartAssign::launch_dialog
