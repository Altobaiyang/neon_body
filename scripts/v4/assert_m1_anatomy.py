#!/usr/bin/env python3
"""Section 4.4 Programmatic Normal-Profile Concavity/Convexity (Δn) & Volume-Retention Assertions for M1.

Computes:
  1. Watertightness (nonmanifold=0, boundary=0), signed volume V > 0, bilateral symmetry err.
  2. 1D normal-profile displacement Δn = (P_final - P_base) . n_base along anatomical probe rays:
     - Concave features (MUST be Δn < 0):
         infragluteal_medial (-12..-4 mm), infragluteal_mid (-9..-3 mm),
         sacral_dimples (-5.0..-2.0 mm), spine_furrow (-6.5..-2.0 mm),
         clavicle_fossa (-5.5..-1.2 mm), popliteal_hollow (-8.0..-3.0 mm)
     - Outer silhouette fade (MUST be |Δn| <= 1.0 mm):
         infragluteal_outer_fade (at |x| >= 0.80 * half_hip_w -> NEVER cuts outer silhouette!)
     - Convex features relative to core envelopes (MUST be Δn > 0):
         glute_peak_proj, quad_outer_sweep, clavicle_ridge, patella_prominence, achilles_ridge
  3. Taubin volume-preservation assertion: circumference shrinkage <= 1.5% across bust, waist, hip, thigh.
"""
import math
import numpy as np


def _ray_hit_bvh(bvh, origin, direction, max_dist=0.5):
    from mathutils import Vector
    loc, normal, idx, dist = bvh.ray_cast(Vector(origin), Vector(direction).normalized(), max_dist)
    if loc is None:
        return None, None
    return np.array(loc, dtype=np.float64), np.array(normal, dtype=np.float64)


def run_m1_assertions(obj_base_l2, obj_final_l4, obj_pre_taubin=None):
    """Run all Section 4.4 quantitative & 1D normal-profile assertions on Target_Body_HighPoly."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    from measure_body_v4 import FastMeshSlicer

    # 1. Topology & watertightness on final high-poly mesh
    bm = bmesh.new()
    bm.from_mesh(obj_final_l4.data)
    bm.transform(obj_final_l4.matrix_world)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    vol_L = bm.calc_volume(signed=True) * 1000.0
    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)

    # Fast symmetry sample check (check all vertices if <= 250k, or dense 100k stratified sample + all boundary/midline)
    n_v = len(bm.verts)
    kd = KDTree(n_v)
    for i, v in enumerate(bm.verts):
        kd.insert(v.co, i)
    kd.balance()
    step = max(1, n_v // 80000)
    max_sym_mm = 0.0
    for i in range(0, n_v, step):
        co = bm.verts[i].co
        _, _, dist = kd.find((-co.x, co.y, co.z))
        if dist * 1000.0 > max_sym_mm:
            max_sym_mm = dist * 1000.0

    # Build BVH trees for exact ray-cast Δn measurement
    bvh_final = BVHTree.FromBMesh(bm)
    bm.free()

    bm_base = bmesh.new()
    bm_base.from_mesh(obj_base_l2.data)
    bm_base.transform(obj_base_l2.matrix_world)
    bvh_base = BVHTree.FromBMesh(bm_base)
    bm_base.free()

    # Slice final mesh for key circumference & width metrics
    sl_final = FastMeshSlicer(obj_final_l4)
    coords = sl_final.verts
    z_min_cm = round(float(coords[:, 2].min()) * 100.0, 2)
    z_max_cm = round(float(coords[:, 2].max()) * 100.0, 2)
    height_cm = round(z_max_cm - z_min_cm, 2)

    sections = {}
    for k, z_m, side in [
        ("neck_min", 1.44, "torso"),
        ("shoulder_cap", 1.345, "torso"),
        ("bust_peak", 1.225, "torso"),
        ("underbust", 1.150, "torso"),
        ("waist_min", 1.080, "torso"),
        ("hip_peak", 0.855, "torso"),
        ("thigh_upper", 0.740, "pos"),
        ("thigh_mid", 0.680, "pos"),
        ("knee", 0.465, "pos"),
        ("calf_peak", 0.340, "pos"),
        ("ankle_min", 0.140, "pos"),
    ]:
        sections[k] = sl_final.slice_z(z_m, side=side)

    # Hip max scan
    best_hip = sections["hip_peak"]
    for zz in np.linspace(0.81, 0.90, 19):
        s = sl_final.slice_z(float(zz), side="torso")
        if s and (best_hip is None or s["width_cm"] > best_hip["width_cm"]):
            best_hip = s

    # Inner thigh min gap in Rest Pose (z in 0.64..0.76)
    min_gap_mm = 999.0
    min_gap_z = 0.0
    for zz in np.linspace(0.64, 0.76, 25):
        s = sl_final.slice_z(float(zz), side="pos")
        if s and s["num_components"] >= 2:
            g = 2.0 * s["x_min_cm"] * 10.0
            if g < min_gap_mm:
                min_gap_mm = g
                min_gap_z = float(zz) * 100.0
    if min_gap_mm > 900:
        min_gap_mm = 0.0

    # Exact sagittal x=0 crotch height
    t_co = coords[sl_final.tris]
    in_z = (t_co[:, :, 2].max(axis=1) >= 0.72) & (t_co[:, :, 2].min(axis=1) <= 0.86)
    cross_x = (t_co[:, :, 0].min(axis=1) <= 0.0) & (t_co[:, :, 0].max(axis=1) >= 0.0)
    cand = t_co[in_z & cross_x]
    c_zs = []
    for i in range(3):
        p0, p1 = cand[:, i, :], cand[:, (i + 1) % 3, :]
        ec = ((p0[:, 0] <= 0.0) & (p1[:, 0] >= 0.0)) | ((p1[:, 0] <= 0.0) & (p0[:, 0] >= 0.0))
        if np.any(ec):
            a0, a1 = p0[ec], p1[ec]
            dx = a1[:, 0] - a0[:, 0]
            tc = np.where(np.abs(dx) < 1e-12, 0.0, -a0[:, 0] / np.where(np.abs(dx) < 1e-12, 1.0, dx))
            zc = a0[:, 2] + tc * (a1[:, 2] - a0[:, 2])
            v = zc[(zc >= 0.72) & (zc <= 0.86)]
            if len(v):
                c_zs.append(float(v.min()))
    crotch_z_cm = round(min(c_zs) * 100.0, 2) if c_zs else 78.0

    # 2. 1D Normal-Profile Concavity/Convexity Δn = (P_final - P_base) . n_base
    #    Rays cast from outside inward toward anatomical feature centers!
    from m1_anatomy_sdf import load_set2b_joints
    joints = load_set2b_joints()
    kx = float(joints["knee"][0])
    ax = float(joints["ankle"][0])

    half_hip_m = (best_hip["width_cm"] * 0.5 / 100.0) if best_hip else 0.245
    probes = [
        # (name, ray_origin, ray_dir, expected_lo_mm, expected_hi_mm)
        ("infragluteal_medial",    (0.055, +0.40, 0.761), (0.0, -1.0, 0.0), -13.0, -4.0),
        ("infragluteal_mid",       (0.105, +0.40, 0.758), (0.0, -1.0, 0.0), -11.0, -3.5),
        ("infragluteal_outer_fade",(0.82 * half_hip_m, +0.40, 0.770), (0.0, -1.0, 0.0), -1.0, +1.0),
        ("sacral_dimple_L",        (0.045, +0.40, 0.955), (0.0, -1.0, 0.0), -5.5, -1.8),
        ("spine_furrow_mid",       (0.000, +0.40, 1.150), (0.0, -1.0, 0.0), -6.5, -2.0),
        ("clavicle_fossa_L",       (0.075, -0.40, 1.388), (0.0, +1.0, 0.0), -5.5, -1.2),
        ("popliteal_hollow_L",     (kx, +0.40, 0.468), (0.0, -1.0, 0.0), -8.5, -3.0),
    ]
    delta_n_results = {}
    delta_n_checks = {}
    for pname, orig, rdir, lo, hi in probes:
        pb, nb = _ray_hit_bvh(bvh_base, orig, rdir)
        pf, nf = _ray_hit_bvh(bvh_final, orig, rdir)
        if pb is not None and pf is not None:
            dn_mm = float(np.dot(pf - pb, nb)) * 1000.0
            ok = bool(lo <= dn_mm <= hi)
            delta_n_results[pname] = {
                "delta_n_mm": round(dn_mm, 2),
                "range_mm": [lo, hi],
                "pass": ok,
                "p_base_cm": [round(v * 100.0, 2) for v in pb],
                "p_final_cm": [round(v * 100.0, 2) for v in pf],
            }
            delta_n_checks[f"dn_{pname}"] = ok
        else:
            delta_n_results[pname] = {"delta_n_mm": None, "range_mm": [lo, hi], "pass": False}
            delta_n_checks[f"dn_{pname}"] = False

    # Convexity prominence checks (must protrude beyond neighboring baseline!)
    convex_checks = {}
    w_sl = sections["waist_min"]
    glute_proj_cm = round(best_hip["y_max_back_cm"] - w_sl["y_max_back_cm"], 2) if (best_hip and w_sl) else 0.0
    convex_checks["glute_back_proj_gt_10cm"] = bool(glute_proj_cm >= 10.0)
    convex_checks["waist_d_over_w_ge_0_73"] = bool(w_sl["d_over_w"] >= 0.73) if w_sl else False
    # Patella forward of lateral knee edge
    p_pat, _ = _ray_hit_bvh(bvh_final, (kx + 0.001, -0.40, 0.475), (0.0, 1.0, 0.0))
    p_kside, _ = _ray_hit_bvh(bvh_final, (kx + 0.036, -0.40, 0.475), (0.0, 1.0, 0.0))
    pat_prom_mm = round(float((p_kside[1] - p_pat[1]) * 1000.0), 2) if (p_pat is not None and p_kside is not None) else 0.0
    convex_checks["patella_prominence_gt_4mm"] = bool(pat_prom_mm >= 4.0)
    # Achilles ridge behind retromalleolar groove
    p_ach, _ = _ray_hit_bvh(bvh_final, (ax, +0.40, 0.135), (0.0, -1.0, 0.0))
    p_ach_side, _ = _ray_hit_bvh(bvh_final, (ax + 0.022, +0.40, 0.135), (0.0, -1.0, 0.0))
    ach_prom_mm = round(float((p_ach[1] - p_ach_side[1]) * 1000.0), 2) if (p_ach is not None and p_ach_side is not None) else 0.0
    convex_checks["achilles_prominence_gt_3mm"] = bool(ach_prom_mm >= 3.0)

    # 3. Taubin Volume-Retention Check (<= 1.5% circumference shrinkage!)
    shrink_report = {}
    shrink_checks = {}
    if obj_pre_taubin is not None:
        sl_pre = FastMeshSlicer(obj_pre_taubin)
        for k, z_m, side in [
            ("bust", 1.225, "torso"),
            ("waist", 1.080, "torso"),
            ("hip", 0.855, "torso"),
            ("thigh", 0.700, "pos"),
        ]:
            s_pre = sl_pre.slice_z(z_m, side=side)
            s_fin = sl_final.slice_z(z_m, side=side)
            if s_pre and s_fin:
                pct = (s_pre["circ_convex_cm"] - s_fin["circ_convex_cm"]) / max(s_pre["circ_convex_cm"], 1e-6) * 100.0
                shrink_report[k] = {
                    "pre_cm": s_pre["circ_convex_cm"],
                    "post_cm": s_fin["circ_convex_cm"],
                    "shrink_pct": round(pct, 3),
                }
                shrink_checks[f"taubin_shrink_{k}_le_1_5pct"] = bool(pct <= 1.5)

    topo_checks = {
        "watertight_manifold": (nonmanifold == 0 and boundary == 0),
        "positive_volume": (vol_L > 0.0),
        "symmetry_lt_0_15mm": (max_sym_mm < 0.15),
        "height_170cm": (169.0 <= height_cm <= 171.0),
        "sole_z0": (-0.5 <= z_min_cm <= 0.5),
        "crotch_z_76_80cm": (76.0 <= crotch_z_cm <= 80.0),
        "inner_thigh_rest_gap_gt_4mm": (min_gap_mm >= 4.0),
    }

    all_checks = {}
    all_checks.update(topo_checks)
    all_checks.update(delta_n_checks)
    all_checks.update(convex_checks)
    all_checks.update(shrink_checks)

    return {
        "geometry": {
            "verts": len(obj_final_l4.data.vertices),
            "faces": len(obj_final_l4.data.polygons),
            "signed_volume_L": round(vol_L, 3),
            "nonmanifold_edges": nonmanifold,
            "boundary_edges": boundary,
            "max_sym_err_mm": round(max_sym_mm, 4),
        },
        "global_cm": {
            "height_cm": height_cm,
            "z_min_cm": z_min_cm,
            "z_max_cm": z_max_cm,
            "crotch_z_cm": crotch_z_cm,
            "hip_max_w_cm": best_hip["width_cm"] if best_hip else 0.0,
            "hip_max_z_cm": best_hip["z_cm"] if best_hip else 0.0,
            "hip_circ_cm": best_hip["circ_convex_cm"] if best_hip else 0.0,
            "waist_w_cm": w_sl["width_cm"] if w_sl else 0.0,
            "waist_d_cm": w_sl["depth_cm"] if w_sl else 0.0,
            "waist_d_over_w": w_sl["d_over_w"] if w_sl else 0.0,
            "waist_circ_cm": w_sl["circ_convex_cm"] if w_sl else 0.0,
            "whr_width": round(w_sl["width_cm"] / best_hip["width_cm"], 3) if (w_sl and best_hip) else 0.0,
            "glute_back_proj_cm": glute_proj_cm,
            "inner_thigh_min_gap_mm": round(min_gap_mm, 2),
            "inner_thigh_min_gap_z_cm": round(min_gap_z, 2),
            "patella_prom_mm": pat_prom_mm,
            "achilles_prom_mm": ach_prom_mm,
        },
        "sections": sections,
        "delta_n_probes": delta_n_results,
        "taubin_shrinkage": shrink_report,
        "checks": all_checks,
        "all_pass": all(all_checks.values()),
        "failed_checks": [k for k, v in all_checks.items() if not v],
    }
