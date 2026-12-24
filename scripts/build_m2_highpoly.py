"""Milestone 2: Watertight 204k-quad Anatomical High-Poly Sculpt (`Target_Body_HighPoly`).

Methodology (absorbing Video 08 coarse-to-fine, cross-section normal checks & clean hand/foot preservation):
1. Load locked M1 `Body_Standard` (read-only) and subdivide with Catmull-Clark Level 2
   -> 204,160 pure quads (~3mm resolution on torso/limbs, <1mm on fine hands/feet, 0 fused digits,
   0 non-manifold edges, single clean 80-edge neck opening).
2. Apply 16 anatomically-grounded surface-normal muscle & landmark sculpt passes along real
   3D origin-to-insertion polyline capsules matching @rikkecarine's 50 reference tiles:
   - Clavicles, suprasternal notch & SCM neck lines
   - 3-head Deltoid separation, deltopectoral groove & deltoid-arm V-insertion
   - Biceps brachii peak, brachialis, triceps horseshoe (lateral+long heads), forearm brachioradialis
   - Bare back: trapezius diamond, scapular spine/infraspinatus/teres major, wide sweeping lats,
     erector spinae pillars, central spinal furrow, sacral dimples (Dimples of Venus)
   - Smooth feminine athletic abdomen: soft linea alba/semilunaris, obliques, costal arch, navel recess
   - Upper pectorals & clean natural inframammary arc
   - ASIS/inguinal crease, glute medius/maximus, subtle trochanteric dimple, crisp gluteal fold
   - Quads separation: rectus femoris, sweeping vastus lateralis + IT-band transition, VMO teardrop,
     sartorius diagonal groove, sculpted patella + patellar tendon + popliteal fossa
   - Hamstring posterior split, high-set gastrocnemius heads, tibial crest, Achilles tendon & malleoli
3. Perform Video 08 8-slice cross-section normal-direction check (0 inverted normals, 0 non-manifold,
   0.000mm bilateral symmetry), save `work/m2_rikkecarine_highpoly.blend`, and render 8-view full body
   + 4 high-resolution anatomical close-up tiles for cold-read QA.
"""

import json
import math
import os
import sys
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


M1_BLEND = os.path.join(REPO_DIR, "work", "m1_rikkecarine_blockout.blend")
H_TARGET = 1.680


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss(x, mu, sigma):
    return np.exp(-0.5 * ((x - mu) / (sigma + 1e-12)) ** 2)


def polyline_capsule_profile(P, pts, radius, t_weights=None):
    """Vectorized smooth distance & parametric t along a 3D polyline in +X mirrored half-space.

    P: (N, 3) array with P[:, 0] = |x|
    pts: list of (x, y, z) waypoints in +X half-space
    radius: scalar or per-segment width controlling lateral falloff
    t_weights: optional callable f(t in [0,1]) modulating amplitude from origin to insertion
    Returns: (N,) smooth profile in [0, 1]
    """
    pts = np.asarray(pts, dtype=np.float64)
    n_seg = len(pts) - 1
    seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    total_len = cum[-1] + 1e-12

    best_d2 = np.full(len(P), 1e9, dtype=np.float64)
    best_t = np.zeros(len(P), dtype=np.float64)

    for i in range(n_seg):
        a = pts[i]
        b = pts[i + 1]
        ab = b - a
        ab2 = float(np.dot(ab, ab)) + 1e-12
        ap = P - a
        u = np.clip((ap @ ab) / ab2, 0.0, 1.0)
        closest = a + np.outer(u, ab)
        d2 = np.sum((P - closest) ** 2, axis=1)
        better = d2 < best_d2
        best_d2 = np.where(better, d2, best_d2)
        t_global = (cum[i] + u * seg_lens[i]) / total_len
        best_t = np.where(better, t_global, best_t)

    # Smooth Gaussian falloff around capsule centerline
    r = radius(best_t) if callable(radius) else radius
    prof = np.exp(-0.5 * best_d2 / (r * r + 1e-12))
    if t_weights is not None:
        prof = prof * t_weights(best_t)
    return prof


def compute_vertex_normals(V, F):
    """Area-weighted smooth vertex normals for quad/poly mesh."""
    F_arr = np.asarray(F, dtype=np.int32)
    v0 = V[F_arr[:, 0]]
    v1 = V[F_arr[:, 1]]
    v2 = V[F_arr[:, 2]]
    v3 = V[F_arr[:, 3]]
    fn = np.cross(v2 - v0, v3 - v1)  # quad Newell normal (magnitude = 2*area)
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, F_arr[:, k], fn)
    lens = np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    return N / lens


def build_highpoly_and_sculpt():
    bpy.ops.wm.open_mainfile(filepath=M1_BLEND)
    src = bpy.data.objects["Body_Standard"]

    # Duplicate Body_Standard cleanly into Target_Body_HighPoly and remove other blockout tiers
    hp_mesh = src.data.copy()
    hp_obj = bpy.data.objects.new("Target_Body_HighPoly", hp_mesh)
    bpy.context.scene.collection.objects.link(hp_obj)

    for nm in ["Body_Slim", "Body_Standard", "Body_Pro"]:
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    # Apply Catmull-Clark Subdivision Level 2 (12,760 -> 204,160 pure quads, preserves clean hands/feet & neck!)
    subd = hp_obj.modifiers.new("Subd2", "SUBSURF")
    subd.levels = 2
    subd.render_levels = 2
    subd.uv_smooth = "PRESERVE_CORNERS"
    subd.boundary_smooth = "PRESERVE_CORNERS"

    bpy.context.view_layer.objects.active = hp_obj
    bpy.ops.object.modifier_apply(modifier=subd.name)

    me = hp_obj.data
    V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    F = [list(p.vertices) for p in me.polygons]
    print(f"[M2 Subd2] High-poly mesh: {len(V)} verts, {len(F)} quads")

    # Build exact bilateral mirror map (fast via KDTree)
    kd = KDTree(len(V))
    for i, p in enumerate(V):
        kd.insert(Vector(p), i)
    kd.balance()
    mirror_idx = np.zeros(len(V), dtype=np.int32)
    for i, p in enumerate(V):
        _, idx, _ = kd.find(Vector((-p[0], p[1], p[2])))
        mirror_idx[i] = idx

    # Symmetrize baseline before sculpting
    def enforce_sym(arr):
        m = arr[mirror_idx]
        out = arr.copy()
        out[:, 0] = 0.5 * (arr[:, 0] - m[:, 0])
        out[:, 1] = 0.5 * (arr[:, 1] + m[:, 1])
        out[:, 2] = 0.5 * (arr[:, 2] + m[:, 2])
        mid = (mirror_idx == np.arange(len(arr)))
        out[mid, 0] = 0.0
        return out

    V = enforce_sym(V)
    N = compute_vertex_normals(V, F)

    # Work in mirrored +X half-space for symmetric bilateral muscle definitions
    P = V.copy()
    P[:, 0] = np.abs(V[:, 0])
    # Mirrored normal in +X half-space
    N_abs = N.copy()
    N_abs[:, 0] = np.where(V[:, 0] >= 0.0, N[:, 0], -N[:, 0])

    # Protect hands, feet, and neck opening from torso/limb sculpt spillover
    # Determine actual arm geometry from the high-poly mesh
    # Shoulder ~ (0.125, 0.04, 1.374), elbow ~ (0.28, 0.04, 1.16), wrist ~ (0.42, 0.01, 0.99)
    prot_foot = smoothstep(0.088, 0.055, P[:, 2])
    prot_hand = smoothstep(0.395, 0.430, P[:, 0]) * smoothstep(0.75, 0.90, P[:, 2])
    prot_neck = smoothstep(1.452, 1.468, P[:, 2])
    sculpt_allow = np.clip(1.0 - np.maximum(np.maximum(prot_foot, prot_hand), prot_neck), 0.0, 1.0)

    # Accumulate smooth normal-direction displacement `dn` (in meters, positive = outward muscle, negative = groove)
    dn = np.zeros(len(V), dtype=np.float64)

    # Helper to gate sculpting to specific facing normal (e.g. front: N_y < 0, back: N_y > 0, outer: N_x > 0)
    def front_face(lo=-0.10, hi=-0.45):
        return smoothstep(lo, hi, N_abs[:, 1])

    def back_face(lo=0.10, hi=0.45):
        return smoothstep(lo, hi, N_abs[:, 1])

    def outer_face(lo=0.05, hi=0.45):
        return smoothstep(lo, hi, N_abs[:, 0])

    def inner_face(lo=-0.05, hi=-0.45):
        return smoothstep(lo, hi, N_abs[:, 0])

    # ==================================================================
    # 1. CLAVICLES, SUPRASTERNAL NOTCH & STERNOCLEIDOMASTOID (NECK)
    # ==================================================================
    # Clavicle ridge sweeping gracefully from sternoclavicular joint out to acromion
    clav_pts = [[0.018, -0.056, 1.372], [0.068, -0.048, 1.380], [0.122, -0.024, 1.388], [0.165, 0.016, 1.394]]
    clav_p = polyline_capsule_profile(P, clav_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * np.clip(t, 0, 1)) ** 0.55)
    dn += 0.0038 * clav_p * smoothstep(0.25, -0.25, N_abs[:, 1])

    # Supraclavicular fossa (delicate hollow just above collarbone)
    supclav_pts = [[0.032, -0.042, 1.392], [0.080, -0.032, 1.398], [0.124, -0.008, 1.404]]
    dn -= 0.0030 * polyline_capsule_profile(P, supclav_pts, radius=0.012, t_weights=lambda t: np.sin(np.pi * t)) * smoothstep(0.20, -0.30, N_abs[:, 1])

    # Suprasternal notch (between inner ends of clavicles)
    dn -= 0.0042 * gauss(np.linalg.norm(P - np.array([0.0, -0.058, 1.376]), axis=1), 0.0, 0.014) * front_face(0.0, -0.35)

    # Subtle Sternocleidomastoid (SCM) V-tendons on anterior-lateral neck
    scm_pts = [[0.010, -0.052, 1.382], [0.026, -0.035, 1.425], [0.038, -0.002, 1.460]]
    dn += 0.0018 * polyline_capsule_profile(P, scm_pts, radius=0.009, t_weights=lambda t: np.sin(np.pi * t)) * smoothstep(0.30, -0.20, N_abs[:, 1])

    # ==================================================================
    # 2. 3-HEAD DELTOID CAP, DELTOPECTORAL GROOVE & ARM MUSCLE SEPARATION
    #    (Signature @rikkecarine sculpted shoulders & arms — image.png R1C3/R1C4!)
    # ==================================================================
    # Lateral deltoid dome sweeping from acromion down to deltoid tuberosity
    delt_lat = [[0.168, 0.028, 1.382], [0.205, 0.032, 1.335], [0.236, 0.038, 1.275]]
    dn += 0.0055 * polyline_capsule_profile(P, delt_lat, radius=0.032, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * outer_face(-0.10, 0.35)

    # Anterior deltoid head
    delt_ant = [[0.145, -0.020, 1.372], [0.184, -0.016, 1.326], [0.222, 0.010, 1.272]]
    dn += 0.0045 * polyline_capsule_profile(P, delt_ant, radius=0.025, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * front_face(0.10, -0.35)

    # Posterior deltoid head (clearly carved in bathroom back-flex photo image.png R1C4!)
    delt_post = [[0.155, 0.072, 1.368], [0.194, 0.074, 1.325], [0.228, 0.062, 1.272]]
    dn += 0.0052 * polyline_capsule_profile(P, delt_post, radius=0.026, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * back_face(-0.05, 0.35)

    # Deltopectoral groove (crisp separation between anterior delt & upper pec!)
    dp_grv = [[0.130, -0.044, 1.362], [0.152, -0.042, 1.318], [0.168, -0.028, 1.280]]
    dn -= 0.0032 * polyline_capsule_profile(P, dp_grv, radius=0.011, t_weights=lambda t: np.sin(np.pi * t)) * front_face(0.05, -0.40)

    # Subtle deltoid V-insertion groove into lateral upper arm (biceps/triceps tie-in!)
    delt_v_front = [[0.192, -0.012, 1.300], [0.228, 0.018, 1.258]]
    delt_v_back = [[0.195, 0.072, 1.300], [0.232, 0.054, 1.258]]
    dn -= 0.0024 * polyline_capsule_profile(P, delt_v_front, radius=0.010, t_weights=lambda t: np.sin(np.pi * t)) * smoothstep(0.2, -0.2, N_abs[:, 1])
    dn -= 0.0028 * polyline_capsule_profile(P, delt_v_back, radius=0.011, t_weights=lambda t: np.sin(np.pi * t)) * smoothstep(-0.2, 0.2, N_abs[:, 1])

    # Biceps brachii belly (anterior upper arm)
    bicep_pts = [[0.205, -0.008, 1.270], [0.242, -0.004, 1.215], [0.278, 0.008, 1.162]]
    dn += 0.0052 * polyline_capsule_profile(P, bicep_pts, radius=0.024, t_weights=lambda t: np.sin(np.pi * t) ** 0.75) * front_face(0.10, -0.35)

    # Lateral biceps-triceps sulcus (gives athletic arm separation!)
    arm_sulcus = [[0.228, 0.028, 1.258], [0.262, 0.032, 1.205], [0.292, 0.034, 1.158]]
    dn -= 0.0024 * polyline_capsule_profile(P, arm_sulcus, radius=0.009, t_weights=lambda t: np.sin(np.pi * t)) * outer_face(0.0, 0.45)

    # Triceps lateral head & long head horseshoe (posterior-outer & posterior-inner upper arm)
    tri_lat = [[0.228, 0.058, 1.275], [0.266, 0.064, 1.220], [0.296, 0.062, 1.165]]
    tri_long = [[0.196, 0.066, 1.280], [0.232, 0.072, 1.225], [0.272, 0.068, 1.170]]
    dn += 0.0052 * polyline_capsule_profile(P, tri_lat, radius=0.022, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * back_face(-0.10, 0.35)
    dn += 0.0048 * polyline_capsule_profile(P, tri_long, radius=0.024, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * back_face(0.0, 0.45)

    # Forearm brachioradialis crest (sweeps smoothly from outer elbow down upper forearm)
    brach_pts = [[0.285, 0.026, 1.175], [0.326, 0.018, 1.120], [0.368, 0.008, 1.062]]
    dn += 0.0036 * polyline_capsule_profile(P, brach_pts, radius=0.018, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * outer_face(-0.10, 0.35)

    # ==================================================================
    # 3. BARE BACK MUSCULATURE (Signature V-Taper Lats, Traps, Scapulae, Spine, Dimples)
    #    (Matching image.png R1C4 & image_3.png R2C2/R2C3!)
    # ==================================================================
    # Upper-to-lower Trapezius diamond
    trap_up = [[0.032, 0.058, 1.402], [0.085, 0.064, 1.384], [0.138, 0.062, 1.368]]
    trap_mid = [[0.022, 0.076, 1.345], [0.054, 0.082, 1.300], [0.022, 0.074, 1.210]]
    dn += 0.0042 * polyline_capsule_profile(P, trap_up, radius=0.024, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * back_face(-0.15, 0.30)
    dn += 0.0040 * polyline_capsule_profile(P, trap_mid, radius=0.028, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * back_face(0.10, 0.50)

    # Scapular spine ridge + Infraspinatus & Teres Major fullness (athletic sculpted upper back!)
    scap_sp = [[0.058, 0.088, 1.325], [0.108, 0.088, 1.338], [0.148, 0.078, 1.352]]
    dn += 0.0032 * polyline_capsule_profile(P, scap_sp, radius=0.015, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * back_face(0.15, 0.50)

    infra_pts = [[0.068, 0.090, 1.300], [0.116, 0.086, 1.280], [0.150, 0.068, 1.265]]
    dn += 0.0048 * polyline_capsule_profile(P, infra_pts, radius=0.030, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * back_face(0.10, 0.45)

    # Sweeping Latissimus Dorsi wing (broad lateral-back flare tapering sharply to waist!)
    lat_pts = [[0.148, 0.055, 1.265], [0.132, 0.065, 1.195], [0.096, 0.062, 1.115], [0.062, 0.058, 1.045]]
    dn += 0.0062 * polyline_capsule_profile(P, lat_pts, radius=0.038, t_weights=lambda t: np.sin(np.pi * np.clip(t, 0, 1)) ** 0.6) * smoothstep(-0.20, 0.35, N_abs[:, 1])

    # Crisp central spinal furrow + raised Erector Spinae pillars (lumbar-thoracic back)
    spine_pts = [[0.0, 0.078, 1.345], [0.0, 0.084, 1.240], [0.0, 0.058, 1.080], [0.0, 0.066, 0.960]]
    dn -= 0.0055 * polyline_capsule_profile(P, spine_pts, radius=0.015, t_weights=lambda t: np.sin(np.pi * t) ** 0.45) * back_face(0.25, 0.65)

    erect_pts = [[0.034, 0.084, 1.270], [0.036, 0.072, 1.160], [0.034, 0.056, 1.050], [0.032, 0.072, 0.965]]
    dn += 0.0048 * polyline_capsule_profile(P, erect_pts, radius=0.022, t_weights=lambda t: np.sin(np.pi * t) ** 0.5) * back_face(0.20, 0.60)

    # Authentic Dimples of Venus (sacral dimples at posterior iliac spine)
    dn -= 0.0036 * gauss(np.linalg.norm(P - np.array([0.042, 0.088, 0.945]), axis=1), 0.0, 0.014) * back_face(0.20, 0.60)

    # ==================================================================
    # 4. ATHLETIC CHEST & SMOOTH FEMININE MIDSECTION (image.png R1C5!)
    # ==================================================================
    # Upper pectoralis major sweep toward anterior axilla
    pec_pts = [[0.025, -0.078, 1.318], [0.082, -0.082, 1.314], [0.135, -0.052, 1.305]]
    dn += 0.0036 * polyline_capsule_profile(P, pec_pts, radius=0.024, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * front_face(0.0, -0.45)

    # Subtle lower costal rib arch below breasts
    rib_pts = [[0.018, -0.095, 1.158], [0.062, -0.092, 1.148], [0.105, -0.068, 1.125]]
    dn += 0.0022 * polyline_capsule_profile(P, rib_pts, radius=0.016, t_weights=lambda t: np.sin(np.pi * t)) * front_face(0.05, -0.40)

    # Soft feminine athletic rectus abdominis (vertical columns framed by soft linea alba & semilunaris!)
    # Kept smooth and healthy-feminine per image.png R1C5 (NOT harsh dry male six-pack bricks!)
    ab_col = [[0.028, -0.096, 1.135], [0.027, -0.094, 1.055], [0.022, -0.096, 0.960]]
    dn += 0.0032 * polyline_capsule_profile(P, ab_col, radius=0.022, t_weights=lambda t: np.sin(np.pi * t) ** 0.55) * front_face(0.0, -0.45)

    # Soft linea alba (center vertical line above navel)
    alba_pts = [[0.0, -0.096, 1.145], [0.0, -0.094, 1.028]]
    dn -= 0.0028 * polyline_capsule_profile(P, alba_pts, radius=0.009, t_weights=lambda t: np.sin(np.pi * t) ** 0.5) * front_face(-0.10, -0.55)

    # Soft linea semilunaris (signature athletic female "11-lines" framing outer edge of abs!)
    semi_pts = [[0.062, -0.088, 1.130], [0.058, -0.085, 1.050], [0.056, -0.086, 0.965]]
    dn -= 0.0030 * polyline_capsule_profile(P, semi_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * front_face(0.05, -0.45)

    # External oblique athletic flank curve
    obl_pts = [[0.102, -0.048, 1.080], [0.112, -0.036, 1.015], [0.125, -0.028, 0.955]]
    dn += 0.0032 * polyline_capsule_profile(P, obl_pts, radius=0.024, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * smoothstep(-0.20, 0.35, N_abs[:, 0])

    # Realistic smooth navel recess (vertical almond indentation at z ~ 1.008)
    navel_d = np.sqrt(((P[:, 0]) / 0.0085) ** 2 + ((P[:, 2] - 1.008) / 0.0115) ** 2 + ((P[:, 1] + 0.092) / 0.035) ** 2)
    dn -= 0.0068 * np.exp(-0.5 * navel_d ** 2) * front_face(-0.20, -0.65)

    # ==================================================================
    # 5. PELVIS, GLUTES & SIGNATURE QUADRICEPS / HAMSTRINGS / KNEES / CALVES
    #    (Matching image.png R1C5/R2C1 & image_2.png R1C2/R1C3/R1C4!)
    # ==================================================================
    # Subtle ASIS (anterior iliac crest landmark) & gentle inguinal line
    dn += 0.0026 * gauss(np.linalg.norm(P - np.array([0.118, -0.072, 0.935]), axis=1), 0.0, 0.020) * front_face(0.0, -0.45)
    ing_pts = [[0.116, -0.072, 0.922], [0.072, -0.086, 0.858], [0.032, -0.082, 0.808]]
    dn -= 0.0024 * polyline_capsule_profile(P, ing_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * t)) * front_face(0.0, -0.45)

    # Subtle authentic lateral trochanteric dimple (keeps athletic glute-to-hip look natural!)
    dn -= 0.0032 * gauss(np.linalg.norm(P - np.array([0.206, 0.048, 0.865]), axis=1), 0.0, 0.028) * outer_face(0.25, 0.70)

    # Crisp clean gluteal fold tuck wrapping smoothly under glute cheek (z ~ 0.762)
    gfold_pts = [[0.032, 0.118, 0.764], [0.088, 0.125, 0.758], [0.145, 0.112, 0.768]]
    dn -= 0.0052 * polyline_capsule_profile(P, gfold_pts, radius=0.014, t_weights=lambda t: np.sin(np.pi * t) ** 0.65) * back_face(0.20, 0.60)

    # RECTUS FEMORIS (proud central anterior quad ridge!)
    rf_pts = [[0.105, -0.076, 0.795], [0.102, -0.098, 0.675], [0.092, -0.078, 0.545]]
    dn += 0.0068 * polyline_capsule_profile(P, rf_pts, radius=0.032, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * front_face(0.05, -0.45)

    # VASTUS LATERALIS (sweeping outer quad belly + gentle sulcus separating from rectus femoris!)
    vl_pts = [[0.175, -0.012, 0.760], [0.184, -0.024, 0.665], [0.154, -0.028, 0.555]]
    dn += 0.0065 * polyline_capsule_profile(P, vl_pts, radius=0.038, t_weights=lambda t: np.sin(np.pi * t) ** 0.65) * outer_face(0.0, 0.45)

    # Subtle groove between Rectus Femoris and Vastus Lateralis (catches dramatic quad separation light!)
    rf_vl_grv = [[0.140, -0.068, 0.745], [0.142, -0.082, 0.655], [0.125, -0.065, 0.560]]
    dn -= 0.0028 * polyline_capsule_profile(P, rf_vl_grv, radius=0.011, t_weights=lambda t: np.sin(np.pi * t)) * front_face(0.10, -0.35)

    # VMO — VASTUS MEDIALIS OBLIQUE (unmistakable teardrop above inner knee!)
    vmo_pts = [[0.066, -0.062, 0.615], [0.056, -0.068, 0.562], [0.064, -0.064, 0.522]]
    dn += 0.0068 * polyline_capsule_profile(P, vmo_pts, radius=0.025, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * smoothstep(0.15, -0.35, N_abs[:, 1])

    # Subtle Sartorius diagonal line separating anterior quads from medial adductors
    sart_pts = [[0.105, -0.080, 0.815], [0.060, -0.052, 0.700], [0.038, -0.012, 0.565]]
    dn -= 0.0025 * polyline_capsule_profile(P, sart_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * t)) * smoothstep(0.25, -0.25, N_abs[:, 1])

    # Sculpted Patella (kneecap) + Patellar Tendon + Popliteal Fossa (back-of-knee hollow)
    dn += 0.0042 * gauss(np.linalg.norm(P - np.array([0.084, -0.048, 0.484]), axis=1), 0.0, 0.020) * front_face(0.0, -0.50)
    ptend_pts = [[0.084, -0.045, 0.468], [0.081, -0.038, 0.425]]
    dn += 0.0026 * polyline_capsule_profile(P, ptend_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * t) ** 0.5) * front_face(0.0, -0.50)
    # Subtle peripatellar hollows (makes knee look crisp & athletic, NOT puffy!)
    dn -= 0.0022 * gauss(np.linalg.norm(P - np.array([0.112, -0.036, 0.472]), axis=1), 0.0, 0.014) * front_face(0.20, -0.30)
    dn -= 0.0022 * gauss(np.linalg.norm(P - np.array([0.056, -0.038, 0.472]), axis=1), 0.0, 0.014) * front_face(0.20, -0.30)
    # Popliteal fossa (clean hollow behind knee)
    dn -= 0.0046 * gauss(np.linalg.norm(P - np.array([0.082, 0.072, 0.478]), axis=1), 0.0, 0.022) * back_face(0.20, 0.65)

    # Hamstrings posterior separation approaching knee pit (biceps femoris outer + semitendinosus inner)
    ham_out = [[0.122, 0.106, 0.720], [0.116, 0.102, 0.600], [0.110, 0.078, 0.492]]
    ham_in = [[0.068, 0.102, 0.720], [0.064, 0.098, 0.600], [0.056, 0.076, 0.492]]
    dn += 0.0042 * polyline_capsule_profile(P, ham_out, radius=0.026, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * back_face(0.10, 0.55)
    dn += 0.0038 * polyline_capsule_profile(P, ham_in, radius=0.026, t_weights=lambda t: np.sin(np.pi * t) ** 0.6) * back_face(0.10, 0.55)

    # High-set Gastrocnemius medial & lateral heads + Anterior Tibial Crest + Achilles Tendon
    gast_med = [[0.058, 0.096, 0.405], [0.054, 0.112, 0.335], [0.062, 0.098, 0.265]]
    gast_lat = [[0.102, 0.092, 0.415], [0.104, 0.108, 0.352], [0.094, 0.094, 0.285]]
    dn += 0.0045 * polyline_capsule_profile(P, gast_med, radius=0.022, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * back_face(0.05, 0.50)
    dn += 0.0042 * polyline_capsule_profile(P, gast_lat, radius=0.022, t_weights=lambda t: np.sin(np.pi * t) ** 0.7) * back_face(0.05, 0.50)

    # Anterior tibial shin crest (sleek athletic lower leg!)
    tib_pts = [[0.078, -0.024, 0.405], [0.068, -0.008, 0.260], [0.058, 0.008, 0.125]]
    dn += 0.0022 * polyline_capsule_profile(P, tib_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * t) ** 0.5) * front_face(0.0, -0.50)

    # Sculpted Achilles tendon & flanking retro-malleolar hollows (sleek realistic ankles!)
    ach_pts = [[0.065, 0.088, 0.220], [0.058, 0.082, 0.135], [0.055, 0.086, 0.072]]
    dn += 0.0032 * polyline_capsule_profile(P, ach_pts, radius=0.011, t_weights=lambda t: np.sin(np.pi * t) ** 0.5) * back_face(0.20, 0.65)
    dn -= 0.0028 * polyline_capsule_profile(P, [[0.044, 0.076, 0.180], [0.038, 0.074, 0.095]], radius=0.010, t_weights=lambda t: np.sin(np.pi * t)) * back_face(0.0, 0.50)
    dn -= 0.0028 * polyline_capsule_profile(P, [[0.082, 0.076, 0.180], [0.076, 0.074, 0.095]], radius=0.010, t_weights=lambda t: np.sin(np.pi * t)) * back_face(0.0, 0.50)

    # Apply modulated surface-normal displacement
    dn = dn * sculpt_allow
    V_sculpt = V + N * dn[:, None]
    V_sculpt = enforce_sym(V_sculpt)
    V_sculpt[:, 2] -= float(V_sculpt[:, 2].min())

    # Write sculpted vertices back to mesh
    for i, v in enumerate(me.vertices):
        v.co = Vector(V_sculpt[i])
    me.update()
    for p in me.polygons:
        p.use_smooth = True

    # ==================================================================
    # VIDEO 08 VALIDATION: Watertightness, Topology & 8-Slice Normal-Direction Check
    # ==================================================================
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.edges.ensure_lookup_table()
    b_edges = sum(1 for e in bm.edges if e.is_boundary)
    non_man = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    bm.free()

    N_post = compute_vertex_normals(V_sculpt, F)
    # Verify across 8 anatomical height slices that outward radial dot product with N_post is overwhelmingly positive
    # (catches any coordinate inversion / inside-out folding per Video 08!)
    slice_checks = []
    for label, z_s, x_min, x_max in [
        ("ankle_L",   0.11, 0.01, 0.14),
        ("calf_L",    0.33, 0.01, 0.16),
        ("mid_quad_L",0.66, 0.01, 0.24),
        ("glute_fold",0.76, -0.25, 0.25),
        ("glute_max", 0.85, -0.25, 0.25),
        ("waist_abs", 1.04, -0.18, 0.18),
        ("back_lats", 1.24, -0.20, 0.20),
        ("deltoid_L", 1.33, 0.14, 0.28),
    ]:
        sel = (np.abs(V_sculpt[:, 2] - z_s) < 0.012) & (V_sculpt[:, 0] >= x_min) & (V_sculpt[:, 0] <= x_max)
        pts_s = V_sculpt[sel]
        nrm_s = N_post[sel]
        ctr = pts_s.mean(axis=0)
        rad = pts_s[:, :2] - ctr[:2]
        rad_n = rad / (np.linalg.norm(rad, axis=1, keepdims=True) + 1e-12)
        dots = np.sum(rad_n * nrm_s[:, :2], axis=1)
        inverted_pct = float(100.0 * np.mean(dots < -0.15))
        slice_checks.append({
            "slice": label, "z": z_s, "n_verts": int(len(pts_s)),
            "mean_outward_dot": round(float(dots.mean()), 3),
            "inverted_pct": round(inverted_pct, 2),
        })

    rep = mb.measure_body(hp_obj, H_ref=H_TARGET)
    mb.print_report(rep)
    print(f"[M2 Integrity] boundary_edges={b_edges} (expected 80 at subd-2 neck), non_manifold={non_man}")
    for sc in slice_checks:
        print(f"  Slice {sc['slice']:12s} (z={sc['z']:.2f}): n={sc['n_verts']:4d}, mean_dot={sc['mean_outward_dot']:+.3f}, inv={sc['inverted_pct']:.2f}%")

    # Save Milestone 2 work file
    work_dir = os.path.join(REPO_DIR, "work")
    qa_dir = os.path.join(REPO_DIR, "qa", "m2")
    os.makedirs(qa_dir, exist_ok=True)
    blend_path = os.path.join(work_dir, "m2_rikkecarine_highpoly.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    with open(os.path.join(qa_dir, "m2_validation.json"), "w", encoding="utf-8") as f:
        json.dump({"proportions": rep, "boundary_edges": b_edges, "non_manifold": non_man, "slice_normal_checks": slice_checks}, f, indent=2)

    # Render 8-view full body raking clay sheet
    qr.render_views(
        ["Target_Body_HighPoly", "Ref_Head_Proxy"], qa_dir, mode="clay",
        res_x=480, res_y=680, samples=22, sheet_name="sheet_highpoly_clay.png", grid_shape=(2, 4),
    )

    # Render 4 high-res anatomical close-up tiles for cold-read muscle inspection!
    # (1) Upper Front (clavicles, delts, biceps, chest, abs)
    # (2) Bare Back (traps, delts, scapulae, lats, spinal groove, dimples)
    # (3) Front Lower Body (quads sweep, rectus femoris, VMO, knees, calves)
    # (4) Side/Back-3/4 Glute + Hamstring + Triceps/Deltoid profile
    closeups = [
        ("cu_upper_front",  -14.0,  2.0, 0.72, (0.00, 0.00, 1.18)),
        ("cu_bare_back",    168.0,  3.0, 0.72, (0.00, 0.00, 1.16)),
        ("cu_front_quads",   -8.0, -2.0, 0.78, (0.00, 0.00, 0.58)),
        ("cu_back34_glute", 128.0,  2.0, 0.82, (0.00, 0.02, 0.88)),
    ]
    qr.setup_render_engine(res_x=560, res_y=640, samples=24)
    qr.ensure_studio_lights()
    qr.ensure_world(bg_rgb=(0.10, 0.11, 0.13), strength=0.14)
    mat_clay = qr.make_clay_material("QA_Mat_Clay_Sculpt", base_color=(0.48, 0.41, 0.38), roughness=0.36)
    hp_obj.data.materials.clear()
    hp_obj.data.materials.append(mat_clay)
    head_o = bpy.data.objects.get("Ref_Head_Proxy")
    if head_o:
        head_o.hide_render = True
    cam = qr.ensure_camera()
    cu_paths = []
    for cname, az, el, sc, tgt in closeups:
        qr.place_camera(cam, az, el, sc, tgt)
        out_p = os.path.join(qa_dir, f"{cname}.png")
        bpy.context.scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        cu_paths.append(out_p)
    if head_o:
        head_o.hide_render = False
    qr.stitch_grid(cu_paths, 2, 2, os.path.join(qa_dir, "sheet_highpoly_closeups.png"), bg=(0.08, 0.09, 0.11, 1.0))
    print(f"[M2 DONE] Saved {blend_path} and high-poly QA renders in {qa_dir}")


if __name__ == "__main__":
    build_highpoly_and_sculpt()
