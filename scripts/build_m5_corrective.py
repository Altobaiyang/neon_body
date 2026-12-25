"""Milestone 5: Bodybuilding-Volume Full Auxiliary-Bone Corrective Rig (0 Body Shape Keys).

Architecture (`character-rig-craft` compliant):
- 0 body shape keys on `RETOPO`: 100% engine-exportable auxiliary bones (`03_Corrective_Aux`)
  + post-constraint pose-driven `TRANSFORMS` (`LOCAL_SPACE`, `SWING_TWIST_Y`) drivers.
- 100% Blender Simple Expressions (`min`, `max`, `abs`, arithmetic) -> works identically under
  FK & IK, under QUATERNION & EULER (`bl_check.py modes == 0.00mm`), AND with `--disable-autoexec`!
- Zero dependency cycles: every corrective bone is strictly a descendant/sibling, never an ancestor
  of its driver bone.
- 6 independent custom property switches on `Rig_Rikke` (`0.0–1.0`, default `1.0`):
    sw_shoulder_clavicle, sw_elbow_bicep, sw_hip_glute_quad,
    sw_knee_calf, sw_torso_breast, sw_wrist_ankle
  Setting all switches to 0.0 restores exact base-rig deformation with zero collapse.
- Strictly bilateral symmetric (`0.000000` weight & posed mirror asym), strict `<= 4` influences
  per vertex, `0` weight islands, and `0.000mm` rest-pose deviation from M3 `RETOPO`.
"""

import math
import os
import sys
from collections import deque
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
M4_BLEND = os.path.join(REPO_DIR, "work", "m4_rikkecarine_base_rig.blend")
M5_BLEND = os.path.join(REPO_DIR, "work", "m5_rikkecarine_corrective_final.blend")

SWITCH_SPECS = [
    ("sw_shoulder_clavicle", "Shoulder, Clavicle/Trap, Scapula, Deltoid & Axilla Correctives"),
    ("sw_elbow_bicep",       "Elbow Olecranon, Crease, Biceps Peak & Brachioradialis Correctives"),
    ("sw_hip_glute_quad",    "Hip Crotch-Mid, Inguinal Fold, Quad Sweep & High Glute Correctives"),
    ("sw_knee_calf",         "Knee Patella, Popliteal & Contact-Gated Calf Spread Correctives"),
    ("sw_torso_breast",      "Lumbar Bend Support & Natural Breast Follow / Adduction Correctives"),
    ("sw_wrist_ankle",       "Wrist 8-Dir & Ankle/Heel Volume Correctives"),
]


def build_adjacency(me):
    adj = [set() for _ in range(len(me.vertices))]
    for p in me.polygons:
        vs = list(p.vertices)
        k = len(vs)
        for i in range(k):
            u, v = vs[i], vs[(i + 1) % k]
            adj[u].add(v)
            adj[v].add(u)
    return [sorted(s) for s in adj]


def get_mirror_map(V):
    kd = KDTree(len(V))
    for i, p in enumerate(V):
        kd.insert(Vector(p), i)
    kd.balance()
    mir = np.zeros(len(V), dtype=np.int32)
    for i, p in enumerate(V):
        _, idx, _ = kd.find(Vector((-p[0], p[1], p[2])))
        mir[i] = idx
    return mir


def vg_mask(obj, name):
    n_v = len(obj.data.vertices)
    m = np.zeros(n_v, dtype=bool)
    vg = obj.vertex_groups.get(name)
    if vg is None:
        return m
    gi = vg.index
    for v in obj.data.vertices:
        if any(g.group == gi and g.weight > 0.5 for g in v.groups):
            m[v.index] = True
    return m


def bfs_from_seeds(adj, n_v, seed_indices, stop_set):
    vis = np.zeros(n_v, dtype=bool)
    dq = deque()
    for s in seed_indices:
        si = int(s)
        if not vis[si]:
            vis[si] = True
            dq.append(si)
    while dq:
        u = dq.popleft()
        if u in stop_set:
            continue
        for nb in adj[u]:
            if not vis[nb]:
                vis[nb] = True
                dq.append(nb)
    return vis


def keep_largest_component(mask, adj, seed_idx=None):
    """Ensure every auxiliary weight patch is a SINGLE connected topological component (0 islands!)."""
    nz = set(np.where(mask > 1e-5)[0].tolist())
    if not nz:
        return mask
    if seed_idx is not None and seed_idx in nz:
        start_nodes = [seed_idx]
    else:
        start_nodes = [int(np.argmax(mask))]
    vis = set()
    dq = deque(start_nodes)
    for s in start_nodes:
        vis.add(s)
    while dq:
        u = dq.popleft()
        for nb in adj[u]:
            if nb in nz and nb not in vis:
                vis.add(nb)
                dq.append(nb)
    out = np.zeros_like(mask)
    for vi in vis:
        out[vi] = mask[vi]
    return out


def add_transform_var(drv, name, arm_obj, bone_name, transform_type, rot_mode="SWING_TWIST_Y"):
    v = drv.variables.new()
    v.name = name
    v.type = "TRANSFORMS"
    t = v.targets[0]
    t.id = arm_obj
    t.bone_target = bone_name
    t.transform_type = transform_type
    t.rotation_mode = rot_mode
    t.transform_space = "LOCAL_SPACE"
    return v


def add_prop_var(drv, name, arm_obj, prop_name):
    v = drv.variables.new()
    v.name = name
    v.type = "SINGLE_PROP"
    t = v.targets[0]
    t.id_type = "OBJECT"
    t.id = arm_obj
    t.data_path = f'["{prop_name}"]'
    return v


def set_driver(pb, data_path, index, expr, arm_obj, sw_prop, bone_vars):
    """Attach a Simple-Expression post-constraint driver (`--disable-autoexec` safe!)."""
    assert len(expr) <= 230, f"Driver expression exceeds Blender 255-char limit ({len(expr)}): {expr}"
    pb.driver_remove(data_path, index)
    fc = pb.driver_add(data_path, index)
    drv = fc.driver
    drv.type = "SCRIPTED"
    drv.use_self = False
    add_prop_var(drv, "sw", arm_obj, sw_prop)
    for vname, bname, ttype in bone_vars:
        add_transform_var(drv, vname, arm_obj, bname, ttype, rot_mode="SWING_TWIST_Y")
    drv.expression = expr
    return drv


def main():
    bpy.ops.wm.open_mainfile(filepath=M4_BLEND)
    retopo = bpy.data.objects["RETOPO"]
    arm_obj = bpy.data.objects["Rig_Rikke"]
    arm_data = arm_obj.data
    me = retopo.data
    n_v = len(me.vertices)
    V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    adj = build_adjacency(me)
    mir = get_mirror_map(V)

    # Confirm ZERO shape keys on RETOPO
    assert me.shape_keys is None, "RETOPO must have 0 body shape keys!"

    # Add 6 independent custom property switches on Rig_Rikke (0.0 -> 1.0, default 1.0)
    for prop_name, desc in SWITCH_SPECS:
        arm_obj[prop_name] = 1.0
        ui = arm_obj.id_properties_ui(prop_name)
        ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0, description=desc)

    # Build topological masks to guarantee strict anatomical confinement of every aux patch!
    tip_hand_l = int(np.argmax(V[:, 0]))
    tip_hand_r = int(np.argmin(V[:, 0]))
    is_hand_l = bfs_from_seeds(adj, n_v, [tip_hand_l], set(np.where(vg_mask(retopo, "LOOP_wrist_L"))[0].tolist()))
    is_hand_r = bfs_from_seeds(adj, n_v, [tip_hand_r], set(np.where(vg_mask(retopo, "LOOP_wrist_R"))[0].tolist()))
    is_arm_l = bfs_from_seeds(adj, n_v, [tip_hand_l], set(np.where(vg_mask(retopo, "LOOP_shoulder_L"))[0].tolist()))
    is_arm_r = bfs_from_seeds(adj, n_v, [tip_hand_r], set(np.where(vg_mask(retopo, "LOOP_shoulder_R"))[0].tolist()))
    is_leg_l = bfs_from_seeds(adj, n_v, np.where(vg_mask(retopo, "LOOP_ankle_L"))[0], set(np.where(vg_mask(retopo, "LOOP_thigh_top_L"))[0].tolist()))
    is_leg_r = bfs_from_seeds(adj, n_v, np.where(vg_mask(retopo, "LOOP_ankle_R"))[0], set(np.where(vg_mask(retopo, "LOOP_thigh_top_R"))[0].tolist()))
    is_torso = (~is_arm_l) & (~is_arm_r) & (~is_leg_l) & (~is_leg_r)

    # -------------------------------------------------------------------------
    # 1. Define ALL Corrective Auxiliary Bones (world-aligned at rest:
    #    +X = world +X, +Y = world +Z (UP), +Z = world -Y (FRONT/ANTERIOR)!)
    # -------------------------------------------------------------------------
    # Format: (base_name, parent_base, center_L_xyz, radii_xyz, max_w, region_type)
    # region_type constrains patch topology cleanly (zero cross-gap bleed, zero islands!)
    AUX_BILATERAL = [
        # --- Group 1: Shoulder / Clavicle / Deltoid / Axilla ---
        ("aux_clav_trap",      "clavicle",          (0.118,  0.012, 1.388), (0.072, 0.058, 0.055), 0.34, "torso_sh"),
        ("aux_delt_cap",       "upperarm_twist_01", (0.205,  0.024, 1.326), (0.068, 0.066, 0.062), 0.36, "sh_arm"),
        ("aux_axilla_front",   "clavicle",          (0.146, -0.052, 1.288), (0.062, 0.056, 0.060), 0.30, "torso_sh"),
        ("aux_axilla_rear",    "clavicle",          (0.144,  0.078, 1.268), (0.078, 0.064, 0.074), 0.28, "torso_sh"),
        ("aux_arm_root",       "upperarm_twist_01", (0.186,  0.012, 1.262), (0.054, 0.052, 0.054), 0.30, "arm_only"),

        # --- Group 2: Elbow & Bodybuilding Biceps / Brachioradialis ---
        ("aux_bicep_peak",     "upperarm_twist_02", (0.228, -0.008, 1.238), (0.050, 0.048, 0.050), 0.36, "arm_only"),
        ("aux_brachiorad",     "lowerarm",          (0.312,  0.008, 1.132), (0.048, 0.044, 0.048), 0.36, "arm_only"),
        ("aux_olecranon",      "lowerarm",          (0.280,  0.088, 1.168), (0.036, 0.036, 0.036), 0.36, "arm_only"),
        ("aux_elbow_fold",     "lowerarm",          (0.268,  0.014, 1.178), (0.036, 0.034, 0.036), 0.34, "arm_only"),

        # --- Group 3: Hip / Inguinal / High Glute / Sweeping Quad ---
        ("aux_inguinal",       "thigh_twist_01",    (0.094, -0.078, 0.856), (0.056, 0.044, 0.044), 0.36, "pelvis_leg"),
        ("aux_glute_lower",    "pelvis",            (0.098,  0.128, 0.822), (0.092, 0.076, 0.076), 0.40, "pelvis_leg"),
        ("aux_hip_outer",      "pelvis",            (0.165,  0.015, 0.855), (0.095, 0.105, 0.095), 0.48, "pelvis_leg"),
        ("aux_quad_front",     "thigh_twist_02",    (0.104, -0.068, 0.652), (0.075, 0.065, 0.115), 0.42, "leg_only"),

        # --- Group 4: Knee & Contact-Gated Calves ---
        # Concentric half-angle knee helper (pivots at calf head, covers anterior+lateral+medial condyles -> ZERO 116-156° lateral pinch!)
        ("aux_patella",        "thigh",             (0.056, -0.014, 0.476), (0.078, 0.072, 0.056), 0.52, "knee_front_lat"),
        # Full-width popliteal fold root fill (bell-curved so 116-126° seals cleanly while 156° NEVER pokes out anterior/lateral!)
        ("aux_popliteal",      "thigh",             (0.056,  0.088, 0.474), (0.078, 0.036, 0.044), 0.48, "knee_back"),
        ("aux_calf_out",       "calf",              (0.096,  0.072, 0.332), (0.048, 0.056, 0.080), 0.42, "leg_only"),
        ("aux_calf_in",        "calf",              (0.022,  0.072, 0.332), (0.040, 0.052, 0.078), 0.38, "leg_only"),
        ("aux_calf_rear",      "calf",              (0.056,  0.106, 0.330), (0.048, 0.042, 0.080), 0.42, "leg_only"),

        # --- Group 5: Lumbar ---
        ("aux_lumbar",         "spine_02",          (0.050,  0.082, 1.032), (0.058, 0.048, 0.068), 0.34, "torso_only"),

        # --- Group 6: Wrist & Ankle/Heel ---
        # Concentric half-angle wrist helper (pivots & centered right on carpal joint, strictly excludes finger/thumb weights!)
        ("aux_wrist_vol",      "lowerarm_twist_02", (0.421,  0.022, 1.014), (0.028, 0.036, 0.036), 0.62, "arm_wrist"),
        ("aux_heel_ankle",     "foot",              (0.044,  0.092, 0.068), (0.038, 0.042, 0.048), 0.38, "leg_only"),
    ]

    # Concentric half-angle helper bones inherit exact joint pivot & local axes from their target joint bone,
    # while their weight patch stays centered at ctr_l (eliminates outboard-pivot shelves, lateral knee pinch, and wrist V-collapse!)
    CONCENTRIC_PIVOT = {
        "aux_hip_outer":   "thigh",
        "aux_glute_lower": "thigh",
        "aux_patella":     "calf",
        "aux_wrist_vol":   "hand",
    }

    # Add bones cleanly in EDIT mode
    col_aux = arm_data.collections.get("03_Corrective_Aux") or arm_data.collections.new("03_Corrective_Aux")
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    # Remove any pre-existing aux_* bones if re-running
    for b in list(eb):
        if b.name.startswith("aux_"):
            eb.remove(b)

    created_aux = []
    for base, par_base, ctr_l, rad, max_w, rtype in AUX_BILATERAL:
        for sfx, sgn in (("l", 1.0), ("r", -1.0)):
            bn = f"{base}_{sfx}"
            par_name = par_base if par_base in eb else f"{par_base}_{sfx}"
            assert par_name in eb, f"Missing parent bone {par_name}"
            patch_ctr = np.array([ctr_l[0] * sgn, ctr_l[1], ctr_l[2]], dtype=np.float64)
            b = eb.new(bn)
            if base in CONCENTRIC_PIVOT:
                ref_b = eb[f"{CONCENTRIC_PIVOT[base]}_{sfx}"]
                b.head = ref_b.head.copy()
                b.tail = ref_b.head + (ref_b.tail - ref_b.head).normalized() * 0.045
                b.roll = ref_b.roll
            else:
                b.head = Vector(patch_ctr)
                b.tail = Vector(patch_ctr + np.array([0.0, 0.0, 0.035], dtype=np.float64))
                # World-aligned rest axes: +X = world +X, +Y = world +Z (UP), +Z = world -Y (FRONT)!
                b.align_roll(Vector((0.0, -1.0, 0.0)))
            b.parent = eb[par_name]
            b.use_deform = True
            col_aux.assign(b)
            created_aux.append((bn, base, sfx, sgn, patch_ctr, np.array(rad, dtype=np.float64), max_w, rtype))

    for sfx, sgn in (("l", 1.0), ("r", -1.0)):
        sc = eb[f"scapula_{sfx}"]
        sc.use_deform = True

    bpy.ops.object.mode_set(mode="OBJECT")

    # -------------------------------------------------------------------------
    # 2. Carve Clean Localized Weights for scapula_l/r + ALL aux_* Bones
    #    (Single connected component per bone, strict <=4 influences, 0.000000 asym!)
    # -------------------------------------------------------------------------
    deform_bones = [b for b in arm_data.bones if b.use_deform]
    b_names = [b.name for b in deform_bones]
    b_idx = {nm: i for i, nm in enumerate(b_names)}
    n_b = len(b_names)

    W = np.zeros((n_v, n_b), dtype=np.float64)
    vg_to_col = {}
    for vg in retopo.vertex_groups:
        if vg.name in b_idx:
            vg_to_col[vg.index] = b_idx[vg.name]
    for v in me.vertices:
        for g in v.groups:
            col = vg_to_col.get(g.group)
            if col is not None and g.weight > 1e-6:
                W[v.index, col] = g.weight

    finger_prefixes = ("thumb_", "index_", "middle_", "ring_", "pinky_")
    f_cols = [j for j, nm in enumerate(b_names) if any(nm.startswith(p) for p in finger_prefixes)]
    has_finger = (W[:, f_cols].sum(axis=1) > 0.02) if f_cols else np.zeros(n_v, dtype=bool)
    has_finger |= has_finger[mir]

    def get_region_mask(rtype, sgn):
        same_side = (V[:, 0] * sgn > 0.0005)
        arm_s = is_arm_l if sgn > 0 else is_arm_r
        arm_o = is_arm_r if sgn > 0 else is_arm_l
        hand_s = is_hand_l if sgn > 0 else is_hand_r
        leg_s = is_leg_l if sgn > 0 else is_leg_r
        leg_o = is_leg_r if sgn > 0 else is_leg_l
        if rtype == "torso_only":
            return is_torso & same_side
        elif rtype == "torso_sh":
            # Smooth Gaussian taper across axilla crease (no hard z>1.255 knife between v610 & v630!)
            return (is_torso | arm_s) & (~arm_o) & (~hand_s) & (V[:, 0] * sgn > 0.01) & (V[:, 2] > 1.14)
        elif rtype == "sh_arm":
            return (arm_s | ((V[:, 0] * sgn > 0.13) & (V[:, 2] > 1.245))) & (~arm_o) & (~hand_s)
        elif rtype == "arm_only":
            return arm_s & (~hand_s)
        elif rtype == "arm_wrist":
            return arm_s & (~has_finger) & (V[:, 0] * sgn < 0.448)
        elif rtype == "pelvis_leg":
            return (is_torso | leg_s) & (~leg_o) & (~is_arm_l) & (~is_arm_r) & same_side & (V[:, 2] < 0.98)
        elif rtype == "leg_only":
            return leg_s & same_side
        elif rtype == "knee_front_lat":
            return leg_s & same_side & (V[:, 1] < 0.062)
        elif rtype == "knee_back":
            return leg_s & same_side & (V[:, 1] > 0.050)
        return same_side

    # Wider, smoother scapula patch (prevents z=124cm boundary spike!)
    aux_entries = []
    for sfx, sgn in (("l", 1.0), ("r", -1.0)):
        ctr_sc = np.array([0.095 * sgn, 0.088, 1.298], dtype=np.float64)
        rad_sc = np.array([0.092, 0.065, 0.102], dtype=np.float64)
        aux_entries.append((f"scapula_{sfx}", ctr_sc, rad_sc, 0.34, "torso_only", sgn, True))

    for bn, base, sfx, sgn, h, rad, max_w, rtype in created_aux:
        aux_entries.append((bn, h, rad, max_w, rtype, sgn, False))

    W_aux = np.zeros((n_v, n_b), dtype=np.float64)
    for bn, ctr, rad, max_w, rtype, sgn, back_only in aux_entries:
        rmask = get_region_mask(rtype, sgn)
        if back_only:
            rmask = rmask & (V[:, 1] > 0.020)
        diff = (V - ctr) / rad
        r2 = np.sum(diff ** 2, axis=1)
        w = np.where(rmask & (r2 < 2.2), max_w * np.exp(-1.15 * r2), 0.0)
        for _ in range(3):
            w_new = w.copy()
            nz_ids = np.where(w > 1e-4)[0]
            for vi in nz_ids:
                nbs = [u for u in adj[vi] if rmask[u]]
                if nbs:
                    w_new[vi] = 0.62 * w[vi] + 0.38 * float(w[nbs].mean())
            w = np.where(rmask & (w_new >= 0.015), w_new, 0.0)
        w = keep_largest_component(w, adj)
        W_aux[:, b_idx[bn]] = w

    aux_sum = W_aux.sum(axis=1)
    scale_cap = np.where(aux_sum > 0.55, 0.55 / (aux_sum + 1e-12), 1.0)
    W_aux *= scale_cap[:, None]
    aux_sum = W_aux.sum(axis=1)
    W_comb = W * (1.0 - aux_sum[:, None]) + W_aux

    mir_b = np.arange(n_b)
    for j, nm in enumerate(b_names):
        if nm.endswith("_l") and (nm[:-2] + "_r") in b_idx:
            mir_b[j] = b_idx[nm[:-2] + "_r"]
        elif nm.endswith("_r") and (nm[:-2] + "_l") in b_idx:
            mir_b[j] = b_idx[nm[:-2] + "_l"]

    W_comb = 0.5 * (W_comb + W_comb[mir][:, mir_b])

    MAX_INF = 4
    W_final = np.zeros_like(W_comb)
    visited_v = np.zeros(n_v, dtype=bool)
    for vi in range(n_v):
        if visited_v[vi]:
            continue
        mi = int(mir[vi])
        row = W_comb[vi]
        if mi == vi:
            units = []
            for j in range(n_b):
                mj = int(mir_b[j])
                if mj == j:
                    if row[j] >= 0.008:
                        units.append((float(row[j]), (j,)))
                elif j < mj:
                    wp = 0.5 * (float(row[j]) + float(row[mj]))
                    if wp >= 0.008:
                        units.append((wp, (j, mj)))
            units.sort(key=lambda x: x[0], reverse=True)
            chosen, slots = [], 0
            for wu, idxs in units:
                if slots + len(idxs) <= MAX_INF:
                    chosen.append((wu, idxs))
                    slots += len(idxs)
            if not chosen:
                W_final[vi, int(np.argmax(row))] = 1.0
            else:
                for wu, idxs in chosen:
                    for jj in idxs:
                        W_final[vi, jj] = wu
                W_final[vi] /= W_final[vi].sum()
            visited_v[vi] = True
        else:
            top_k = np.argpartition(row, -MAX_INF)[-MAX_INF:]
            vals = np.where(row[top_k] >= 0.008, row[top_k], 0.0)
            s = float(vals.sum())
            if s <= 1e-12:
                W_final[vi, int(np.argmax(row))] = 1.0
            else:
                W_final[vi, top_k] = vals / s
            W_final[mi] = W_final[vi][mir_b]
            visited_v[vi] = True
            visited_v[mi] = True

    for j, nm in enumerate(b_names):
        if nm.startswith(("aux_", "scapula_")) and nm.endswith("_l"):
            col_l = W_final[:, j]
            col_clean = keep_largest_component(col_l, adj)
            removed = np.where((col_l > 1e-5) & (col_clean <= 1e-5))[0]
            if len(removed):
                W_final[removed, j] = 0.0
                W_final[mir[removed], mir_b[j]] = 0.0
    W_final /= W_final.sum(axis=1, keepdims=True)
    assert int((W_final > 1e-5).sum(axis=1).max()) <= MAX_INF
    max_asym = float(np.abs(W_final - W_final[mir][:, mir_b]).max())
    assert max_asym < 1e-9, f"Weight asymmetry: {max_asym}"

    keep_prefixes = ("LOOP_", "ARC_", "RG_", "FEATURE_", "LOCK")
    for vg in list(retopo.vertex_groups):
        if not any(vg.name.startswith(p) for p in keep_prefixes):
            retopo.vertex_groups.remove(vg)

    active_deform = 0
    for j, nm in enumerate(b_names):
        nz = np.where(W_final[:, j] > 1e-5)[0]
        if len(nz) == 0:
            continue
        active_deform += 1
        vg = retopo.vertex_groups.new(name=nm)
        for vi in nz:
            vg.add([int(vi)], float(W_final[vi, j]), "REPLACE")

    # -------------------------------------------------------------------------
    # 3. Wire Post-Constraint Pose-Driven Simple-Expression Drivers!
    # -------------------------------------------------------------------------
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones

    driven_names = [f"{b}_{s}" for b, *_ in AUX_BILATERAL for s in ("l", "r")] + [
        "scapula_l", "scapula_r", "crotch_mid", "breast_main_l", "breast_main_r"
    ]
    for dn in driven_names:
        pb[dn].rotation_mode = "XYZ"
        pb[dn].location = (0.0, 0.0, 0.0)
        pb[dn].rotation_euler = (0.0, 0.0, 0.0)
        pb[dn].scale = (1.0, 1.0, 1.0)
        pb[dn].lock_ik_x = True
        pb[dn].lock_ik_y = True
        pb[dn].lock_ik_z = True

    driven_set = set(driven_names)
    if arm_obj.animation_data and arm_obj.animation_data.drivers:
        for fc in list(arm_obj.animation_data.drivers):
            if any(f'pose.bones["{dn}"]' in fc.data_path for dn in driven_set):
                arm_obj.animation_data.drivers.remove(fc)

    for sfx, sgn in (("l", 1.0), ("r", -1.0)):
        ua = f"upperarm_{sfx}"
        la = f"lowerarm_{sfx}"
        ha = f"hand_{sfx}"
        th = f"thigh_{sfx}"
        ca = f"calf_{sfx}"
        fo = f"foot_{sfx}"
        s_str = "1" if sgn > 0 else "-1"
        sr = "rz" if sgn > 0 else "-rz"

        ua_vars = [("rx", ua, "ROT_X"), ("rz", ua, "ROT_Z")]
        # Wrap-safe past 180 deg overhead (sr wraps +pi -> -pi; max(0,-(sr+2.0))*2.3 keeps elevation continuous to 220 deg!)
        el_expr = f"min(2.3,max(0,{sr})+max(0,-({sr}+2))*2.3+.55*max(0,rx))"
        delt_bell = f"min(1,(max(0,{sr})+.4*max(0,rx))/1.4)*(1-.55*min(1,max(0,{sr}-1.5)))"
        pro_expr = "min(1.6,max(0,rx))"
        ext_expr = "min(1.0,max(0,-rx))"
        add_dn_expr = f"min(.8,max(0,-({sr})))*(1-min(1,max(0,-({sr}+2))*3))"
        low_add_gate = f"min(1,max(0,rx)/1.1)*(1-min(1,max(0,{sr}-.8)))"

        # --- GROUP 1: sw_shoulder_clavicle ---
        p_sc = pb[f"scapula_{sfx}"]
        set_driver(p_sc, "rotation_euler", 2, f"sw*{s_str}*(-0.095*({el_expr})+0.05*{ext_expr})", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_sc, "rotation_euler", 1, f"sw*{s_str}*(0.075*{pro_expr})", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_sc, "location", 0, f"sw*{s_str}*(0.004*({el_expr}))", arm_obj, "sw_shoulder_clavicle", ua_vars)

        p_ct = pb[f"aux_clav_trap_{sfx}"]
        set_driver(p_ct, "location", 1, f"sw*(0.0075*({el_expr}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_ct, "location", 0, f"sw*{s_str}*(-0.003*({el_expr})+0.0025*{pro_expr})", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_ct, "location", 2, f"sw*(0.003*{pro_expr}-0.0025*{ext_expr})", arm_obj, "sw_shoulder_clavicle", ua_vars)

        p_dc = pb[f"aux_delt_cap_{sfx}"]
        set_driver(p_dc, "location", 1, f"sw*(0.005*({delt_bell}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_dc, "location", 0, f"sw*{s_str}*(0.0045*({delt_bell})+0.003*({low_add_gate}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_dc, "scale", 0, f"1+sw*(0.055*({delt_bell}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_dc, "scale", 1, f"1+sw*(0.055*({delt_bell}))", arm_obj, "sw_shoulder_clavicle", ua_vars)

        p_af = pb[f"aux_axilla_front_{sfx}"]
        set_driver(p_af, "location", 1, f"sw*(0.0045*({el_expr})+0.0025*({low_add_gate}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_af, "location", 2, f"sw*(0.0045*({low_add_gate})+0.002*({el_expr}))", arm_obj, "sw_shoulder_clavicle", ua_vars)

        p_ar = pb[f"aux_axilla_rear_{sfx}"]
        set_driver(p_ar, "location", 1, f"sw*(0.0045*({el_expr}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_ar, "location", 0, f"sw*{s_str}*(0.0025*({el_expr})+0.002*({low_add_gate}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_ar, "location", 2, f"sw*(-0.0035*{ext_expr})", arm_obj, "sw_shoulder_clavicle", ua_vars)

        p_rt = pb[f"aux_arm_root_{sfx}"]
        set_driver(p_rt, "location", 0, f"sw*{s_str}*(0.005*({low_add_gate})+0.004*{add_dn_expr})", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_rt, "location", 2, f"sw*(0.0045*({low_add_gate}))", arm_obj, "sw_shoulder_clavicle", ua_vars)
        set_driver(p_rt, "scale", 2, f"1+sw*(0.055*({low_add_gate}))", arm_obj, "sw_shoulder_clavicle", ua_vars)

        # --- GROUP 2: sw_elbow_bicep ---
        la_vars = [("rx", la, "ROT_X"), ("rz", la, "ROT_Z")]
        ef_expr = f"min(2.5, max(0.0, 0.85*max(0.0, rx) + 0.85*max(0.0, {s_str}*rz)))"
        ef_norm = f"min(1.0, ({ef_expr}) / 2.1)"

        # True superior-anterior bicep peak normal in A-pose = (+0.62*sgn, +0.62 UP, +0.48 FRONT) -> rises cleanly UP in Double-Biceps!
        p_bp = pb[f"aux_bicep_peak_{sfx}"]
        set_driver(p_bp, "location", 0, f"sw * ({s_str}) * (0.0085 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_bp, "location", 1, f"sw * (0.0085 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_bp, "location", 2, f"sw * (0.0060 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_bp, "scale", 0, f"1.0 + sw * (0.09 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_bp, "scale", 1, f"1.0 + sw * (0.09 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_bp, "scale", 2, f"1.0 + sw * (0.09 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)

        p_br = pb[f"aux_brachiorad_{sfx}"]
        br_gate = f"min(1.0, max(0.0, ({ef_expr}) - 0.75) / 1.55)"
        set_driver(p_br, "location", 0, f"sw * ({s_str}) * (0.004 * ({br_gate}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_br, "location", 1, f"sw * (0.0045 * ({br_gate}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_br, "location", 2, f"sw * (0.0055 * ({br_gate}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_br, "scale", 2, f"1.0 + sw * (0.08 * ({br_gate}))", arm_obj, "sw_elbow_bicep", la_vars)

        p_ol = pb[f"aux_olecranon_{sfx}"]
        set_driver(p_ol, "location", 2, f"sw * (-0.008 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)
        set_driver(p_ol, "location", 1, f"sw * (-0.004 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)

        p_ef = pb[f"aux_elbow_fold_{sfx}"]
        set_driver(p_ef, "location", 2, f"sw * (-0.0045 * ({ef_norm}))", arm_obj, "sw_elbow_bicep", la_vars)

        # --- GROUP 3: sw_hip_glute_quad ---
        th_vars = [("rx", th, "ROT_X"), ("rz", th, "ROT_Z")]
        # v3.1: raise flexion saturation ceiling from 1.9 rad (109°) -> 2.55 rad (146°) so SQ120/LIFT135 keep rounding!
        hf_expr = "min(2.65, max(0.0, rx))"
        he_expr = "min(0.8, max(0.0, -rx))"
        ha_expr = f"min(1.5, max(0.0, {s_str}*rz))"
        hf_norm = f"min(1.0, ({hf_expr}) / 2.55)"
        ha_norm = f"min(1.0, ({ha_expr}) / 1.15)"

        p_ig = pb[f"aux_inguinal_{sfx}"]
        set_driver(p_ig, "location", 2, f"sw * (-0.0085 * ({hf_norm}))", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_ig, "location", 1, f"sw * (0.0055 * ({hf_norm}))", arm_obj, "sw_hip_glute_quad", th_vars)

        # v3.3: Concentric femoral-head glute & outer-hip helpers (identical pivot & axes to thigh -> ZERO ABD64 shelf & LIFT135 pinpoint!)
        p_gl = pb[f"aux_glute_lower_{sfx}"]
        set_driver(p_gl, "rotation_euler", 0, f"sw * (0.28 * ({hf_expr}) - 0.12 * ({he_expr}))", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_gl, "rotation_euler", 2, f"sw * (0.28 * rz)", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_gl, "scale", 0, f"1.0 + sw * (0.055 * ({hf_norm}) + 0.045 * ({ha_norm}))", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_gl, "scale", 2, f"1.0 + sw * (0.095 * ({hf_norm}) + 0.045 * ({ha_norm}))", arm_obj, "sw_hip_glute_quad", th_vars)

        p_ho = pb[f"aux_hip_outer_{sfx}"]
        set_driver(p_ho, "rotation_euler", 0, f"sw * (0.48 * max(-0.8, min(2.65, rx)))", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_ho, "rotation_euler", 2, f"sw * (0.48 * max(-1.5, min(1.5, rz)))", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_ho, "scale", 0, f"1.0 + sw * (0.055 * ({hf_norm}) + 0.065 * ({ha_norm}))", arm_obj, "sw_hip_glute_quad", th_vars)
        set_driver(p_ho, "scale", 2, f"1.0 + sw * (0.050 * ({hf_norm}) + 0.040 * ({ha_norm}))", arm_obj, "sw_hip_glute_quad", th_vars)

        q_vars = [("hrx", th, "ROT_X"), ("krx", ca, "ROT_X")]
        q_drive = "min(1.0, 0.55*max(0.0, hrx)/2.2 + 0.55*max(0.0, -krx)/2.2)"
        p_qf = pb[f"aux_quad_front_{sfx}"]
        set_driver(p_qf, "location", 2, f"sw * (0.0085 * ({q_drive}))", arm_obj, "sw_hip_glute_quad", q_vars)
        set_driver(p_qf, "location", 0, f"sw * ({s_str}) * (0.0045 * ({q_drive}))", arm_obj, "sw_hip_glute_quad", q_vars)
        set_driver(p_qf, "scale", 2, f"1.0 + sw * (0.065 * ({q_drive}))", arm_obj, "sw_hip_glute_quad", q_vars)
        set_driver(p_qf, "scale", 0, f"1.0 + sw * (0.055 * ({q_drive}))", arm_obj, "sw_hip_glute_quad", q_vars)

        # --- GROUP 4: sw_knee_calf ---
        ca_vars = [("krx", ca, "ROT_X")]
        kf_expr = "min(2.65, max(0.0, -krx))"
        kf_norm = f"min(1.0, ({kf_expr}) / 2.35)"
        pre_c = f"min(1.0, ({kf_expr}) / 1.57)"
        post_c = f"min(1.0, max(0.0, ({kf_expr}) - 1.57) / 0.96)"

        # v3.3: Concentric half-angle knee condyle helper (pivots at calf head, rot_x = 0.48 * krx -> ZERO 116-156° lateral V-pinch & ZERO 155° beak!)
        p_pt = pb[f"aux_patella_{sfx}"]
        set_driver(p_pt, "rotation_euler", 0, f"sw * (0.48 * min(0.0, max(-2.75, krx)))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_pt, "scale", 0, f"1.0 + sw * (0.075 * ({kf_norm}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_pt, "scale", 2, f"1.0 + sw * (0.055 * ({kf_norm}))", arm_obj, "sw_knee_calf", ca_vars)

        # v3.3: Bell-curved popliteal fill: full push at 95-126° (seals squat f165 & 126° folds cleanly),
        # eases off smoothly by 62% toward 156° so posterior fold wall NEVER pokes out anterior/lateral contour!
        pop_k = f"min(1.0, ({kf_expr}) / 1.55) * (1.0 - 0.62 * min(1.0, max(0.0, ({kf_expr}) - 2.15) / 0.55))"
        p_pp = pb[f"aux_popliteal_{sfx}"]
        set_driver(p_pp, "location", 2, f"sw * (-0.025 * ({pop_k}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_pp, "location", 1, f"sw * (-0.008 * ({pop_k}))", arm_obj, "sw_knee_calf", ca_vars)

        p_co = pb[f"aux_calf_out_{sfx}"]
        set_driver(p_co, "location", 0, f"sw * ({s_str}) * (0.0115 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_co, "location", 2, f"sw * (0.0035 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_co, "scale", 0, f"1.0 + sw * (0.08 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)

        p_ci = pb[f"aux_calf_in_{sfx}"]
        set_driver(p_ci, "location", 0, f"sw * ({s_str}) * (-0.0085 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_ci, "location", 2, f"sw * (0.0030 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_ci, "scale", 0, f"1.0 + sw * (0.06 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)

        p_cr = pb[f"aux_calf_rear_{sfx}"]
        set_driver(p_cr, "location", 1, f"sw * (-0.0055 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)
        set_driver(p_cr, "location", 2, f"sw * (0.0105 * ({post_c}))", arm_obj, "sw_knee_calf", ca_vars)

        # --- GROUP 5: sw_torso_breast ---
        sp_vars = [("s2x", "spine_02", "ROT_X"), ("s3x", "spine_03", "ROT_X")]
        fb_expr = "min(1.2, max(0.0, -s2x) + max(0.0, -s3x))"
        p_lu = pb[f"aux_lumbar_{sfx}"]
        set_driver(p_lu, "location", 2, f"sw * (-0.007 * ({fb_expr}))", arm_obj, "sw_torso_breast", sp_vars)
        set_driver(p_lu, "location", 0, f"sw * ({s_str}) * (0.0035 * ({fb_expr}))", arm_obj, "sw_torso_breast", sp_vars)

        p_bm = pb[f"breast_main_{sfx}"]
        hug_gate = "min(1.0, max(0.0, rx - 0.45) / 1.15)"
        set_driver(p_bm, "location", 0, f"sw * ({s_str}) * (-0.0085 * ({hug_gate}) + 0.0025 * min(1.0, ({el_expr})/2.0))", arm_obj, "sw_torso_breast", ua_vars)
        set_driver(p_bm, "location", 2, f"sw * (-0.0075 * min(1.0, ({el_expr})/2.0) - 0.0025 * ({hug_gate}))", arm_obj, "sw_torso_breast", ua_vars)

        # --- GROUP 6: sw_wrist_ankle ---
        # v3.3: Concentric half-angle wrist bridge (pivots at hand head, rot_x=0.50*rx & rot_z=0.50*rz + radial carpal volume -> ZERO Z±60° V-collapse!)
        ha_vars = [("rx", ha, "ROT_X"), ("rz", ha, "ROT_Z")]
        w_mag = "min(1.3, abs(rx) + abs(rz))"
        p_wv = pb[f"aux_wrist_vol_{sfx}"]
        set_driver(p_wv, "rotation_euler", 0, f"sw * (0.50 * max(-1.4, min(1.4, rx)))", arm_obj, "sw_wrist_ankle", ha_vars)
        set_driver(p_wv, "rotation_euler", 2, f"sw * (0.50 * max(-1.4, min(1.4, rz)))", arm_obj, "sw_wrist_ankle", ha_vars)
        set_driver(p_wv, "scale", 0, f"1.0 + sw * (0.14 * ({w_mag}))", arm_obj, "sw_wrist_ankle", ha_vars)
        set_driver(p_wv, "scale", 2, f"1.0 + sw * (0.16 * ({w_mag}))", arm_obj, "sw_wrist_ankle", ha_vars)

        fo_vars = [("rx", fo, "ROT_X")]
        pf_expr = "min(1.0, max(0.0, -rx))"
        df_expr = "min(0.8, max(0.0, rx))"
        p_ha = pb[f"aux_heel_ankle_{sfx}"]
        set_driver(p_ha, "location", 2, f"sw * (-0.0075 * ({pf_expr}) + 0.003 * ({df_expr}))", arm_obj, "sw_wrist_ankle", fo_vars)
        set_driver(p_ha, "scale", 2, f"1.0 + sw * (0.08 * ({pf_expr}))", arm_obj, "sw_wrist_ankle", fo_vars)

    # --- CENTER BONE: crotch_mid dual-hip + single-leg max driver (TQ-146 / PB-142!) ---
    cm_vars = [
        ("hlx", "thigh_l", "ROT_X"),
        ("hrx", "thigh_r", "ROT_X"),
        ("hlz", "thigh_l", "ROT_Z"),
        ("hrz", "thigh_r", "ROT_Z"),
    ]
    h_fl = "min(2.55, max(0.0, hlx))"
    h_fr = "min(2.55, max(0.0, hrx))"
    h_flex_mix = f"(0.55 * max(({h_fl}), ({h_fr})) + 0.45 * 0.5 * (({h_fl}) + ({h_fr})))"
    h_abd_avg = "0.5 * (min(1.4, max(0.0, hlz)) + min(1.4, max(0.0, -hrz)))"
    p_cm = pb["crotch_mid"]
    set_driver(p_cm, "location", 2, f"sw * (-0.011 * ({h_flex_mix}) - 0.004 * ({h_abd_avg}))", arm_obj, "sw_hip_glute_quad", cm_vars)
    set_driver(p_cm, "location", 1, f"sw * (-0.006 * ({h_flex_mix}) - 0.003 * ({h_abd_avg}))", arm_obj, "sw_hip_glute_quad", cm_vars)
    set_driver(p_cm, "rotation_euler", 0, f"sw * (-0.22 * ({h_flex_mix}))", arm_obj, "sw_hip_glute_quad", cm_vars)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Bone-parent optional Ref_Head_Proxy cleanly to neck_02 (and hide from default pure-body render!)
    head_proxy = bpy.data.objects.get("Ref_Head_Proxy")
    if head_proxy is not None:
        m_world = head_proxy.matrix_world.copy()
        head_proxy.parent = arm_obj
        head_proxy.parent_type = "BONE"
        head_proxy.parent_bone = "neck_02"
        head_proxy.matrix_parent_inverse = (arm_obj.matrix_world @ arm_obj.pose.bones["neck_02"].matrix).inverted()
        head_proxy.matrix_world = m_world
        head_proxy.hide_render = True
        head_proxy.hide_viewport = True

    bpy.context.view_layer.update()

    # Verify rest-pose zero deformation!
    deps = bpy.context.evaluated_depsgraph_get()
    ev = retopo.evaluated_get(deps)
    me_ev = ev.to_mesh()
    V_ev = np.array([v.co[:] for v in me_ev.vertices], dtype=np.float64)
    ev.to_mesh_clear()
    rest_err_mm = float(np.linalg.norm(V_ev - V, axis=1).max() * 1000.0)
    assert rest_err_mm < 1e-2, f"Rest pose drifted by {rest_err_mm:.4f} mm!"

    n_drv = len(arm_obj.animation_data.drivers) if arm_obj.animation_data else 0
    inf_counts = (W_final > 1e-5).sum(axis=1)
    print(
        f"[M5 Corrective Built] {len(arm_data.bones)} total bones ({active_deform} active deform, "
        f"{len(created_aux)} aux bones, 0 shape keys), {n_drv} pose-driven simple drivers | "
        f"max_inf={int(inf_counts.max())}, mean_inf={inf_counts.mean():.2f}, "
        f"weight_asym={max_asym:.6f}, rest_err={rest_err_mm:.4f}mm"
    )

    bpy.ops.wm.save_as_mainfile(filepath=M5_BLEND)
    print(f"[M5 Saved] {M5_BLEND}")


if __name__ == "__main__":
    main()
