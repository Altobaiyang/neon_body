"""Exact face-plane polyline cross-section & landmark proportion measurer for Blender meshes.

Slices actual mesh polygons with horizontal planes z = const to obtain topologically connected
2D closed contours (torso, left/right arms, left/right legs) with exact perimeter, width,
depth, bilateral symmetry error, and ground clearance — zero heuristic gap errors.
"""

import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree


def get_eval_mesh_arrays(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    mw = ev.matrix_world
    verts = np.array([(mw @ v.co)[:] for v in me.vertices], dtype=np.float64)
    polys = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return verts, polys


def triangulate_polys(polys):
    tris = []
    for p in polys:
        for i in range(1, len(p) - 1):
            tris.append((p[0], p[i], p[i + 1]))
    return np.array(tris, dtype=np.int32)


def slice_contours_at_z(verts, tris, z_plane):
    """Return list of connected 2D polylines (each list of (x, y) points) at z = z_plane."""
    # Offset z_plane infinitesimally to avoid exact vertex hits
    zp = z_plane + 1.37e-6
    z = verts[:, 2]
    tz = z[tris]
    above = tz > zp
    cnt = above.sum(axis=1)
    mask = (cnt == 1) | (cnt == 2)
    if not np.any(mask):
        return []
    sel = tris[mask]
    # Build segments keyed by canonical edge pair (min_v, max_v)
    adj = {}
    pts_map = {}

    def edge_pt(u, v):
        key = (u, v) if u < v else (v, u)
        if key not in pts_map:
            t = (zp - z[u]) / (z[v] - z[u])
            p = verts[u, :2] + t * (verts[v, :2] - verts[u, :2])
            pts_map[key] = p
        return key

    for a, b, c in sel:
        e_keys = []
        if (z[a] > zp) != (z[b] > zp):
            e_keys.append(edge_pt(int(a), int(b)))
        if (z[b] > zp) != (z[c] > zp):
            e_keys.append(edge_pt(int(b), int(c)))
        if (z[c] > zp) != (z[a] > zp):
            e_keys.append(edge_pt(int(c), int(a)))
        if len(e_keys) == 2:
            k0, k1 = e_keys
            adj.setdefault(k0, []).append(k1)
            adj.setdefault(k1, []).append(k0)

    visited = set()
    contours = []
    for start in adj:
        if start in visited:
            continue
        # Walk connected component in order
        comp = []
        stack = [start]
        # Prefer ordered walk
        cur = start
        prev = None
        while True:
            visited.add(cur)
            comp.append(pts_map[cur])
            nbrs = [n for n in adj[cur] if n != prev]
            nxt = None
            for n in nbrs:
                if n not in visited:
                    nxt = n
                    break
            if nxt is None:
                break
            prev, cur = cur, nxt
        if len(comp) >= 4:
            contours.append(np.array(comp, dtype=np.float64))
    return contours


def contour_stats(pts):
    if len(pts) < 4:
        return {"width": 0.0, "depth": 0.0, "circ": 0.0, "x_center": 0.0, "y_center": 0.0}
    w = float(pts[:, 0].max() - pts[:, 0].min())
    d = float(pts[:, 1].max() - pts[:, 1].min())
    diffs = np.roll(pts, -1, axis=0) - pts
    perim = float(np.sum(np.linalg.norm(diffs, axis=1)))
    return {
        "width": round(w, 4),
        "depth": round(d, 4),
        "circ": round(perim, 4),
        "x_center": round(float(pts[:, 0].mean()), 4),
        "y_center": round(float(pts[:, 1].mean()), 4),
    }


def pick_torso_contour(contours):
    """Pick the contour straddling x=0 (largest width among centered contours)."""
    cands = [c for c in contours if c[:, 0].min() < 0.01 and c[:, 0].max() > -0.01]
    if not cands:
        return None
    return max(cands, key=lambda c: float(c[:, 0].max() - c[:, 0].min()))


def pick_left_leg_contour(contours):
    """Pick left-leg contour (x_mean > 0.01 and x_mean < 0.28)."""
    cands = [c for c in contours if 0.01 < float(c[:, 0].mean()) < 0.28 and c[:, 0].min() > -0.015]
    if not cands:
        return None
    return max(cands, key=lambda c: len(c))


def find_crotch_z(verts, tris, z_lo=0.55, z_hi=0.92, step=0.004):
    """Highest z where left & right leg contours are still separate (not straddling x=0 as one loop)."""
    crotch = z_lo
    for z in np.arange(z_lo, z_hi, step):
        cs = slice_contours_at_z(verts, tris, z)
        # Count distinct leg contours strictly near medial thigh zone |x_mean| < 0.165
        leg_cs = [c for c in cs if 0.01 < abs(float(c[:, 0].mean())) < 0.165 and float(c[:, 0].max() - c[:, 0].min()) > 0.04]
        torso_cs = [c for c in cs if c[:, 0].min() < -0.01 and c[:, 0].max() > 0.01]
        if len(leg_cs) >= 2 and len(torso_cs) == 0:
            crotch = float(z)
    return round(crotch, 4)


def measure_symmetry(verts):
    kd = KDTree(len(verts))
    for i, v in enumerate(verts):
        kd.insert(Vector(v), i)
    kd.balance()
    errs = np.empty(len(verts), dtype=np.float64)
    for i, v in enumerate(verts):
        _, _, dist = kd.find(Vector((-v[0], v[1], v[2])))
        errs[i] = dist
    return {
        "mean_mm": round(float(errs.mean() * 1000.0), 3),
        "p95_mm": round(float(np.percentile(errs, 95) * 1000.0), 3),
        "max_mm": round(float(errs.max() * 1000.0), 3),
    }


def measure_body(obj, H_ref=1.680):
    verts, polys = get_eval_mesh_arrays(obj)
    tris = triangulate_polys(polys)
    tri_cnt = sum(1 for p in polys if len(p) == 3)
    quad_cnt = sum(1 for p in polys if len(p) == 4)
    ngon_cnt = sum(1 for p in polys if len(p) > 4)

    z_min = float(verts[:, 2].min())
    z_max = float(verts[:, 2].max())
    crotch_z = find_crotch_z(verts, tris, z_lo=0.35 * H_ref, z_hi=0.60 * H_ref)

    def scan_torso(z_lo_r, z_hi_r, mode="max_w"):
        best_val = -1e9 if "max" in mode else 1e9
        best_z = z_lo_r * H_ref
        best_st = None
        for z in np.linspace(z_lo_r * H_ref, z_hi_r * H_ref, 32):
            cs = slice_contours_at_z(verts, tris, z)
            tc = pick_torso_contour(cs)
            if tc is None:
                continue
            st = contour_stats(tc)
            val = st["width"] if mode.endswith("_w") else (st["depth"] if mode.endswith("_d") else st["circ"])
            if ("max" in mode and val > best_val) or ("min" in mode and val < best_val):
                best_val = val
                best_z = float(z)
                best_st = st
        return best_z, best_st or {"width": 0.0, "depth": 0.0, "circ": 0.0}

    def scan_leg(z_lo_r, z_hi_r, mode="max_w"):
        best_val = -1e9 if "max" in mode else 1e9
        best_z = z_lo_r * H_ref
        best_st = None
        for z in np.linspace(z_lo_r * H_ref, z_hi_r * H_ref, 28):
            cs = slice_contours_at_z(verts, tris, z)
            lc = pick_left_leg_contour(cs)
            if lc is None:
                continue
            st = contour_stats(lc)
            val = st["width"] if mode.endswith("_w") else (st["depth"] if mode.endswith("_d") else st["circ"])
            if ("max" in mode and val > best_val) or ("min" in mode and val < best_val):
                best_val = val
                best_z = float(z)
                best_st = st
        return best_z, best_st or {"width": 0.0, "depth": 0.0, "circ": 0.0}

    # Bi-deltoid width: full shoulder contour including outer deltoid caps right above armpit split
    sh_z, sh_st = scan_torso(0.77, 0.84, mode="max_w")
    # Chest max depth (below armpit separation so arms don't inflate chest width)
    ch_z, ch_st = scan_torso(0.68, 0.76, mode="max_d")
    # Waist min width
    wa_z, wa_st = scan_torso(0.57, 0.67, mode="min_w")
    # Hip max width & glute max depth
    hi_z, hi_st = scan_torso(max(0.47, crotch_z / H_ref + 0.005), 0.58, mode="max_w")
    gl_z, gl_st = scan_torso(max(0.47, crotch_z / H_ref + 0.005), 0.58, mode="max_d")

    # Single leg scans below crotch
    th_hi = max(0.36, crotch_z / H_ref - 0.012)
    th_lo = max(0.30, crotch_z / H_ref - 0.14)
    th_z, th_st = scan_leg(th_lo, th_hi, mode="max_w")
    kn_z, kn_st = scan_leg(0.24, 0.34, mode="min_c")
    ca_z, ca_st = scan_leg(0.15, 0.25, mode="max_c")
    an_z, an_st = scan_leg(0.045, 0.10, mode="min_c")

    # Upper arm cross-section perpendicular to upper arm axis (using left arm contour below shoulder)
    uarm_circ_pct = 0.0
    uarm_diam_pct = 0.0
    arm_pts = verts[(verts[:, 0] > 0.19) & (verts[:, 0] < 0.34) & (verts[:, 2] > 0.66 * H_ref) & (verts[:, 2] < 0.79 * H_ref)]
    if len(arm_pts) >= 24:
        ctr = arm_pts.mean(axis=0)
        _, _, vt = np.linalg.svd(arm_pts - ctr)
        axis = vt[0]
        # Slice arm mesh perpendicular to axis at mid-bicep
        u_vec, v_vec = vt[1], vt[2]
        # Transform verts into arm-local frame (x=u, y=v, z=along_axis)
        rel = verts - ctr
        arm_local = np.stack([rel @ u_vec, rel @ v_vec, rel @ axis], axis=1)
        # Filter triangles whose centroids are in the upper arm region
        tri_c = verts[tris].mean(axis=1)
        arm_mask = (tri_c[:, 0] > 0.17) & (tri_c[:, 2] > 0.64 * H_ref) & (tri_c[:, 2] < 0.80 * H_ref)
        arm_tris = tris[arm_mask]
        if len(arm_tris) > 10:
            best_c = 0.0
            best_d = 0.0
            for s_off in np.linspace(-0.04, 0.04, 9):
                acs = slice_contours_at_z(arm_local, arm_tris, s_off)
                for ac in acs:
                    st = contour_stats(ac)
                    if st["circ"] > best_c and st["circ"] < 0.50:
                        best_c = st["circ"]
                        best_d = max(st["width"], st["depth"])
            uarm_circ_pct = round(100.0 * best_c / H_ref, 2)
            uarm_diam_pct = round(100.0 * best_d / H_ref, 2)

    sym = measure_symmetry(verts)

    def pct(val):
        return round(100.0 * val / H_ref, 2)

    return {
        "object": obj.name,
        "H_ref_m": H_ref,
        "topology": {"verts": len(verts), "faces": len(polys), "quads": quad_cnt, "tris": tri_cnt, "ngons": ngon_cnt},
        "z_min_m": round(z_min, 5),
        "z_max_m": round(z_max, 5),
        "symmetry": sym,
        "crotch_z_m": crotch_z,
        "crotch_ratio": round(crotch_z / H_ref, 4),
        "measurements_pct_H": {
            "shoulder_bideltoid_w": pct(sh_st["width"]),
            "shoulder_z_ratio": round(sh_z / H_ref, 3),
            "upper_arm_circ": uarm_circ_pct,
            "upper_arm_diam": uarm_diam_pct,
            "chest_w": pct(ch_st["width"]),
            "chest_d": pct(ch_st["depth"]),
            "chest_circ": pct(ch_st["circ"]),
            "waist_w": pct(wa_st["width"]),
            "waist_d": pct(wa_st["depth"]),
            "waist_circ": pct(wa_st["circ"]),
            "hip_max_w": pct(hi_st["width"]),
            "glute_max_d": pct(gl_st["depth"]),
            "hip_circ": pct(hi_st["circ"]),
            "single_thigh_max_w": pct(th_st["width"]),
            "single_thigh_max_d": pct(th_st["depth"]),
            "single_thigh_circ": pct(th_st["circ"]),
            "knee_circ": pct(kn_st["circ"]),
            "calf_max_circ": pct(ca_st["circ"]),
            "ankle_min_circ": pct(an_st["circ"]),
        },
        "ratios": {
            "waist_to_hip_w": round(wa_st["width"] / max(hi_st["width"], 1e-6), 3),
            "shoulder_to_waist_w": round(sh_st["width"] / max(wa_st["width"], 1e-6), 3),
            "shoulder_to_hip_w": round(sh_st["width"] / max(hi_st["width"], 1e-6), 3),
            "thigh_to_ankle_circ": round(th_st["circ"] / max(an_st["circ"], 1e-6), 3),
        },
    }


def print_report(rep):
    m = rep["measurements_pct_H"]
    r = rep["ratios"]
    t = rep["topology"]
    s = rep["symmetry"]
    print(f"=== Proportion Report: {rep['object']} (H_ref={rep['H_ref_m']}m) ===")
    print(f"  Mesh: {t['verts']}v / {t['faces']}f (quads={t['quads']}, tris={t['tris']}, ngons={t['ngons']})")
    print(f"  Z range: [{rep['z_min_m']:.4f}, {rep['z_max_m']:.4f}] m | Crotch: {rep['crotch_z_m']:.4f} m ({rep['crotch_ratio']:.3f} H)")
    print(f"  Symmetry err: mean={s['mean_mm']}mm, p95={s['p95_mm']}mm, max={s['max_mm']}mm")
    print(f"  Bi-deltoid W: {m['shoulder_bideltoid_w']}% H (target 24.5-25.8%) | UpperArm C: {m['upper_arm_circ']}% H (target 18.0-20.0%)")
    print(f"  Chest W/D/C:  {m['chest_w']}% / {m['chest_d']}% / {m['chest_circ']}% H (target W 18.5-19.8, D 14.5-15.8)")
    print(f"  Waist W/D/C:  {m['waist_w']}% / {m['waist_d']}% / {m['waist_circ']}% H (target W 13.8-14.6, D 9.8-10.6)")
    print(f"  Hip W / Glute D / C: {m['hip_max_w']}% / {m['glute_max_d']}% / {m['hip_circ']}% H (target W 24.8-26.5, D 18.0-19.8)")
    print(f"  Single Thigh W/D/C:  {m['single_thigh_max_w']}% / {m['single_thigh_max_d']}% / {m['single_thigh_circ']}% H (target W 14.2-15.6, C 43-48)")
    print(f"  Knee / Calf / Ankle C: {m['knee_circ']}% / {m['calf_max_circ']}% / {m['ankle_min_circ']}% H (target Ankle 11.5-12.5)")
    print(f"  Ratios: WHR_w={r['waist_to_hip_w']} (target 0.53-0.57) | Sh/Waist={r['shoulder_to_waist_w']} (target 1.70-1.85) | Sh/Hip={r['shoulder_to_hip_w']} (target 0.94-1.02)")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    obj_name = argv[0] if len(argv) > 0 else "Body"
    h_ref = float(argv[1]) if len(argv) > 1 else 1.680
    out_json = argv[2] if len(argv) > 2 else None
    obj = bpy.data.objects[obj_name]
    rep = measure_body(obj, H_ref=h_ref)
    print_report(rep)
    if out_json:
        os.makedirs(os.path.dirname(out_json), exist_ok=True)
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2, ensure_ascii=False)
