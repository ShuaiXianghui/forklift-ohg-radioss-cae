# ==============================================================================
# HyperMesh Tcl Helper: OHG GB/T 5143-2026 Dynamic 10-Drop Center Generator
# & Standard Bench / Bolt Set Skeleton Creator
# Compatible with HyperMesh 2022 / 2024 / 2025
# ==============================================================================

namespace eval ::OHGSetup {
    variable sip_x 0.0
    variable sip_y -157.0
    variable drop_z 95.0
    variable fwd_dx 0.0
    variable fwd_dy -1.0
    variable radius 300.0
}

proc ::OHGSetup::create_drop_points {} {
    variable sip_x
    variable sip_y
    variable drop_z
    variable fwd_dx
    variable fwd_dy
    variable radius

    set comp_name "OHG_GB5143_10Drop_Centers"
    if {![hm_entityinfo exist comps $comp_name]} {
        *createentity comps name=$comp_name
    }
    *currentcollector comps $comp_name

    # Normalize forward unit vector in XY plane
    set flen [expr {hypot($fwd_dx, $fwd_dy)}]
    if {$flen < 1e-6} {
        set ux 0.0
        set uy -1.0
    } else {
        set ux [expr {$fwd_dx / $flen}]
        set uy [expr {$fwd_dy / $flen}]
    }
    set base_ang [expr {atan2($uy, $ux)}]
    set pi 3.141592653589793

    # Drop 1: Directly above SIP / STIP
    *createnode $sip_x $sip_y $drop_z 0 0 0

    # Drops 2..10: Clockwise on D=600mm (R=300mm) circle, 40 deg apart, Drop 2 on forward vector
    for {set k 0} {$k < 9} {incr k} {
        # Clockwise from +Z top view => -40 deg step
        set ang [expr {$base_ang - ($k * 40.0 * $pi / 180.0)}]
        set px [expr {$sip_x + $radius * cos($ang)}]
        set py [expr {$sip_y + $radius * sin($ang)}]
        *createnode $px $py $drop_z 0 0 0
    }

    # Create standard placeholder sets for SOP rigid bench contact & bolt TH monitoring
    foreach sname {"Bench_Rigid_Master_Surf" "Flange_Contact_Slave_Surf" "Bolts_Monitor_TH_Spring"} {
        if {![hm_entityinfo exist sets $sname]} {
            *createentity sets cardimage=SET_NODE name=$sname
        }
    }

    set info "Created 10 GB/T 5143-2026 dynamic drop reference nodes in '$comp_name':\n  - Drop 1 (SIP/STIP): (X=$sip_x, Y=$sip_y, Z=$drop_z)\n  - Drops 2..10: R=300 mm circle, 40 deg clockwise steps from forward ($ux, $uy)\n\nAlso ensured SOP placeholder sets:\n  - Bench_Rigid_Master_Surf\n  - Flange_Contact_Slave_Surf\n  - Bolts_Monitor_TH_Spring\n\nNote (4.4.2.3): If any circle point falls outside OHG roof edge, translate radially inward until cube center strikes roof edge."
    puts $info
    tk_messageBox -title "OHG Setup Helper" -icon info -message $info
}

proc ::OHGSetup::launch_dialog {} {
    set w ".ohg_setup_dlg"
    if {[winfo exists $w]} { destroy $w }
    toplevel $w
    wm title $w "OHG GB/T 5143-2026 Setup Helper"
    wm attributes $w -topmost 1

    set row 0
    foreach {lbl var} {
        "SIP/STIP X [mm]:" ::OHGSetup::sip_x
        "SIP/STIP Y [mm]:" ::OHGSetup::sip_y
        "Drop Base Z [mm]:" ::OHGSetup::drop_z
        "Forward Dir dX:"   ::OHGSetup::fwd_dx
        "Forward Dir dY:"   ::OHGSetup::fwd_dy
    } {
        label $w.l$row -text $lbl -anchor w
        entry $w.e$row -textvariable $var -width 16
        grid $w.l$row -row $row -column 0 -padx 8 -pady 4 -sticky w
        grid $w.e$row -row $row -column 1 -padx 8 -pady 4
        incr row
    }

    button $w.ok -text "Generate 10-Drop Points & Sets" -command {
        ::OHGSetup::create_drop_points
        destroy .ohg_setup_dlg
    }
    button $w.cancel -text "Cancel" -command { destroy .ohg_setup_dlg }
    grid $w.ok -row $row -column 0 -padx 8 -pady 8
    grid $w.cancel -row $row -column 1 -padx 8 -pady 8
}

::OHGSetup::launch_dialog
