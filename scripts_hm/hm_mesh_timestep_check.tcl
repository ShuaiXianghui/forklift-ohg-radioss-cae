# ==============================================================================
# HyperMesh Tcl Helper: Shell Mesh Quality & Explicit Time-Step Audit (OHG SOP)
# Compatible with HyperMesh 2022 / 2024 / 2025 (Radioss User Profile)
# Checks:
#   - Min element length < 4.0 mm (SOP red line)
#   - Aspect ratio > 5.0
#   - Warpage > 15.0 deg
#   - Jacobian < 0.6
#   - Computes natural explicit dt for steel (c = 5423 mm/ms)
# ==============================================================================

namespace eval ::OHGMeshCheck {
    variable min_len_limit 4.0
    variable max_ar_limit  5.0
    variable max_warp_limit 15.0
    variable min_jac_limit 0.6
    variable steel_c 5423.24
}

proc ::OHGMeshCheck::run {} {
    variable min_len_limit
    variable max_ar_limit
    variable max_warp_limit
    variable min_jac_limit
    variable steel_c

    *clearmark elems 1
    *clearmark elems 2

    *createmark elems 1 "displayed"
    set total_elems [hm_marklength elems 1]
    if {$total_elems == 0} {
        *createmark elems 1 "all"
        set total_elems [hm_marklength elems 1]
    }
    if {$total_elems == 0} {
        tk_messageBox -title "OHG Mesh Check" -icon warning -message "No elements found in model."
        return
    }

    # 1) Check min length < 4.0 mm
    *clearmark elems 2
    *elementtestlength elems 1 $min_len_limit 2 1 2 0 "Min Length < $min_len_limit mm"
    set n_small [hm_marklength elems 2]
    if {$n_small > 0} {
        catch {*setvalue sets name="QA_Small_Elems_lt4mm" ids={elems 2}}
        if {![hm_entityinfo exist sets "QA_Small_Elems_lt4mm"]} {
            *createentity sets cardimage=NONE name="QA_Small_Elems_lt4mm"
            *createmark elems 2 "by id only" {*}[hm_getmark elems 2]
            *setvalue sets name="QA_Small_Elems_lt4mm" ids={elems 2}
        }
    }

    # 2) Check Aspect Ratio > 5.0
    *clearmark elems 2
    *elementtestaspect elems 1 $max_ar_limit 2 2 0 "Aspect > $max_ar_limit"
    set n_ar [hm_marklength elems 2]

    # 3) Check Warpage > 15 deg
    *clearmark elems 2
    *elementtestwarpage elems 1 $max_warp_limit 2 2 0 "Warpage > $max_warp_limit"
    set n_warp [hm_marklength elems 2]

    # 4) Check Jacobian < 0.6
    *clearmark elems 2
    *elementtestjacobian elems 1 $min_jac_limit 2 2 0 "Jacobian < $min_jac_limit"
    set n_jac [hm_marklength elems 2]

    # 5) Estimate actual min edge length across selected 2D elements
    set actual_min 9999.0
    foreach eid [hm_getmark elems 1] {
        set cfg [hm_getvalue elems id=$eid dataname=config]
        if {$cfg == 103 || $cfg == 104} {
            set lmin [hm_getvalue elems id=$eid dataname=minlength]
            if {$lmin > 0.0 && $lmin < $actual_min} {
                set actual_min $lmin
            }
        }
    }

    if {$actual_min < 9998.0} {
        set dt_nat [expr {0.9 * $actual_min / $steel_c}]
        set dt_rec [expr {max(0.0005, min(0.0009, 1.15 * $dt_nat))}]
    } else {
        set actual_min 0.0
        set dt_nat 0.0
        set dt_rec 0.0008
    }

    set msg [format "=== OHG Mesh & Time-Step Audit ===\nTotal checked elements: %d\n\nQuality Violations:\n  - Min edge < %.1f mm: %d  (Saved set: QA_Small_Elems_lt4mm)\n  - Aspect ratio > %.1f: %d\n  - Warpage > %.1f deg: %d\n  - Jacobian < %.2f: %d\n\nTime-Step Estimate (Steel c=%.0f mm/ms):\n  - Actual L_min = %.3f mm\n  - Natural dt = %.6f ms\n  - Recommended /DT/NODA/CST dt_min <= %.6f ms\n\nReminder: Run Normals check (Tool -> normals) before export!" \
        $total_elems $min_len_limit $n_small $max_ar_limit $n_ar $max_warp_limit $n_warp $min_jac_limit $n_jac $steel_c $actual_min $dt_nat $dt_rec]

    puts $msg
    tk_messageBox -title "OHG Mesh & Time-Step Audit" -icon info -message $msg
    *clearmark elems 1
    *clearmark elems 2
}

::OHGMeshCheck::run
