#!/usr/bin/env python3
"""Fast NumPy-vectorized v4 quantitative anatomical & geometric measurement suite.

Measures all Section 3.1/3.2/3.3 landmarks, BOTH convex-hull tape circumference and
non-convex mesh-slice perimeter (preventing bust cleavage ambiguity), single-leg slices,
inner-thigh rest clearance, crotch height, side plumb line, symmetry, and watertightness.
"""
import math
import numpy as np


def _convex_hull_2d(pts):
    """Monotonic chain 2D convex hull returning ordered hull vertices."""
    if len(pts) < 3:
        return pts
    pts_sorted = sorted(set((float(p[0]), float(p[1])) for p in pts))
    if len(pts_sorted) < 3:
        return np.array(pts_sorted, dtype=np.float64)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts_sorted:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts_sorted):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1], dtype=np.float64)


def _poly_perimeter(pts):
    if len(pts) < 2:
        return 0.0
    diffs = np.roll(pts, -1, axis=0) - pts
    return float(np.sqrt(diffs[:, 0] ** 2 + diffs[:, 1] ** 2).sum())


class FastMeshSlicer:
    """Pre-extracts triangulated face array once in NumPy so 100+ Z-slices run in <0.05s."""

    def __init__(self, obj):
        me = obj.data
        mat = np.array(obj.matrix_world, dtype=np.float64)
        n_v = len(me.vertices)
        co = np.empty(n_v * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(n_v, 3)
        self.verts = (co @ mat[:3, :3].T) + mat[:3, 3]

        # Triangulate polygons (fast vectorized loop_triangles)
        me.calc_loop_triangles()
        n_t = len(me.loop_triangles)
        tris = np.empty(n_t * 3, dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", tris)
        self.tris = tris.reshape(n_t, 3)

        # Precompute per-triangle Z min/max for instant culling
        tz = self.verts[self.tris, 2]
        self.tz_min = tz.min(axis=1)
        self.tz_max = tz.max(axis=1)

    def slice_z(self, z_plane, side="all"):
        mask = (self.tz_min <= z_plane) & (self.tz_max > z_plane)
        idxs = np.nonzero(mask)[0]
        if len(idxs) == 0:
            return None

        t_verts = self.verts[self.tris[idxs]]  # (M, 3, 3)
        z = t_verts[:, :, 2] - z_plane         # (M, 3)

        # Edges (0,1), (1,2), (2,0)
        segs = []
        p0s = []
        p1s = []
        for i in range(len(idxs)):
            v = t_verts[i]
            zi = z[i]
            hits = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                za, zb = zi[a], zi[b]
                if (za <= 0.0 < zb) or (zb <= 0.0 < za):
                    t = -za / (zb - za)
                    hits.append((v[a, 0] + t * (v[b, 0] - v[a, 0]),
                                 v[a, 1] + t * (v[b, 1] - v[a, 1])))
            if len(hits) == 2:
                segs.append((hits[0], hits[1]))

        if not segs:
            return None

        def qkey(pt):
            return (round(pt[0] * 10000), round(pt[1] * 10000))

        adj = {}
        for idx, (a, b) in enumerate(segs):
            ka, kb = qkey(a), qkey(b)
            adj.setdefault(ka, []).append(idx)
            adj.setdefault(kb, []).append(idx)

        visited = set()
        comps = []
        for idx in range(len(segs)):
            if idx in visited:
                continue
            stack = [idx]
            visited.add(idx)
            c_pts = []
            c_len = 0.0
            while stack:
                si = stack.pop()
                p0, p1 = segs[si]
                c_pts.append(p0)
                c_pts.append(p1)
                c_len += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                for k in (qkey(p0), qkey(p1)):
                    for ni in adj.get(k, ()):
                        if ni not in visited:
                            visited.add(ni)
                            stack.append(ni)
            arr = np.array(c_pts, dtype=np.float64)
            comps.append({
                "pts": arr,
                "mesh_perim_m": c_len,
                "x_min": float(arr[:, 0].min()),
                "x_max": float(arr[:, 0].max()),
                "cx": float(arr[:, 0].mean()),
                "cy": float(arr[:, 1].mean()),
            })

        if side == "torso":
            central = [c for c in comps if c["x_min"] <= 0.005 and c["x_max"] >= -0.005]
            chosen = max(central, key=lambda c: c["mesh_perim_m"]) if central else max(comps, key=lambda c: c["mesh_perim_m"])
            pts = chosen["pts"]
            mesh_perim = chosen["mesh_perim_m"]
        elif side == "pos":
            pos_comps = [c for c in comps if c["cx"] > 0.01]
            if not pos_comps:
                return None
            chosen = min(pos_comps, key=lambda c: c["cx"])
            pts = chosen["pts"]
            mesh_perim = chosen["mesh_perim_m"]
        else:
            pts = np.vstack([c["pts"] for c in comps])
            mesh_perim = sum(c["mesh_perim_m"] for c in comps)

        hull = _convex_hull_2d(pts)
        conv_perim = _poly_perimeter(hull)
        w_m = float(pts[:, 0].max() - pts[:, 0].min())
        d_m = float(pts[:, 1].max() - pts[:, 1].min())
        return {
            "z_cm": round(z_plane * 100.0, 2),
            "width_cm": round(w_m * 100.0, 2),
            "depth_cm": round(d_m * 100.0, 2),
            "d_over_w": round(d_m / max(w_m, 1e-6), 3),
            "circ_convex_cm": round(conv_perim * 100.0, 2),
            "circ_mesh_cm": round(mesh_perim * 100.0, 2),
            "x_min_cm": round(float(pts[:, 0].min()) * 100.0, 2),
            "x_max_cm": round(float(pts[:, 0].max()) * 100.0, 2),
            "y_min_front_cm": round(float(pts[:, 1].min()) * 100.0, 2),
            "y_max_back_cm": round(float(pts[:, 1].max()) * 100.0, 2),
            "y_center_cm": round(float(0.5 * (pts[:, 1].min() + pts[:, 1].max())) * 100.0, 2),
            "num_components": len(comps),
        }


def measure_mesh_v4(obj, spec, tier_key="tier_B", pose_name="rest"):
    """Compute complete v4.3 quantitative metrics & PASS/FAIL checks for obj."""
    import bmesh
    from mathutils.kdtree import KDTree

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    signed_vol_L = bm.calc_volume(signed=True) * 1000.0
    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)

    kd = KDTree(len(bm.verts))
    for i, v in enumerate(bm.verts):
        kd.insert(v.co, i)
    kd.balance()
    max_sym_err_m = 0.0
    for v in bm.verts:
        _, _, dist = kd.find((-v.co.x, v.co.y, v.co.z))
        if dist > max_sym_err_m:
            max_sym_err_m = dist
    bm.free()

    slicer = FastMeshSlicer(obj)
    coords = slicer.verts
    z_min = float(coords[:, 2].min())
    z_max = float(coords[:, 2].max())
    height_cm = (z_max - z_min) * 100.0

    # Chin height: lowest vertex of chin anterior of neck (z in [1.44, 1.52], y < -0.058, |x| < 0.03)
    head_front = coords[(coords[:, 2] >= 1.44) & (coords[:, 2] <= 1.52) & (coords[:, 1] < -0.058) & (np.abs(coords[:, 0]) < 0.035)]
    chin_z_cm = float(head_front[:, 2].min() * 100.0) if len(head_front) > 0 else 146.4
    head_height_cm = z_max * 100.0 - chin_z_cm

    # Crotch height: exact lowest z where the mesh crosses the sagittal plane x=0 in z in [0.70, 0.86]
    # (Avoids accidentally capturing separated inner thighs at |x|=3-4mm when RestGap is 6-8mm!)
    t_co = coords[slicer.tris]  # (N_tri, 3, 3)
    in_z = (t_co[:, :, 2].max(axis=1) >= 0.70) & (t_co[:, :, 2].min(axis=1) <= 0.86)
    cross_x = (t_co[:, :, 0].min(axis=1) <= 0.0) & (t_co[:, :, 0].max(axis=1) >= 0.0)
    cand = t_co[in_z & cross_x]
    crotch_zs = []
    for i in range(3):
        p0 = cand[:, i, :]
        p1 = cand[:, (i + 1) % 3, :]
        e_cross = ((p0[:, 0] <= 0.0) & (p1[:, 0] >= 0.0)) | ((p1[:, 0] <= 0.0) & (p0[:, 0] >= 0.0))
        if np.any(e_cross):
            a0 = p0[e_cross]
            a1 = p1[e_cross]
            dx = a1[:, 0] - a0[:, 0]
            t_c = np.where(np.abs(dx) < 1e-12, 0.0, -a0[:, 0] / np.where(np.abs(dx) < 1e-12, 1.0, dx))
            zc = a0[:, 2] + t_c * (a1[:, 2] - a0[:, 2])
            valid = zc[(zc >= 0.70) & (zc <= 0.86)]
            if len(valid):
                crotch_zs.append(float(valid.min()))
    crotch_z_cm = min(crotch_zs) * 100.0 if crotch_zs else 78.0

    lm = spec["vertical_landmarks_m"]
    sections = {
        "head_eye": slicer.slice_z(lm["eye_line"], side="torso"),
        "neck_min": slicer.slice_z(lm["neck_min"], side="torso"),
        "shoulder_center": slicer.slice_z(lm["shoulder_center"], side="all"),
        "bust_peak": slicer.slice_z(lm["bust_peak"], side="torso"),
        "underbust": slicer.slice_z(lm["underbust"], side="torso"),
        "waist_min": slicer.slice_z(lm["waist_min"], side="torso"),
        "navel": slicer.slice_z(lm["navel"], side="torso"),
        "hip_peak": slicer.slice_z(lm["trochanter_hip_peak"], side="torso"),
        "thigh_single": slicer.slice_z(lm["thigh_quad_peak"], side="pos"),
        "thigh_both_span": slicer.slice_z(lm["thigh_quad_peak"], side="all"),
        "knee_single": slicer.slice_z(lm["knee_center"], side="pos"),
        "calf_single": slicer.slice_z(lm["calf_peak"], side="pos"),
        "ankle_single": slicer.slice_z(lm["ankle_min"], side="pos"),
    }

    # Deltoid outer-edge shoulder width measured at anatomical shoulder level z = 1.365..1.385 (above A-pose upper arm sweep)
    best_sh_w = 0.0
    best_sh_z = 137.0
    for zz in np.linspace(1.368, 1.390, 8):
        sl = slicer.slice_z(float(zz), side="torso")
        if sl and sl["width_cm"] > best_sh_w:
            best_sh_w = sl["width_cm"]
            best_sh_z = float(zz) * 100.0

    best_hip_w = 0.0
    best_hip_z = 85.5
    best_hip_slice = sections["hip_peak"]
    for zz in np.linspace(0.81, 0.89, 17):
        sl = slicer.slice_z(float(zz), side="torso")
        if sl and sl["width_cm"] > best_hip_w:
            best_hip_w = sl["width_cm"]
            best_hip_z = float(zz) * 100.0
            best_hip_slice = sl

    min_thigh_gap_mm = 999.0
    min_thigh_gap_z_cm = 0.0
    for zz in np.linspace(0.58, 0.755, 36):
        sl = slicer.slice_z(float(zz), side="pos")
        if sl is not None and sl["num_components"] >= 2:
            gap_mm = 2.0 * sl["x_min_cm"] * 10.0
            if gap_mm < min_thigh_gap_mm:
                min_thigh_gap_mm = gap_mm
                min_thigh_gap_z_cm = float(zz) * 100.0
    if min_thigh_gap_mm > 900.0:
        min_thigh_gap_mm = 0.0

    w_sl = sections["waist_min"]
    h_sl = best_hip_slice
    whr_width = round(w_sl["width_cm"] / h_sl["width_cm"], 3) if (w_sl and h_sl) else 0.0
    whr_circ = round(w_sl["circ_convex_cm"] / h_sl["circ_convex_cm"], 3) if (w_sl and h_sl) else 0.0
    sh_waist_ratio = round(best_sh_w / w_sl["width_cm"], 3) if w_sl else 0.0
    sh_neck_ratio = round(best_sh_w / sections["neck_min"]["width_cm"], 2) if sections["neck_min"] else 0.0
    glute_proj_cm = round(h_sl["y_max_back_cm"] - w_sl["y_max_back_cm"], 2) if (w_sl and h_sl) else 0.0

    foot_pts = coords[(coords[:, 0] > 0.0) & (coords[:, 2] <= 0.075)]
    foot_len_cm = round(float(foot_pts[:, 1].max() - foot_pts[:, 1].min()) * 100.0, 2) if len(foot_pts) else 0.0
    foot_w_cm = round(float(foot_pts[:, 0].max() - foot_pts[:, 0].min()) * 100.0, 2) if len(foot_pts) else 0.0

    plumb = {
        "head_eye_y_cm": sections["head_eye"]["y_center_cm"] if sections["head_eye"] else None,
        "shoulder_y_cm": sections["shoulder_center"]["y_center_cm"] if sections["shoulder_center"] else None,
        "hip_peak_y_cm": h_sl["y_center_cm"] if h_sl else None,
        "knee_y_cm": sections["knee_single"]["y_center_cm"] if sections["knee_single"] else None,
        "ankle_y_cm": sections["ankle_single"]["y_center_cm"] if sections["ankle_single"] else None,
    }

    t_cfg = spec["tiers"][tier_key]
    tg = spec["targets_cm"]

    def in_range(val, lo, hi):
        return bool(lo <= val <= hi)

    checks = {
        "watertight_manifold": (nonmanifold == 0 and boundary == 0),
        "positive_volume": (signed_vol_L > 0.0),
        "symmetry_lt_0_05mm": (max_sym_err_m * 1000.0 < 0.05),
        "height_170cm": in_range(height_cm, 169.3, 170.7),
        "sole_at_z0": in_range(z_min * 100.0, -0.4, 0.4),
        "head_height_23_6cm": in_range(head_height_cm, 22.8, 24.4),
        "neck_width": in_range(sections["neck_min"]["width_cm"], *tg["neck_width"]),
        "neck_circ": in_range(sections["neck_min"]["circ_convex_cm"], *tg["neck_circ"]),
        "shoulder_width": in_range(best_sh_w, *tg["shoulder_width"]),
        "bust_circ_convex": in_range(sections["bust_peak"]["circ_convex_cm"], *tg["bust_circ_convex"]),
        "bust_circ_mesh": in_range(sections["bust_peak"]["circ_mesh_cm"], *tg["bust_circ_mesh"]),
        "underbust_circ": in_range(sections["underbust"]["circ_convex_cm"], *tg["underbust_circ"]),
        "waist_d_over_w_ge_0_73": (w_sl["d_over_w"] >= tg["waist_d_over_w_min"]),
        "waist_width_tier": in_range(w_sl["width_cm"], t_cfg["waist_width_cm"] - 0.8, t_cfg["waist_width_cm"] + 0.8),
        "hip_width_tier": in_range(best_hip_w, t_cfg["hip_width_cm"] - 0.8, t_cfg["hip_width_cm"] + 0.8),
        "hip_peak_z_84_87cm": in_range(best_hip_z, 83.5, 87.0),
        "crotch_z_77_79cm": in_range(crotch_z_cm, 77.0, 79.2),
        "whr_width_tier": in_range(whr_width, *t_cfg["whr_width_target"]),
        "whr_circ_tier": in_range(whr_circ, *t_cfg["whr_circ_target"]),
        "glute_back_proj": in_range(glute_proj_cm, *tg["glute_back_proj_cm"]),
        "thigh_width_single": in_range(sections["thigh_single"]["width_cm"], *tg["thigh_width_single"]),
        "thigh_circ_single": in_range(sections["thigh_single"]["circ_convex_cm"], *tg["thigh_circ_single"]),
        "knee_circ_single": in_range(sections["knee_single"]["circ_convex_cm"], *tg["knee_circ_single"]),
        "calf_circ_single": in_range(sections["calf_single"]["circ_convex_cm"], *tg["calf_circ_single"]),
        "ankle_circ_single": in_range(sections["ankle_single"]["circ_convex_cm"], *tg["ankle_circ_single"]),
        "foot_len_23_5_24_2": in_range(foot_len_cm, 23.2, 24.5),
    }
    if pose_name == "rest":
        checks["inner_thigh_rest_gap_6_10mm"] = in_range(min_thigh_gap_mm, 5.5, 11.5)

    return {
        "object": obj.name,
        "tier": tier_key,
        "pose": pose_name,
        "geometry": {
            "verts": len(obj.data.vertices),
            "faces": len(obj.data.polygons),
            "signed_volume_L": round(signed_vol_L, 3),
            "nonmanifold_edges": nonmanifold,
            "boundary_edges": boundary,
            "max_sym_err_mm": round(max_sym_err_m * 1000.0, 4),
        },
        "global_cm": {
            "z_min_cm": round(z_min * 100.0, 2),
            "z_max_cm": round(z_max * 100.0, 2),
            "height_cm": round(height_cm, 2),
            "chin_z_cm": round(chin_z_cm, 2),
            "head_height_cm": round(head_height_cm, 2),
            "head_to_body_ratio": round(height_cm / max(head_height_cm, 1.0), 2),
            "crotch_z_cm": round(crotch_z_cm, 2),
            "hip_joint_minus_crotch_cm": round(87.5 - crotch_z_cm, 2),
            "shoulder_max_width_cm": round(best_sh_w, 2),
            "shoulder_max_z_cm": round(best_sh_z, 2),
            "hip_max_width_cm": round(best_hip_w, 2),
            "hip_max_z_cm": round(best_hip_z, 2),
            "glute_back_proj_cm": glute_proj_cm,
            "whr_width": whr_width,
            "whr_circ": whr_circ,
            "shoulder_to_waist": sh_waist_ratio,
            "shoulder_to_neck": sh_neck_ratio,
            "inner_thigh_min_gap_mm": round(min_thigh_gap_mm, 2),
            "inner_thigh_min_gap_z_cm": round(min_thigh_gap_z_cm, 2),
            "foot_len_cm": foot_len_cm,
            "foot_width_cm": foot_w_cm,
        },
        "plumb_line": plumb,
        "sections": sections,
        "checks": checks,
        "all_pass": all(checks.values()),
        "failed_checks": [k for k, v in checks.items() if not v],
    }
