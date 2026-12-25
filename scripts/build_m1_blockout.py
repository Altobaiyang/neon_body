"""Milestone 1 (v3): Refined @rikkecarine bodybuilding X-frame blockout (3 tiers).

Key anatomical fixes verified from v2 cold-read:
1. True v016 crotch z=0.915m remapped to 0.795m (0.473 H) -> eliminates high-pelvis gap under glutes.
2. Tall, full, smooth round glute dome seamlessly blending into curved hamstrings (zero triangular shelf/beak!).
3. True athletic X-frame: tight-but-realistic 14.2% H waist, broader ribcage/V-taper lats/rounded delts,
   muscular sculpted biceps/triceps, sweeping-but-realistic outer quads with full natural inner thighs.
4. Per-leg local radial scaling for ankles (~11.8% H) & sleek high-set calves (zero diamond bulbs).
5. Flat taut athletic abdomen and firm high athletic chest matching side-profile reference.
"""

import json
import math
import os
import sys
from collections import deque
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

import measure_body as mb
import qa_render as qr


V016_BLEND = "/home/antigravity/work_refs/v016/unpacked/主角_全身_v016/主角_全身_v016_自由摆姿.blend"
H_TARGET = 1.680


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss(x, mu, sigma):
    return np.exp(-0.5 * ((x - mu) / (sigma + 1e-12)) ** 2)


def asym_gauss(x, mu, sig_lo, sig_hi):
    s = np.where(x < mu, sig_lo, sig_hi)
    return np.exp(-0.5 * ((x - mu) / (s + 1e-12)) ** 2)


def build_pchip(xs, ys):
    xs = np.asarray(xs, dtype=np.float64)
    ys = np.asarray(ys, dtype=np.float64)
    h = np.diff(xs)
    delta = np.diff(ys) / h
    m = np.zeros_like(xs)
    m[0] = delta[0]
    m[-1] = delta[-1]
    for i in range(1, len(xs) - 1):
        if delta[i - 1] * delta[i] <= 0:
            m[i] = 0.0
        else:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])

    def fn(x):
        x = np.asarray(x, dtype=np.float64)
        idx = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
        t = np.clip((x - xs[idx]) / h[idx], 0.0, 1.0)
        t2 = t * t
        t3 = t2 * t
        return (
            (2 * t3 - 3 * t2 + 1) * ys[idx]
            + (t3 - 2 * t2 + t) * h[idx] * m[idx]
            + (-2 * t3 + 3 * t2) * ys[idx + 1]
            + (t3 - t2) * h[idx] * m[idx + 1]
        )

    return fn


def build_adjacency(n_v, faces):
    adj = [set() for _ in range(n_v)]
    for f in faces:
        k = len(f)
        for i in range(k):
            u, v = f[i], f[(i + 1) % k]
            adj[u].add(v)
            adj[v].add(u)
    return [sorted(s) for s in adj]


def smooth_scalar_on_mesh(vals, adj, iters=6, alpha=0.5, pin_mask=None):
    w = vals.copy()
    for _ in range(iters):
        nxt = w.copy()
        for i, nb in enumerate(adj):
            if nb and (pin_mask is None or not pin_mask[i]):
                nxt[i] = (1.0 - alpha) * w[i] + alpha * float(w[nb].mean())
        w = nxt
    return w


def extract_clean_body_from_v016():
    """Extract pure body mesh from v016, cut cleanly at 20-edge LOOP_neck, build exact topological masks."""
    bpy.ops.wm.open_mainfile(filepath=V016_BLEND)
    bpy.context.view_layer.update()
    src = bpy.data.objects["主角 · 头身"]
    S = float(src.matrix_world.to_scale()[0])
    src_mesh = src.data
    V_raw = np.array([v.co[:] for v in src_mesh.vertices], dtype=np.float64) * S
    polys = [list(p.vertices) for p in src_mesh.polygons]

    vg_names = [vg.name for vg in src.vertex_groups]
    breast_ids = {i for i, nm in enumerate(vg_names) if nm.startswith("breast_")}
    w_breast_full = np.zeros(len(V_raw), dtype=np.float64)
    for v in src_mesh.vertices:
        w_breast_full[v.index] = min(1.0, sum(g.weight for g in v.groups if g.group in breast_ids))

    bm = bmesh.new()
    for p in V_raw:
        bm.verts.new(p)
    bm.verts.ensure_lookup_table()
    for poly in polys:
        bm.faces.new([bm.verts[i] for i in poly])
    bm.verts.index_update()
    bm.edges.index_update()
    bm.faces.index_update()
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    candidates = []
    for e in bm.edges:
        v0, v1 = e.verts
        z_avg = 0.5 * (v0.co.z + v1.co.z)
        if 1.425 <= z_avg <= 1.460 and abs(v0.co.x) < 0.025 and abs(v1.co.x) < 0.025 and abs(v0.co.x - v1.co.x) > 1e-4:
            path = [e]
            seen = {e.index}
            for side in (0, 1):
                cur_e, cur_v = e, e.verts[side]
                while len(cur_v.link_edges) == 4:
                    sf = set(cur_e.link_faces)
                    cands = [ne for ne in cur_v.link_edges if not (set(ne.link_faces) & sf)]
                    if len(cands) != 1 or cands[0].index in seen:
                        break
                    ne = cands[0]
                    seen.add(ne.index)
                    path.append(ne)
                    cur_v = ne.other_vert(cur_v)
                    cur_e = ne
            vs = list({v for pe in path for v in pe.verts})
            closed = all(sum(1 for pe in path if v in pe.verts) == 2 for v in vs)
            if closed and len(path) == 20 and max(abs(v.co.x) for v in vs) < 0.05:
                candidates.append((float(np.mean([v.co.z for v in vs])), set(v.index for v in vs)))
    assert candidates, "Failed to find 20-edge closed neck loop!"
    candidates.sort(key=lambda t: t[0])
    neck_loop_verts = candidates[-1][1]

    start_v = min(bm.verts, key=lambda v: v.co.z)
    body_verts = {start_v.index}
    q = [start_v]
    while q:
        cur = q.pop()
        if cur.index in neck_loop_verts:
            continue
        for e in cur.link_edges:
            ov = e.other_vert(cur)
            if ov.index not in body_verts:
                body_verts.add(ov.index)
                q.append(ov)

    kept_faces = [[v.index for v in f.verts] for f in bm.faces if all(v.index in body_verts for v in f.verts)]
    bm.free()

    used = sorted({vi for f in kept_faces for vi in f})
    o2n = {o: n for n, o in enumerate(used)}
    V_body = V_raw[used].copy()
    F_body = [[o2n[vi] for vi in f] for f in kept_faces]
    neck_ring = [o2n[vi] for vi in neck_loop_verts if vi in o2n]
    w_breast = w_breast_full[used].copy()

    kd = KDTree(len(V_body))
    for i, p in enumerate(V_body):
        kd.insert(Vector(p), i)
    kd.balance()
    mirror_idx = np.zeros(len(V_body), dtype=np.int32)
    for i, p in enumerate(V_body):
        _, idx, _ = kd.find(Vector((-p[0], p[1], p[2])))
        mirror_idx[i] = idx

    adj = build_adjacency(len(V_body), F_body)
    sh0 = np.array([0.1012, 0.0395, 1.3597])
    el0 = np.array([0.2093, 0.0462, 1.1561])
    wr0 = np.array([0.3184, 0.0194, 0.9786])
    u_arm0 = (el0 - sh0) / np.linalg.norm(el0 - sh0)

    arm_core = np.zeros(len(V_body), dtype=bool)
    dq = deque()
    for i, p in enumerate(V_body):
        if abs(p[0]) > 0.30 and p[2] > 0.72:
            arm_core[i] = True
            dq.append(i)
    while dq:
        u = dq.popleft()
        for nb in adj[u]:
            if arm_core[nb]:
                continue
            p = V_body[nb]
            rel = np.array([abs(p[0]), p[1], p[2]]) - sh0
            s_proj = float(rel @ u_arm0)
            in_arm = (abs(p[0]) >= 0.130 and p[2] > 0.72) or (s_proj > 0.030 and abs(p[0]) >= 0.115 and p[2] > 1.24)
            if in_arm:
                arm_core[nb] = True
                dq.append(nb)

    s_arm0 = np.full(len(V_body), -1.0, dtype=np.float64)
    for i in range(len(V_body)):
        if arm_core[i]:
            p = V_body[i]
            rel = np.array([abs(p[0]), p[1], p[2]]) - sh0
            s_arm0[i] = float(rel @ u_arm0)

    m_arm = np.where(arm_core, smoothstep(0.005, 0.075, s_arm0), 0.0)
    pin_arm = (arm_core & (s_arm0 > 0.085)) | (~arm_core & ((np.abs(V_body[:, 0]) < 0.095) | (V_body[:, 2] < 1.15)))
    m_arm = smooth_scalar_on_mesh(m_arm, adj, iters=10, alpha=0.5, pin_mask=pin_arm)
    m_arm = 0.5 * (m_arm + m_arm[mirror_idx])

    L_ua0 = float(np.linalg.norm(el0 - sh0))
    L_fa0 = float(np.linalg.norm(wr0 - el0))
    m_hand = np.where(arm_core, smoothstep(L_ua0 + L_fa0 - 0.025, L_ua0 + L_fa0 + 0.005, s_arm0), 0.0)
    m_hand = 0.5 * (m_hand + m_hand[mirror_idx])

    m_foot = smoothstep(0.092, 0.062, V_body[:, 2]) * (1.0 - m_arm)
    m_foot = 0.5 * (m_foot + m_foot[mirror_idx])
    w_breast = 0.5 * (w_breast + w_breast[mirror_idx])

    masks = {
        "arm": m_arm,
        "arm_core": arm_core.astype(np.float64),
        "hand": m_hand,
        "foot": m_foot,
        "breast": w_breast,
    }
    return V_body, F_body, adj, masks, neck_ring, mirror_idx


def enforce_symmetry(V, mirror_idx):
    Vs = V.copy()
    Vm = V[mirror_idx]
    Vs[:, 0] = 0.5 * (V[:, 0] - Vm[:, 0])
    Vs[:, 1] = 0.5 * (V[:, 1] + Vm[:, 1])
    Vs[:, 2] = 0.5 * (V[:, 2] + Vm[:, 2])
    mid = (mirror_idx == np.arange(len(V)))
    Vs[mid, 0] = 0.0
    return Vs


def compute_leg_centerline(V, m_body, z_lo=0.06, z_hi=0.84):
    z_samp = np.linspace(z_lo, z_hi, 40)
    cx_s, cy_s = [], []
    for zs in z_samp:
        sel = (V[:, 0] > 0.004) & (np.abs(V[:, 2] - zs) < 0.022) & (m_body > 0.5)
        if np.any(sel):
            cx_s.append(float(V[sel, 0].mean()))
            cy_s.append(float(V[sel, 1].mean()))
        else:
            cx_s.append(0.080)
            cy_s.append(0.020)
    cx_s = np.array(cx_s)
    cy_s = np.array(cy_s)
    for _ in range(3):
        cx_s = np.convolve(np.pad(cx_s, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        cy_s = np.convolve(np.pad(cy_s, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    return z_samp, cx_s, cy_s


def reshape_to_rikkecarine(V0, F, adj, masks, neck_ring, mirror_idx, tier="standard"):
    """v3 refined anatomical reshaping matching all 50 rikkecarine reference photos."""
    cfg = {
        "slim":     {"sh": 0.94, "arm": 0.90, "torso": 0.95, "waist": 0.97, "hip": 0.94, "quad": 0.90, "glute": 0.92},
        "standard": {"sh": 1.00, "arm": 1.00, "torso": 1.00, "waist": 1.00, "hip": 1.00, "quad": 1.00, "glute": 1.00},
        "pro":      {"sh": 1.06, "arm": 1.10, "torso": 1.05, "waist": 1.00, "hip": 1.06, "quad": 1.09, "glute": 1.07},
    }[tier]

    V = V0.copy()
    m_arm = masks["arm"]
    m_hand = masks["hand"]
    m_foot = masks["foot"]
    m_breast = masks["breast"]
    m_body = 1.0 - m_arm

    sh0 = np.array([0.1012, 0.0395, 1.3597])
    el0 = np.array([0.2093, 0.0462, 1.1561])
    wr0 = np.array([0.3184, 0.0194, 0.9786])
    L_ua0 = float(np.linalg.norm(el0 - sh0))
    L_fa0 = float(np.linalg.norm(wr0 - el0))
    u_arm0 = (el0 - sh0) / L_ua0

    # ------------------------------------------------------------------
    # STEP 1: True Anatomical Vertical Proportion Remap (H = 1.680 m, ~7.25 heads)
    # Fix from v2: true v016 crotch is z = 0.916m (NOT 0.865m!), glute peak is 0.960m!
    # Map cleanly -> crotch 0.798m (0.475 H), glute peak 0.855m (0.509 H), waist 1.058m (0.630 H)
    # ------------------------------------------------------------------
    z_src = [0.0000, 0.0780, 0.2800, 0.5550, 0.7400, 0.9160, 0.9700, 1.1350, 1.2750, 1.3600, 1.4080, 1.4570]
    z_dst = [0.0000, 0.0800, 0.2650, 0.4750, 0.6400, 0.7960, 0.8680, 1.0580, 1.2320, 1.3740, 1.4180, 1.4720]
    z_map = build_pchip(z_src, z_dst)

    dz_sh = float(z_map(sh0[2]) - sh0[2])
    V[:, 2] = m_body * z_map(V[:, 2]) + m_arm * (V[:, 2] + dz_sh)

    # Feet: natural length/width for H=1.68m (keep flat on z=0)
    V[:, 0] *= (1.0 + 0.05 * m_foot)
    V[:, 1] = 0.02 + (V[:, 1] - 0.02) * (1.0 + 0.04 * m_foot)

    # ------------------------------------------------------------------
    # STEP 2 (v2.1): True Athletic @rikkecarine X-Frame Width Field
    # Sweet-spot calibrated from v1 (too pinched: 237mm / 158mm) & v2-draft1 (too boxy: 285mm / 233mm):
    # - Waist min W ~ 258-265 mm (15.4-15.8% H, WHR ~ 0.62-0.64 — sculpted athletic obliques, zero wasp kink!)
    # - Lower ribcage (z=1.14-1.20) smoothly widening into broad lats & shoulders (no notch under breasts!)
    # - Hip peak W ~ 414-418 mm (24.6-24.9% H)
    # ------------------------------------------------------------------
    z_w_pts = [0.00, 0.475, 0.72, 0.80, 0.875, 0.96, 1.065, 1.145, 1.24, 1.355, 1.415, 1.48]
    sx_pts = [
        1.00,                  # feet/ankles/calves scaled locally around leg_cx in Step 4
        1.03,                  # anatomical knee condyle width
        1.08 * cfg["quad"],    # mid-thigh keeps natural inner thigh closure
        1.24 * cfg["hip"],     # smooth lower-hip / trochanter curve (restores round athletic width ~396mm)
        1.325 * cfg["hip"],    # smooth rounded athletic hip peak (~23.6% H, ~396mm, WHR ~0.65)
        1.31 * cfg["waist"],   # v3.2: gradual iliac crest curve (eliminates boxy upper-hip shelf!)
        1.65 * cfg["waist"],   # sweet-spot athletic waist (~15.5% H, ~258mm — strong core, clear X-taper!)
        1.48 * cfg["torso"],   # solid lower ribcage (smooth transition into lats, no sharp step!)
        1.35 * cfg["torso"],   # chest / broad athletic back
        1.24 * cfg["sh"],      # shoulder girdle / clavicles
        1.25,                  # neck base
        1.26,                  # neck top
    ]
    sx_map = build_pchip(z_w_pts, sx_pts)
    sx_body = sx_map(V[:, 2])

    sh_scale_x = float(sx_map(1.374))
    sh_dx = sh0[0] * (sh_scale_x - 1.0)
    sh_pivot_new = np.array([sh0[0] + sh_dx, sh0[1], sh0[2] + dz_sh])

    sign_x = np.where(V[:, 0] >= 0.0, 1.0, -1.0)
    V[:, 0] = m_body * (V[:, 0] * sx_body) + m_arm * (V[:, 0] + sign_x * sh_dx)

    # Clean rotational arm abduction (+9.5 deg outward -> ~39 deg A-pose) & realistic arm proportions
    abduct = math.radians(9.5)
    c_ab, s_ab = math.cos(abduct), math.sin(abduct)
    ua_len_s = 1.15
    fa_len_s = 1.08
    hand_s = 1.04

    V_posed = V.copy()
    for side in (1.0, -1.0):
        idx = np.where((V[:, 0] * side > 0.0) & (m_arm > 1e-4))[0]
        p = V[idx].copy()
        p[:, 0] *= side
        rel = p - sh_pivot_new
        s_a = rel @ u_arm0
        perp = rel - np.outer(s_a, u_arm0)

        s_knots = [-0.10, 0.00, L_ua0, L_ua0 + L_fa0, L_ua0 + L_fa0 + 0.22]
        s_outs = [
            -0.10,
            0.00,
            L_ua0 * ua_len_s,
            L_ua0 * ua_len_s + L_fa0 * fa_len_s,
            L_ua0 * ua_len_s + L_fa0 * fa_len_s + 0.22 * hand_s,
        ]
        s_stretch = build_pchip(s_knots, s_outs)(s_a)
        hw = m_hand[idx]
        perp_s = perp * (1.0 + (hand_s - 1.0) * hw[:, None])
        rel_s = np.outer(s_stretch, u_arm0) + perp_s

        ang = abduct * m_arm[idx]
        ca, sa = np.cos(ang), np.sin(ang)
        rx = ca * rel_s[:, 0] - sa * rel_s[:, 2]
        rz = sa * rel_s[:, 0] + ca * rel_s[:, 2]
        p_out = sh_pivot_new + np.stack([rx, rel_s[:, 1], rz], axis=1)
        p_out[:, 0] *= side
        V_posed[idx] = p_out

    V = enforce_symmetry(V_posed, mirror_idx)

    u_arm = np.array([c_ab * u_arm0[0] - s_ab * u_arm0[2], u_arm0[1], s_ab * u_arm0[0] + c_ab * u_arm0[2]])
    u_arm /= np.linalg.norm(u_arm)
    L_ua = L_ua0 * ua_len_s
    L_fa = L_fa0 * fa_len_s

    # ------------------------------------------------------------------
    # STEP 3 (v2.1): True 3D Athletic Core Depth + Graceful Feminine Lumbar S-Curve!
    # Target side profile:
    # - Waist AP depth D ~ 194-200 mm (11.5-11.9% H, D/W ~ 0.74-0.76 — NOT paper thin 158mm, NOT boxy 237mm!)
    # - Graceful lumbar back y_max ~ +88..+94 mm (smooth S-curve between thoracic +122mm & glute +182mm!)
    # - Taut, slightly convex anterior athletic abdomen y_min ~ -106mm (never pushed concave!)
    # ------------------------------------------------------------------
    x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy()
    ax = np.abs(x)
    sx = np.where(x >= 0.0, 1.0, -1.0)

    # 3a. Natural athletic spinal S-curve (gentle +5mm lift over hollow anime lumbar — keeps real S-curve!)
    y_posture = (
        +0.005 * gauss(z, 1.065, 0.115)   # removes anime pinch while keeping unmistakable feminine lordosis!
        +0.005 * gauss(z, 1.285, 0.095)   # upper thoracic balance
        +0.002 * gauss(z, 0.855, 0.100)   # neutral pelvis
    )
    V[:, 1] += y_posture * (1.0 - m_foot) * (1.0 - 0.65 * m_arm)

    x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy()
    ax = np.abs(x)

    # 3b. Torso AP-depth scale (solid athletic oval core: D ~ 196mm at waist, ~215mm at lower ribs!)
    z_d_pts = [0.00, 0.475, 0.78, 0.88, 0.97, 1.065, 1.15, 1.24, 1.374, 1.48]
    sy_pts = [
        1.00,
        1.05,
        1.13,
        1.17,
        1.27 * cfg["waist"],   # smooth iliac/lower-ab thickness
        1.45 * cfg["waist"],   # solid athletic waist AP depth (~195mm, D/W ~ 0.75!)
        1.34 * cfg["torso"],   # solid lower ribcage (~212mm)
        1.22 * cfg["torso"],   # athletic chest/upper-back depth
        1.17 * cfg["sh"],
        1.18,
    ]
    sy_body = build_pchip(z_d_pts, sy_pts)(z)
    torso_m = m_body * smoothstep(0.65, 0.82, z)
    y_core_ctr = -0.014 * gauss(z, 1.065, 0.12) + 0.012
    V[:, 1] = y_core_ctr + (V[:, 1] - y_core_ctr) * (1.0 + (sy_body - 1.0) * torso_m)

    # Smooth oval cross-section fullness at obliques & lumbar erectors (no flat side-pinch or paper back!)
    f_oblique_fill = gauss(z, 1.055, 0.085) * smoothstep(0.055, 0.115, ax) * m_body
    V[:, 0] += sx * (0.005 * cfg["waist"] * f_oblique_fill)
    f_lumbar_erect_base = gauss(z, 1.065, 0.095) * smoothstep(0.00, 0.05, V[:, 1]) * m_body
    V[:, 1] += 0.008 * cfg["waist"] * f_lumbar_erect_base

    # Taut smooth athletic anterior abdomen (slightly rounded, ZERO inward cave-in)
    f_ab_taut = smoothstep(-0.04, -0.095, V[:, 1]) * gauss(z, 1.02, 0.100) * smoothstep(0.13, 0.03, ax) * m_body
    V[:, 1] += 0.003 * f_ab_taut

    # 3c. Broad V-Taper Latissimus Dorsi (sweeping smoothly down from axilla toward waist — continuous curve!)
    f_lat_z = asym_gauss(z, 1.245, 0.118, 0.078) * smoothstep(1.01, 1.11, z) * m_body
    f_lat_side = smoothstep(0.055, 0.128, ax) * smoothstep(-0.025, 0.038, y)
    V[:, 0] += sx * (0.024 * cfg["sh"] * f_lat_z * f_lat_side)
    V[:, 1] += 0.015 * cfg["torso"] * f_lat_z * smoothstep(0.025, 0.085, ax) * smoothstep(0.005, 0.060, y)

    # 3d. Upper Back Trapezius & Scapular Relief
    f_trap = gauss(z, 1.385, 0.038) * smoothstep(0.005, 0.055, y) * gauss(ax, 0.082, 0.046) * m_body
    V[:, 2] += 0.006 * cfg["sh"] * f_trap
    V[:, 1] += 0.010 * cfg["sh"] * f_trap

    # 3e. Bare Back Central Spinal Furrow & Erector Spinae pillars
    f_back = smoothstep(0.88, 0.97, z) * smoothstep(1.38, 1.30, z) * smoothstep(0.028, 0.070, V[:, 1]) * m_body
    V[:, 1] -= 0.008 * gauss(ax, 0.0, 0.016) * f_back
    V[:, 1] += 0.010 * gauss(ax, 0.044, 0.026) * f_back

    # 3f. Firm High Athletic Chest
    f_upec = gauss(z, 1.312, 0.040) * smoothstep(0.00, -0.06, y) * smoothstep(0.16, 0.04, ax) * m_body
    V[:, 1] -= 0.010 * cfg["torso"] * f_upec
    f_br = m_breast * m_body
    V[:, 2] += 0.008 * f_br
    V[:, 1] += 0.005 * f_br * smoothstep(1.22, 1.15, z)

    # ------------------------------------------------------------------
    # STEP 4 (v2.1): High Round Glutes + Anatomically Grounded Knee & Gastrocnemius S-Curve!
    # Target posterior leg profile Y_max:
    #   hamstring (0.66): +116mm -> lower ham (0.56): +106mm -> gentle popliteal dip (0.475): +96mm
    #   -> upper gastroc (0.41): +103mm -> rounded gastroc peak (0.335): +110mm -> Achilles (0.14): +82mm!
    # Target front/back leg silhouette:
    #   knee (0.475) W ~ 108mm (X_max ~ 112mm) smoothly flowing into lateral calf (0.36, X_max ~ 113mm)
    #   and slightly lower fuller medial gastroc (0.325) -> sleek ankle (W ~ 58mm)!
    # ------------------------------------------------------------------
    x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy()
    ax = np.abs(x)
    sx = np.where(x >= 0.0, 1.0, -1.0)

    # 4a. TALL, FULL, SILKY-ROUND GLUTEUS MAXIMUS + MEDIUS (v3: smooth rounded dome, ZERO square corner!)
    f_post = smoothstep(-0.010, 0.075, y) * m_body
    f_gmax_z = asym_gauss(z, 0.842, 0.088, 0.125) * smoothstep(0.67, 0.76, z) * smoothstep(1.06, 0.94, z)
    f_gcheek = smoothstep(0.006, 0.052, ax) * smoothstep(0.215, 0.095, ax)
    V[:, 1] += 0.042 * cfg["glute"] * f_gmax_z * f_post * f_gcheek

    # Broad, wrap-around glute medius / iliac sweep (v3: eliminates sharp upper-outer shelf & 3/4 corner!)
    f_gmed = gauss(z, 0.895, 0.085) * smoothstep(0.055, 0.155, ax) * smoothstep(-0.055, 0.065, y) * m_body
    V[:, 0] += sx * (0.005 * cfg["glute"] * f_gmed)
    V[:, 1] += 0.006 * cfg["glute"] * f_gmed * smoothstep(-0.010, 0.070, y)

    # Smooth anterior pelvic dome fill (v3.2: fills Z=810-835 anterior groin dip so belly->pelvis->thigh flows seamlessly!)
    f_ant_pelvis = (
        gauss(z, 0.822, 0.078)
        * smoothstep(0.69, 0.77, z)
        * smoothstep(0.98, 0.89, z)
        * smoothstep(0.165, 0.020, ax)
        * smoothstep(-0.005, -0.060, y)
        * m_body
    )
    V[:, 1] -= 0.028 * f_ant_pelvis

    # Natural central gluteal cleft & clean gluteal fold at z=0.760
    f_cleft = gauss(ax, 0.0, 0.013) * gauss(z, 0.842, 0.072) * smoothstep(0.04, 0.09, y) * m_body
    V[:, 1] -= 0.015 * cfg["glute"] * f_cleft
    f_gfold = gauss(z, 0.760, 0.022) * smoothstep(0.04, 0.09, y) * smoothstep(0.02, 0.07, ax) * smoothstep(0.18, 0.12, ax) * m_body
    V[:, 1] -= 0.006 * cfg["glute"] * f_gfold

    # 4b. Subtle Sagittal Leg Axis Alignment (gentle forward shin alignment without pushing knee back!)
    # Only bring the backward-swept shin gently forward (-8mm) so tibia sits cleanly under patella,
    # keeping natural slight popliteal contour at z=0.475 (NO swollen knee back, NO 43mm bite!)
    leg_sag_shift = (
        +0.004 * gauss(z, 0.485, 0.070)   # tiny plumb-line centering of knee
        -0.008 * gauss(z, 0.285, 0.100)   # gentle forward alignment of tibia under patella
    ) * (1.0 - m_foot) * smoothstep(0.07, 0.16, z) * smoothstep(0.72, 0.58, z) * m_body
    V[:, 1] += leg_sag_shift

    # Per-Leg Local Coordinate Anatomical Shaping
    z_samp, cx_s, cy_s = compute_leg_centerline(V, m_body, z_lo=0.06, z_hi=0.84)
    leg_cx = np.interp(z, z_samp, cx_s)
    leg_cy = np.interp(z, z_samp, cy_s)

    dx_out = np.abs(V[:, 0]) - leg_cx
    dy_front = -(V[:, 1] - leg_cy)

    # (0) REALISTIC ATHLETIC ANKLE (~11.8% H) & CRISP ANATOMICAL KNEE CONDYLES (NO pinch, NO bulge!)
    ank_scale = 1.0 + 0.24 * gauss(z, 0.115, 0.068) * (1.0 - m_foot) * m_body
    knee_x_scale = 1.0 + 0.16 * gauss(z, 0.474, 0.060) * m_body
    knee_y_scale = 1.0 + 0.08 * gauss(z, 0.474, 0.060) * m_body
    V[:, 0] = sx * (leg_cx + dx_out * (ank_scale * knee_x_scale))
    V[:, 1] = leg_cy - dy_front * (ank_scale * knee_y_scale)

    dx_out = np.abs(V[:, 0]) - leg_cx
    dy_front = -(V[:, 1] - leg_cy)

    # (1) SIGNATURE SWEEPING VASTUS LATERALIS (v3.2: sleek continuous hip->quad arc, ZERO lower-outer bulge!)
    f_vlat_z = asym_gauss(z, 0.680, 0.130, 0.105) * smoothstep(0.44, 0.54, z) * smoothstep(0.88, 0.75, z) * m_body
    f_vlat_dir = smoothstep(-0.025, 0.035, dx_out) * smoothstep(-0.055, 0.015, dy_front)
    V[:, 0] += sx * (0.012 * cfg["quad"] * f_vlat_z * f_vlat_dir)
    V[:, 1] -= 0.001 * cfg["quad"] * f_vlat_z * f_vlat_dir

    # (2) ATHLETIC ANTERIOR RECTUS FEMORIS (v3.2: natural -10mm sweep so front thigh flows seamlessly from groin!)
    f_rf_z = asym_gauss(z, 0.655, 0.130, 0.115) * smoothstep(0.45, 0.53, z) * smoothstep(0.86, 0.74, z) * m_body
    f_rf_dir = smoothstep(-0.015, 0.030, dy_front) * gauss(dx_out, 0.005, 0.058)
    V[:, 1] -= 0.010 * cfg["quad"] * f_rf_z * f_rf_dir

    # (3) TEARDROP VMO (inner quad above knee)
    f_vmo_z = gauss(z, 0.556, 0.052) * m_body
    f_vmo_dir = smoothstep(0.015, -0.024, dx_out) * smoothstep(-0.015, 0.026, dy_front)
    V[:, 0] -= sx * (0.015 * cfg["quad"] * f_vmo_z * f_vmo_dir)
    V[:, 1] -= 0.015 * cfg["quad"] * f_vmo_z * f_vmo_dir

    # (4) FULL NATURAL UPPER-INNER THIGH / ADDUCTORS
    f_add_z = asym_gauss(z, 0.715, 0.108, 0.065) * smoothstep(0.48, 0.59, z) * smoothstep(0.84, 0.77, z) * m_body
    f_add_dir = smoothstep(0.018, -0.020, dx_out)
    safe_med = np.maximum(0.0, np.abs(V[:, 0]) - 0.003)
    V[:, 0] -= sx * np.minimum(0.024 * cfg["quad"] * f_add_z * f_add_dir, 0.78 * safe_med)

    # (5) CONTINUOUS POSTERIOR HAMSTRINGS (+118mm) -> GENTLE POPLITEAL (+96mm) -> GRACEFUL GASTROCNEMIUS (+107mm)!
    # Keep hamstring full down through z=0.55..0.68 so posterior thigh flows organically into the knee tendons
    f_ham_z = asym_gauss(z, 0.655, 0.145, 0.105) * smoothstep(0.45, 0.55, z) * smoothstep(0.84, 0.76, z) * m_body
    f_ham_dir = smoothstep(0.015, -0.032, dy_front)
    V[:, 1] += 0.034 * cfg["quad"] * f_ham_z * f_ham_dir

    # Subtle popliteal tendon support (+4mm) — bridges hamstring tendons into gastrocnemius origins smoothly
    f_pop_bridge = gauss(z, 0.485, 0.055) * smoothstep(0.010, -0.025, dy_front) * m_body
    V[:, 1] += 0.004 * f_pop_bridge

    # (6) SCULPTED ATHLETIC GASTROCNEMIUS & SOLEUS (peaks gracefully at z=0.325, NEVER jutting past hamstring!)
    # Tame v016's abrupt upper-calf rearward shelf at z=0.39-0.43 so back-of-knee transitions smoothly!
    f_upper_calf_tame = gauss(z, 0.405, 0.048) * smoothstep(0.005, -0.030, dy_front) * m_body
    V[:, 1] -= 0.011 * f_upper_calf_tame
    # Rounded gastrocnemius belly centered at z=0.320 -> long graceful soleus/Achilles taper to z=0.14
    f_calf_post = asym_gauss(z, 0.315, 0.095, 0.068) * smoothstep(0.11, 0.20, z) * smoothstep(0.44, 0.36, z) * m_body
    V[:, 1] += 0.011 * cfg["quad"] * f_calf_post * smoothstep(0.015, -0.025, dy_front)
    # Anterior tibial tuberosity / shin fullness just below patella (eliminates concave front-shin step at z=0.40!)
    f_shin_front = gauss(z, 0.395, 0.068) * smoothstep(-0.010, 0.022, dy_front) * m_body
    V[:, 1] -= 0.012 * f_shin_front
    # Lateral calf stays sleek & slightly higher (z=0.360) — zero mushroom knob wider than knee!
    f_calf_lat = gauss(z, 0.365, 0.078) * smoothstep(0.18, 0.27, z) * smoothstep(0.48, 0.41, z) * m_body
    V[:, 0] -= sx * (0.006 * f_calf_lat * smoothstep(0.005, 0.040, dx_out))
    # Medial gastrocnemius slightly lower (z=0.320) with clean feminine athletic sweep
    f_calf_med = asym_gauss(z, 0.320, 0.084, 0.064) * smoothstep(0.15, 0.24, z) * smoothstep(0.45, 0.38, z) * m_body
    V[:, 0] -= sx * (0.005 * cfg["quad"] * f_calf_med * smoothstep(0.010, -0.028, dx_out))

    # ------------------------------------------------------------------
    # STEP 4c (v3.2): Anatomical Polar-Elliptical Hip & Upper-Thigh Cross-Section Rounding!
    # Eliminates boxy superellipse corners AND blunt Z=800 lateral diamond tip while preserving exact
    # waist (z>=1.03 untouched), mid-thigh/knee (z<=0.64 untouched), full glute dome, and ~396mm athletic hip width!
    # ------------------------------------------------------------------
    # Gentle softening at Z=800 so widest hip peaks organically at Z=850-875 without narrowing overall width
    f_z800_soft = gauss(z, 0.802, 0.036) * smoothstep(0.165, 0.205, np.abs(V[:, 0])) * m_body
    V[:, 0] -= sx * (0.002 * f_z800_soft)

    z_now = V[:, 2]
    ax_now = np.abs(V[:, 0])
    z_env = np.linspace(0.72, 1.04, 33)
    rx_e, yf_e, yb_e = [], [], []
    for ze in z_env:
        sel_e = (np.abs(z_now - ze) < 0.016) & (m_body > 0.5) & (ax_now < 0.255)
        if np.any(sel_e):
            rx_e.append(float(ax_now[sel_e].max()))
            yf_e.append(float(V[sel_e, 1].min()))
            yb_e.append(float(V[sel_e, 1].max()))
        else:
            rx_e.append(0.195)
            yf_e.append(-0.09)
            yb_e.append(0.16)
    rx_e = np.array(rx_e)
    yf_e = np.array(yf_e)
    yb_e = np.array(yb_e)
    for _ in range(4):
        rx_e = np.convolve(np.pad(rx_e, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        yf_e = np.convolve(np.pad(yf_e, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        yb_e = np.convolve(np.pad(yb_e, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")

    rx_v = np.interp(z_now, z_env, rx_e)
    yf_v = np.interp(z_now, z_env, yf_e)
    yb_v = np.interp(z_now, z_env, yb_e)
    ymid_v = 0.5 * (yf_v + yb_v)
    ry_v = np.maximum(0.05, 0.5 * (yb_v - yf_v))

    # Normalized elliptical radius: <= 1.0 inside smooth oval (incl. cleft/crotch/cardinals), > 1.0 ONLY at boxy corners!
    u_x = ax_now / (rx_v + 1e-9)
    u_y = (V[:, 1] - ymid_v) / (ry_v + 1e-9)
    r_ell = np.sqrt(u_x * u_x + u_y * u_y)

    # Smooth target envelope: front-to-side (u_y < 0) smoothly rounded to 0.992; back-to-side (u_y > 0) lush 1.012
    back_w = smoothstep(-0.25, 0.25, u_y)
    r_target = 0.992 * (1.0 - back_w) + 1.012 * back_w

    w_hip_round = m_body * smoothstep(0.73, 0.82, z_now) * smoothstep(1.035, 0.955, z_now)
    excess = np.maximum(0.0, r_ell - r_target)
    blend_dir = 0.95 * (1.0 - back_w) + 0.88 * back_w
    r_new = r_ell - (w_hip_round * blend_dir) * excess
    rad_scale = np.where(r_ell > 1e-6, r_new / (r_ell + 1e-12), 1.0)
    V[:, 0] = V[:, 0] * rad_scale
    V[:, 1] = ymid_v + (V[:, 1] - ymid_v) * rad_scale

    # Gentle local Taubin fairing strictly within hip transition band (z=0.72..1.00) to polish normal continuity
    V = enforce_symmetry(V, mirror_idx)
    hip_fair_m = m_body * smoothstep(0.70, 0.80, V[:, 2]) * smoothstep(1.03, 0.95, V[:, 2])
    # Protect gluteal cleft & crotch crease from being smoothed out
    hip_fair_m *= (1.0 - smoothstep(0.045, 0.015, np.abs(V[:, 0])) * smoothstep(0.04, 0.10, V[:, 1]))
    hip_fair_m *= (1.0 - smoothstep(0.055, 0.020, np.abs(V[:, 0])) * smoothstep(0.83, 0.78, V[:, 2]))
    for _ in range(3):
        avg1 = np.array([V[nb].mean(axis=0) if nb else V[i] for i, nb in enumerate(adj)])
        V = V + (0.30 * hip_fair_m)[:, None] * (avg1 - V)
        avg2 = np.array([V[nb].mean(axis=0) if nb else V[i] for i, nb in enumerate(adj)])
        V = V - (0.31 * hip_fair_m)[:, None] * (avg2 - V)
    V = enforce_symmetry(V, mirror_idx)

    # ------------------------------------------------------------------
    # STEP 5: Sculpted Bodybuilding Shoulders & Arms
    # ------------------------------------------------------------------
    n_ant = np.array([0.0, -1.0, 0.0])
    n_lat = np.cross(n_ant, u_arm)
    if n_lat[0] < 0:
        n_lat = -n_lat
    n_lat /= np.linalg.norm(n_lat)
    n_ant = np.cross(u_arm, n_lat)
    if n_ant[1] > 0:
        n_ant = -n_ant
    n_ant /= np.linalg.norm(n_ant)

    V_abs = V.copy()
    V_abs[:, 0] = np.abs(V[:, 0])
    rel_a = V_abs - sh_pivot_new
    s_a = rel_a @ u_arm
    c_lat = rel_a @ n_lat
    c_ant = rel_a @ n_ant
    r_vec = rel_a - np.outer(s_a, u_arm)
    r_hat = r_vec / (np.linalg.norm(r_vec, axis=1, keepdims=True) + 1e-8)

    arm_sc = m_arm * (1.0 - smoothstep(0.10, 0.55, m_hand))

    # 5a. ROUNDED SPHERICAL 3-HEAD DELTOID CAP
    delt_ctr = sh_pivot_new + 0.044 * u_arm + 0.018 * n_lat
    d_delt = np.linalg.norm(V_abs - delt_ctr, axis=1)
    m_delt_zone = smoothstep(0.125, 0.165, V_abs[:, 0]) * smoothstep(1.22, 1.30, V[:, 2]) * smoothstep(1.43, 1.37, V[:, 2])
    f_delt = gauss(d_delt, 0.0, 0.074) * np.maximum(arm_sc * smoothstep(0.16, 0.07, s_a), m_delt_zone)
    delt_dir = (V_abs - sh_pivot_new)
    delt_dir /= (np.linalg.norm(delt_dir, axis=1, keepdims=True) + 1e-8)
    delt_dir[:, 2] *= 0.30
    disp_delt = delt_dir * (0.026 * cfg["sh"] * f_delt)[:, None]

    # 5b. SCULPTED BODYBUILDING UPPER ARM
    f_ua = gauss(s_a, 0.145, 0.082) * smoothstep(0.01, 0.07, s_a) * smoothstep(L_ua + 0.045, L_ua - 0.02, s_a) * arm_sc
    girth_ua = 0.0170 * cfg["arm"] * f_ua
    bicep_pk = 0.0088 * cfg["arm"] * f_ua * smoothstep(-0.005, 0.028, c_ant) * gauss(c_lat, 0.0, 0.040)
    tricep_pk = -0.0110 * cfg["arm"] * f_ua * smoothstep(0.005, -0.028, c_ant)
    lat_head = 0.0068 * cfg["arm"] * f_ua * smoothstep(-0.005, 0.028, c_lat)
    disp_ua = (
        r_hat * girth_ua[:, None]
        + np.outer(bicep_pk + tricep_pk, n_ant)
        + np.outer(lat_head, n_lat)
    )

    # 5c. ATHLETIC FOREARM (brachioradialis fullness tapering cleanly into trim wrists)
    f_fa = asym_gauss(s_a, L_ua + 0.062, 0.050, 0.105) * smoothstep(L_ua - 0.03, L_ua + 0.02, s_a) * smoothstep(L_ua + L_fa, L_ua + L_fa - 0.045, s_a) * arm_sc
    girth_fa = 0.0112 * cfg["arm"] * f_fa
    brachiorad = 0.0058 * cfg["arm"] * f_fa * smoothstep(-0.01, 0.025, c_lat)
    disp_fa = r_hat * girth_fa[:, None] + np.outer(brachiorad, n_lat)

    disp_arm = disp_delt + disp_ua + disp_fa
    V[:, 0] += sx * disp_arm[:, 0]
    V[:, 1] += disp_arm[:, 1]
    V[:, 2] += disp_arm[:, 2]

    # ------------------------------------------------------------------
    # STEP 6: Volume-Preserving Taubin Fairing + Exact Symmetry + Flat Grounding
    # ------------------------------------------------------------------
    V = enforce_symmetry(V, mirror_idx)
    protect = np.clip(m_hand + m_foot + smoothstep(1.445, 1.462, V[:, 2]), 0.0, 1.0)
    fair_w = (1.0 - protect) * 0.48
    for _ in range(4):
        avg1 = np.array([V[nb].mean(axis=0) if nb else V[i] for i, nb in enumerate(adj)])
        V = V + 0.35 * fair_w[:, None] * (avg1 - V)
        avg2 = np.array([V[nb].mean(axis=0) if nb else V[i] for i, nb in enumerate(adj)])
        V = V - 0.36 * fair_w[:, None] * (avg2 - V)

    V = enforce_symmetry(V, mirror_idx)
    V[:, 2] -= float(V[:, 2].min())
    return V


def create_mesh_object(name, V, F, neck_ring=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    if neck_ring:
        vg = obj.vertex_groups.new(name="LOOP_neck")
        vg.add(neck_ring, 1.0, "REPLACE")
    return obj


def create_head_proxy(neck_V, H_target=1.680):
    nc = neck_V.mean(axis=0)
    head_h = 0.232
    cz = H_target - 0.5 * head_h
    cy = float(nc[1]) - 0.012
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
    for v in bm.verts:
        taper = 1.0 - 0.24 * max(0.0, -v.co.z)
        v.co.x = v.co.x * 0.074 * taper
        v.co.y = v.co.y * 0.094 * (1.0 - 0.14 * max(0.0, -v.co.z)) + cy
        v.co.z = v.co.z * (0.5 * head_h) + cz
    me = bpy.data.meshes.new("Ref_Head_Proxy")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Ref_Head_Proxy", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def main():
    V0, F, adj, masks, neck_ring, mirror_idx = extract_clean_body_from_v016()

    bpy.ops.wm.read_factory_settings(use_empty=True)

    reports = {}
    objs = {}
    for tier, name in [("slim", "Body_Slim"), ("standard", "Body_Standard"), ("pro", "Body_Pro")]:
        Vt = reshape_to_rikkecarine(V0, F, adj, masks, neck_ring, mirror_idx, tier=tier)
        obj = create_mesh_object(name, Vt, F, neck_ring=neck_ring)
        objs[tier] = obj
        rep = mb.measure_body(obj, H_ref=H_TARGET)
        reports[tier] = rep
        mb.print_report(rep)

    std_V = np.array([v.co[:] for v in objs["standard"].data.vertices])
    create_head_proxy(std_V[neck_ring], H_target=H_TARGET)

    work_dir = os.path.join(REPO_DIR, "work")
    qa_dir = os.path.join(REPO_DIR, "qa", "m1")
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(qa_dir, exist_ok=True)

    blend_path = os.path.join(work_dir, "m1_rikkecarine_blockout.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    with open(os.path.join(qa_dir, "proportions_m1.json"), "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2, ensure_ascii=False)

    qr.render_views(
        ["Body_Standard", "Ref_Head_Proxy"], qa_dir, mode="clay",
        res_x=440, res_y=640, samples=18, sheet_name="sheet_standard_clay.png", grid_shape=(2, 4),
    )
    qr.render_views(
        ["Body_Standard", "Ref_Head_Proxy"], qa_dir, mode="silhouette",
        res_x=440, res_y=640, samples=8, sheet_name="sheet_standard_silhouette.png", grid_shape=(2, 4),
    )
    qr.render_views(
        ["Body_Standard"], qa_dir, mode="wire",
        res_x=440, res_y=640, samples=14, sheet_name="sheet_standard_wire.png", grid_shape=(2, 4),
    )

    tier_tiles = []
    for vname in ["front", "left", "back"]:
        for tier_nm in ["Body_Slim", "Body_Standard", "Body_Pro"]:
            tdir = os.path.join(qa_dir, "tiers_tmp", f"{tier_nm}_{vname}")
            paths, _ = qr.render_views(
                [tier_nm, "Ref_Head_Proxy"], tdir, mode="clay",
                views=[vname], res_x=380, res_y=580, samples=16,
            )
            tier_tiles.append(paths[0])
    qr.stitch_grid(tier_tiles, 3, 3, os.path.join(qa_dir, "sheet_3tier_compare.png"), bg=(0.08, 0.09, 0.11, 1.0))
    print(f"[M1 v3 DONE] Saved {blend_path} and QA renders in {qa_dir}")


if __name__ == "__main__":
    main()
