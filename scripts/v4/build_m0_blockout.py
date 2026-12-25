#!/usr/bin/env python3
"""M0 Level-1 (6.5 mm) OpenVDB Analytical SDF Blockout Builder for @rikkecarine v4.

Uses a smooth S-curved anatomical trunk core seamlessly fused (k = 30-52 mm polynomial smin)
with independent bilateral muscle/fat blocks (trapezius, shoulder girdle, deltoids, teardrop
breasts, latissimus, gluteus medius, tilted gluteus maximus, sweeping quads, offset calves,
and realistic feet/hands) strictly honoring Sections 3.1-3.3 and 4.1-4.2.
"""
import json
import math
import os
import sys
import time
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from spec_v4_defaults import build_default_spec, save_spec
from sdf_core import (
    smin_poly,
    smax_poly,
    smoothstep,
    sd_ellipsoid,
    sd_oriented_ellipsoid,
    sd_capsule,
    sd_elliptical_limb,
    extract_symmetric_vdb_mesh,
)
from measure_body_v4 import measure_mesh_v4


def _interp_profile(z, z_knots, vals):
    """Smooth piecewise-cubic-like interpolation (cosine-blended linear) along z."""
    return np.interp(z, z_knots, vals)


def sd_anatomical_trunk(x, y, z, z_knots, rx_k, y_front_k, y_back_k, z_top=1.384, z_bot=0.800):
    """Continuous S-curved elliptical trunk core with asymmetric front/back spine contours."""
    zc = np.clip(z, z_bot, z_top)
    rx = np.interp(zc, z_knots, rx_k)
    yf = np.interp(zc, z_knots, y_front_k)
    yb = np.interp(zc, z_knots, y_back_k)
    cy = 0.5 * (yf + yb)
    ry = np.maximum(0.5 * (yb - yf), 0.030)

    dz_top = np.maximum(z - z_top, 0.0)
    dz_bot = np.maximum(z_bot - z, 0.0)
    dz = dz_top + dz_bot

    dy = y - cy
    # Compact 18 mm cap so bottom perineum lands cleanly at z_bot - 0.018 = 0.782 m exact!
    rz_cap = 0.018
    qx = x / rx
    qy = dy / ry
    qz = dz / rz_cap
    k0 = np.sqrt(qx * qx + qy * qy + qz * qz + 1e-16)
    gx = x / (rx * rx)
    gy = dy / (ry * ry)
    gz = dz / (rz_cap * rz_cap)
    k1 = np.sqrt(gx * gx + gy * gy + gz * gz + 1e-16)
    return k0 * (k0 - 1.0) / k1


def compute_skeleton_joints(spec, pose_name="rest"):
    """Compute exact 3D joint positions (positive-X left side) strictly obeying Section 3.2/3.3."""
    sk = spec["skeletal_floor_m"]
    lm = spec["vertical_landmarks_m"]

    sh = np.array([sk["shoulder_joint_x"], 0.005, lm["shoulder_center"]], dtype=np.float64)
    hip = np.array([sk["hip_joint_x"], 0.000, lm["hip_center"]], dtype=np.float64)

    if pose_name == "rest":
        arm_abd_deg = 40.0
        elbow_fwd_deg = 2.0
        hip_abd_deg = 3.0
        shin_abd_deg = 1.2
        knee_pre_y = -0.012
        ankle_y = 0.005
    elif pose_name == "compare_front":
        arm_abd_deg = 16.0
        elbow_fwd_deg = 2.0
        hip_abd_deg = 2.1
        shin_abd_deg = 0.8
        knee_pre_y = -0.010
        ankle_y = 0.005
    elif pose_name == "hang_0deg":
        arm_abd_deg = 0.0
        elbow_fwd_deg = 0.0
        hip_abd_deg = 0.0
        shin_abd_deg = 0.0
        knee_pre_y = -0.008
        ankle_y = 0.005
    elif pose_name == "compare_side":
        arm_abd_deg = 12.0
        elbow_fwd_deg = 18.0
        hip_abd_deg = 1.5
        shin_abd_deg = 0.5
        knee_pre_y = -0.012
        ankle_y = 0.005
    elif pose_name == "compare_back_biceps":
        arm_abd_deg = 92.0
        elbow_fwd_deg = 0.0
        hip_abd_deg = 1.5
        shin_abd_deg = 0.5
        knee_pre_y = -0.010
        ankle_y = 0.005
    else:
        raise ValueError(f"Unknown pose_name: {pose_name}")

    ha = math.radians(hip_abd_deg)
    dx_fem = sk["femur_len"] * math.sin(ha)
    dy_fem = knee_pre_y - hip[1]
    dz_fem = -math.sqrt(max(sk["femur_len"] ** 2 - dx_fem ** 2 - dy_fem ** 2, 1e-6))
    knee = hip + np.array([dx_fem, dy_fem, dz_fem])

    sa = math.radians(shin_abd_deg)
    dx_tib = sk["tibia_len"] * math.sin(sa)
    dy_tib = ankle_y - knee[1]
    dz_tib = -math.sqrt(max(sk["tibia_len"] ** 2 - dx_tib ** 2 - dy_tib ** 2, 1e-6))
    ankle = knee + np.array([dx_tib, dy_tib, dz_tib])

    aa = math.radians(arm_abd_deg)
    ef = math.radians(elbow_fwd_deg)
    if pose_name == "compare_back_biceps":
        u_dir = np.array([math.sin(aa), 0.02, -math.cos(aa)])
        u_dir /= np.linalg.norm(u_dir)
        elbow = sh + sk["upperarm_len"] * u_dir
        f_dir = np.array([-0.15, -0.10, 0.983])
        f_dir /= np.linalg.norm(f_dir)
        wrist = elbow + sk["forearm_len"] * f_dir
        h_dir = np.array([-0.45, -0.15, 0.88])
        h_dir /= np.linalg.norm(h_dir)
        fingertip = wrist + sk["hand_len"] * h_dir
    elif pose_name == "compare_side":
        # Upper arm rests neatly beside ribs, forearm/hand tucked naturally near chest (no photobombing face!)
        u_dir = np.array([0.14, -0.06, -0.988])
        u_dir /= np.linalg.norm(u_dir)
        elbow = sh + sk["upperarm_len"] * u_dir
        f_dir = np.array([-0.18, -0.48, 0.858])
        f_dir /= np.linalg.norm(f_dir)
        wrist = elbow + sk["forearm_len"] * f_dir
        h_dir = np.array([-0.32, -0.12, 0.940])
        h_dir /= np.linalg.norm(h_dir)
        fingertip = wrist + sk["hand_len"] * h_dir
    else:
        u_dir = np.array([math.sin(aa), 0.015 * math.sin(aa), -math.cos(aa)])
        u_dir /= np.linalg.norm(u_dir)
        elbow = sh + sk["upperarm_len"] * u_dir
        f_dir = np.array([math.sin(aa), -math.sin(ef), -math.cos(aa) * math.cos(ef)])
        f_dir /= np.linalg.norm(f_dir)
        wrist = elbow + sk["forearm_len"] * f_dir
        fingertip = wrist + sk["hand_len"] * f_dir

    return {
        "shoulder": sh,
        "elbow": elbow,
        "wrist": wrist,
        "fingertip": fingertip,
        "hip": hip,
        "knee": knee,
        "ankle": ankle,
        "sole_z": 0.000,
        "pose_name": pose_name,
    }


def make_level1_sdf(spec, tier_key="tier_B", pose_name="rest", include_arms=True):
    """Return smooth, artifact-free vectorized SDF f(x_abs, y, z) -> signed distance (m)."""
    ov = spec["tiers"][tier_key]["sdf_overrides"]
    joints = compute_skeleton_joints(spec, pose_name=pose_name)

    waist_rx = ov["waist_rx"]
    waist_ry = ov["waist_ry"]
    hip_lat_rx = ov["hip_lat_rx"]
    glute_y_back = ov["glute_max_y_back"]
    thigh_sc = ov["thigh_scale"]

    sh = joints["shoulder"]
    elbow = joints["elbow"]
    wrist = joints["wrist"]
    ftip = joints["fingertip"]
    hip = joints["hip"]
    knee = joints["knee"]
    ankle = joints["ankle"]

    # Smooth S-curved anatomical trunk knots:
    # Lower pelvis tapers cleanly into a narrow anatomical pubic/perineal wedge (rx=0.058 at z=0.800)
    # and gently hands off lateral width to the continuous trochanter-to-quad sweep (zero corner overhang!).
    rx_hip = hip_lat_rx - 0.022
    z_knots = np.array([
        0.800, 0.822, 0.855, 0.895, 0.945, 0.985, 1.020,
        1.075, 1.115, 1.150, 1.190, 1.225, 1.275, 1.325, 1.360, 1.386
    ], dtype=np.float32)

    rx_k = np.array([
        0.058, 0.132, rx_hip, rx_hip - 0.002, 0.174, 0.156, 0.140,
        waist_rx, waist_rx + 0.008, 0.141, 0.141, 0.141, 0.146, 0.152, 0.148, 0.088
    ], dtype=np.float32)

    yf_w = -(waist_ry + 0.003)
    y_front_k = np.array([
        -0.048, -0.082, -0.102, -0.106, -0.105, -0.102, -0.100,
        yf_w, -0.100, -0.103, -0.097, -0.093, -0.088, -0.080, -0.066, -0.044
    ], dtype=np.float32)

    yb_w = +(waist_ry - 0.003)
    y_back_k = np.array([
        0.058, 0.108, 0.136, 0.132, 0.116, 0.105, 0.097,
        yb_w, 0.099, 0.109, 0.110, 0.110, 0.110, 0.102, 0.085, 0.054
    ], dtype=np.float32)

    def sdf(x, y, z):
        # ------------------------------------------------------------------
        # 1. HEAD & NECK (Smooth studio mannequin head: H = 23.6 cm, D = 18.0 cm)
        # ------------------------------------------------------------------
        d_cranium = sd_ellipsoid(x, y, z, 0.0, 0.009, 1.608, 0.074, 0.090, 0.092)
        d_face = sd_ellipsoid(x, y, z, 0.0, -0.036, 1.560, 0.064, 0.056, 0.074)
        d_jaw = sd_oriented_ellipsoid(x, y, z, (0.0, -0.044, 1.504), (0.047, 0.047, 0.042), rot_deg=(-14.0, 0.0, 0.0))
        d_chin = sd_ellipsoid(x, y, z, 0.0, -0.068, 1.484, 0.024, 0.024, 0.020)
        d_nose = sd_oriented_ellipsoid(x, y, z, (0.0, -0.090, 1.560), (0.011, 0.016, 0.025), rot_deg=(-18.0, 0.0, 0.0))
        d_ear = sd_oriented_ellipsoid(x, y, z, (0.074, 0.006, 1.566), (0.010, 0.015, 0.028), rot_deg=(0.0, 0.0, -8.0))

        d_head = smin_poly(d_cranium, d_face, 0.026)
        d_head = smin_poly(d_head, d_jaw, 0.024)
        d_head = smin_poly(d_head, d_chin, 0.016)
        d_head = smin_poly(d_head, d_nose, 0.010)
        d_head = smin_poly(d_head, d_ear, 0.008)

        d_neck = sd_elliptical_limb(
            x, y, z,
            a=(0.0, 0.013, 1.505),
            b=(0.0, 0.003, 1.375),
            rx_a=0.0500, ry_a=0.0480,
            rx_b=0.0535, ry_b=0.0505,
            u_hint=(1.0, 0.0, 0.0),
        )
        d_head_neck = smin_poly(d_head, d_neck, 0.018)

        # ------------------------------------------------------------------
        # 2. CONTINUOUS S-CURVE TRUNK + SEAMLESS SHOULDER/CHEST/GLUTE MASSES
        # ------------------------------------------------------------------
        d_trunk = sd_anatomical_trunk(x, y, z, z_knots, rx_k, y_front_k, y_back_k, z_top=1.386, z_bot=0.800)

        # Continuous sloping trapezius-to-acromion ridge (clears z=1.415+ neck min band, flush with 140 cm acromion!)
        d_trap = sd_elliptical_limb(
            x, y, z,
            a=(0.054, 0.014, 1.394),
            b=(0.172, 0.006, 1.368),
            rx_a=0.016, ry_a=0.030,
            rx_b=0.026, ry_b=0.042,
            u_hint=(0.0, 0.0, 1.0),
        )
        d_lat = sd_oriented_ellipsoid(
            x, y, z, (0.092, 0.054, 1.298), (0.050, 0.039, 0.082), rot_deg=(-5.0, -14.0, 12.0)
        )

        # Seamless natural teardrop breast slope (convex ~93.0 cm, mesh ~97.2 cm)
        def breast_profile(t):
            full = smoothstep(0.15, 0.92, t)
            rx = 0.043 + 0.018 * full
            ry = 0.020 + 0.034 * full
            return rx, ry, np.zeros_like(t), np.zeros_like(t)

        d_breast = sd_elliptical_limb(
            x, y, z,
            a=(0.068, -0.054, 1.320),
            b=(0.075, -0.092, 1.218),
            rx_a=0.043, ry_a=0.020,
            rx_b=0.061, ry_b=0.054,
            u_hint=(1.0, 0.0, 0.0),
            profile_fn=breast_profile,
        )

        # Seamless posterior-projected glutes (full backward projection without lateral shelf or midline sag!)
        d_glute_med = sd_oriented_ellipsoid(
            x, y, z, (0.092, 0.066, 0.905), (0.084, 0.072, 0.088), rot_deg=(18.0, 6.0, -8.0)
        )
        gm_ry = 0.082
        gm_cy = (glute_y_back - 0.003) - gm_ry
        d_glute_max = sd_oriented_ellipsoid(
            x, y, z, (0.078, gm_cy, 0.866), (0.076, gm_ry, 0.078), rot_deg=(10.0, -6.0, -5.0)
        )

        d_torso = smin_poly(d_trunk, d_trap, 0.020)
        d_torso = smin_poly(d_torso, d_lat, 0.028)
        d_torso = smin_poly(d_torso, d_breast, 0.020)
        d_sternum = sd_ellipsoid(x, y, z, 0.0, -0.128, 1.225, 0.021, 0.021, 0.054)
        d_torso = smax_poly(d_torso, -d_sternum, 0.016)

        d_glutes = smin_poly(d_glute_med, d_glute_max, 0.036)
        k_glute = 0.010 + 0.030 * np.maximum(smoothstep(0.035, 0.095, x), smoothstep(0.820, 0.875, z))
        d_torso = smin_poly(d_torso, d_glutes, k_glute)

        d_cleft = sd_ellipsoid(x, y, z, 0.0, glute_y_back + 0.016, 0.866, 0.021, 0.044, 0.078)
        d_torso = smax_poly(d_torso, -d_cleft, 0.022)

        d_body = smin_poly(d_head_neck, d_torso, 0.018)

        # ------------------------------------------------------------------
        # 3. LOWER LIMBS (Continuous trochanter-to-quad sweep -> Knee -> Ankle -> Sole)
        # ------------------------------------------------------------------
        thigh_top = hip + np.array([0.0, 0.0, 0.020])
        # Subtle Tier A vs Tier B trochanter flare so Hip W hits ~42.0 cm (A) / ~42.5 cm (B) smoothly at z=85.5 cm!
        tier_hip_off = (hip_lat_rx - 0.2100) * 0.50

        def thigh_profile(t):
            # hip_joint_x=0.0875 -> x_c(t)=0.0875+0.0215*t
            # t=0.093 (hip 85.5), t=0.326 (rest-gap 75.5), t=0.500 (quad peak 68.0), t=1.0 (knee 46.5)
            troch_flare = np.exp(-((t - 0.09) / 0.145) ** 2)
            quad_bulge = np.exp(-((t - 0.50) / 0.30) ** 2)
            vmo_bulge = np.exp(-((t - 0.85) / 0.14) ** 2)
            rx_base = (0.0885 - 0.0385 * t) * thigh_sc
            ry_base = (0.0885 - 0.0385 * t) * thigh_sc
            rx = rx_base + (0.0144 + tier_hip_off) * troch_flare * thigh_sc + 0.0305 * quad_bulge * thigh_sc + 0.003 * vmo_bulge
            ry = ry_base + 0.008 * troch_flare * thigh_sc + 0.0295 * quad_bulge * thigh_sc + 0.002 * vmo_bulge
            # Exact medial clearance (~8.0mm A / ~7.2mm B) + butter-smooth outer hip->trochanter->quad sweep!
            off_u = (0.0134 + tier_hip_off) * troch_flare + 0.0102 * quad_bulge - 0.003 * vmo_bulge
            off_v = 0.004 * quad_bulge
            return rx, ry, off_u, off_v

        d_thigh = sd_elliptical_limb(
            x, y, z,
            a=thigh_top, b=knee,
            rx_a=0.091, ry_a=0.091, rx_b=0.0505, ry_b=0.0515,
            u_hint=(1.0, 0.0, 0.0),
            profile_fn=thigh_profile,
        )
        d_patella = sd_ellipsoid(x, y, z, knee[0] + 0.002, knee[1] - 0.031, knee[2] + 0.006, 0.025, 0.021, 0.029)

        def calf_profile(t):
            calf_b = np.exp(-((t - 0.30) / 0.22) ** 2)
            ankle_pinch = np.exp(-((t - 0.85) / 0.16) ** 2)
            rx = 0.0488 - 0.0173 * t + 0.0145 * calf_b - 0.0025 * ankle_pinch
            ry = 0.0498 - 0.0153 * t + 0.0160 * calf_b - 0.0015 * ankle_pinch
            off_v = -0.0120 * calf_b
            off_u = 0.0035 * np.exp(-((t - 0.25) / 0.18) ** 2) - 0.0025 * np.exp(-((t - 0.38) / 0.18) ** 2)
            return rx, ry, off_u, off_v

        d_calf = sd_elliptical_limb(
            x, y, z,
            a=knee, b=ankle,
            rx_a=0.0495, ry_a=0.0505, rx_b=0.0325, ry_b=0.0355,
            u_hint=(1.0, 0.0, 0.0),
            profile_fn=calf_profile,
        )

        fx = ankle[0] + 0.002
        d_heel = sd_ellipsoid(x, y, z, fx, ankle[1] + 0.018, 0.035, 0.033, 0.037, 0.035)
        d_instep = sd_elliptical_limb(
            x, y, z,
            a=(fx, ankle[1] + 0.008, 0.043),
            b=(fx - 0.003, ankle[1] - 0.141, 0.020),
            rx_a=0.035, ry_a=0.033,
            rx_b=0.042, ry_b=0.018,
            u_hint=(1.0, 0.0, 0.0),
        )
        d_toes = sd_ellipsoid(x, y, z, fx - 0.005, ankle[1] - 0.146, 0.015, 0.041, 0.040, 0.015)
        d_foot = smin_poly(d_heel, d_instep, 0.016)
        d_foot = smin_poly(d_foot, d_toes, 0.015)
        d_foot = smax_poly(d_foot, -z, 0.004)

        d_leg = smin_poly(d_thigh, d_patella, 0.016)
        d_leg = smin_poly(d_leg, d_calf, 0.018)
        d_leg = smin_poly(d_leg, d_foot, 0.014)

        # Smooth anatomical hip-to-thigh blend (0.034 laterally, 0.006 medially -> no bloat and no crease!)
        k_hip_leg = 0.006 + 0.028 * smoothstep(0.06, 0.14, x)
        d_body = smin_poly(d_body, d_leg, k_hip_leg)

        # ------------------------------------------------------------------
        # 4. UPPER LIMBS (Smooth rounded deltoid slope -> bicep -> forearm -> hand)
        # ------------------------------------------------------------------
        if include_arms:
            # Flush with 140.0 cm acromion slope (top = 1.355 + 0.043 = 1.398 m -> zero epaulette bump!)
            d_delt = sd_oriented_ellipsoid(
                x, y, z, (sh[0] + 0.005, sh[1] + 0.003, sh[2] - 0.025),
                (0.040, 0.044, 0.043), rot_deg=(0.0, 14.0, 0.0)
            )
            def upperarm_profile(t):
                bicep = np.exp(-((t - 0.48) / 0.30) ** 2)
                rx = 0.038 - 0.003 * t + 0.009 * bicep
                ry = 0.041 - 0.004 * t + 0.010 * bicep
                return rx, ry, np.zeros_like(t), np.zeros_like(t)

            d_uarm = sd_elliptical_limb(
                x, y, z, a=sh + np.array([0.0, 0.0, -0.010]), b=elbow,
                rx_a=0.039, ry_a=0.042, rx_b=0.037, ry_b=0.039,
                u_hint=(0.0, 1.0, 0.0),
                profile_fn=upperarm_profile,
            )
            def forearm_profile(t):
                brach = np.exp(-((t - 0.25) / 0.26) ** 2)
                rx = 0.036 - 0.011 * t + 0.005 * brach
                ry = 0.038 - 0.015 * t + 0.004 * brach
                return rx, ry, np.zeros_like(t), np.zeros_like(t)

            d_farm = sd_elliptical_limb(
                x, y, z, a=elbow, b=wrist,
                rx_a=0.037, ry_a=0.039, rx_b=0.024, ry_b=0.021,
                u_hint=(0.0, 1.0, 0.0),
                profile_fn=forearm_profile,
            )
            h_vec = ftip - wrist
            h_tip_c = wrist + 0.86 * h_vec
            d_palm = sd_elliptical_limb(
                x, y, z, a=wrist + 0.06 * h_vec, b=h_tip_c,
                rx_a=0.029, ry_a=0.014, rx_b=0.025, ry_b=0.010,
                u_hint=(0.0, 1.0, 0.0),
            )
            th_b = wrist + 0.48 * h_vec + np.array([-0.010, -0.033, -0.010])
            d_thumb = sd_capsule(x, y, z, wrist + 0.14 * h_vec + np.array([0.0, -0.017, 0.0]), th_b, 0.012, 0.008)
            d_hand = smin_poly(d_palm, d_thumb, 0.009)

            d_arm = smin_poly(d_delt, d_uarm, 0.024)
            d_arm = smin_poly(d_arm, d_farm, 0.016)
            d_arm = smin_poly(d_arm, d_hand, 0.010)

            # Generous upper-shoulder blend (0.038) above z=1.34, clean tight axilla fold (0.008) below z=1.30!
            k_axilla = 0.008 + 0.030 * smoothstep(1.29, 1.37, z)
            d_body = smin_poly(d_body, d_arm, k_axilla)

        return d_body

    return sdf, joints


def build_all_m0():
    import bpy

    t0 = time.time()
    spec_path = os.path.join(REPO_DIR, "work", "v4", "spec_v4.json")
    spec = save_spec(spec_path, build_default_spec())

    bpy.ops.wm.read_factory_settings(use_empty=True)

    col_rest = bpy.data.collections.new("M0_Rest_Pose")
    col_cmp = bpy.data.collections.new("M0_Compare_Poses")
    col_ref = bpy.data.collections.new("M0_Landmarks_Skeleton")
    bpy.context.scene.collection.children.link(col_rest)
    bpy.context.scene.collection.children.link(col_cmp)
    bpy.context.scene.collection.children.link(col_ref)

    def move_to_col(obj, col):
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)

    voxel_mm = 6.5
    h = voxel_mm / 1000.0
    metrics_all = {
        "schema_version": "4.3",
        "stage": "M0_Level1_Blockout",
        "voxel_mm": voxel_mm,
        "tiers": {},
        "hang_0deg_check": {},
    }

    configs = [
        ("tier_A", "rest", "Blockout_TierA_Rest", col_rest, True, ((-0.02, 0.66), (-0.22, 0.22), (-0.02, 1.73))),
        ("tier_B", "rest", "Blockout_TierB_Rest", col_rest, True, ((-0.02, 0.66), (-0.22, 0.22), (-0.02, 1.73))),
        ("tier_A", "compare_front", "Blockout_TierA_CompareFront", col_cmp, True, ((-0.02, 0.42), (-0.22, 0.22), (-0.02, 1.73))),
        ("tier_B", "compare_front", "Blockout_TierB_CompareFront", col_cmp, True, ((-0.02, 0.42), (-0.22, 0.22), (-0.02, 1.73))),
        ("tier_A", "compare_side", "Blockout_TierA_CompareSide", col_cmp, True, ((-0.02, 0.34), (-0.34, 0.24), (-0.02, 1.73))),
        ("tier_B", "compare_side", "Blockout_TierB_CompareSide", col_cmp, True, ((-0.02, 0.34), (-0.34, 0.24), (-0.02, 1.73))),
        ("tier_A", "compare_back_biceps", "Blockout_TierA_CompareBack", col_cmp, True, ((-0.02, 0.52), (-0.22, 0.24), (-0.02, 1.73))),
        ("tier_B", "compare_back_biceps", "Blockout_TierB_CompareBack", col_cmp, True, ((-0.02, 0.52), (-0.22, 0.24), (-0.02, 1.73))),
    ]

    for tier_key, pose_name, obj_name, col, inc_arms, bbox in configs:
        ts = time.time()
        sdf_fn, joints = make_level1_sdf(spec, tier_key=tier_key, pose_name=pose_name, include_arms=inc_arms)
        obj, vdb_stats = extract_symmetric_vdb_mesh(
            sdf_fn, bbox_half=bbox, voxel_size=h, name=obj_name, taubin_iters=4, taubin_lam=0.45, taubin_mu=-0.47
        )
        move_to_col(obj, col)
        dt = time.time() - ts
        print(f"[M0] Built {obj_name}: {vdb_stats['faces']} faces, vol={vdb_stats['signed_volume_L']}L, "
              f"nm={vdb_stats['nonmanifold_edges']}, bnd={vdb_stats['boundary_edges']} ({dt:.2f}s)", flush=True)

        if pose_name == "rest":
            m = measure_mesh_v4(obj, spec, tier_key=tier_key, pose_name="rest")
            metrics_all["tiers"][tier_key] = m
            print(f"  -> {tier_key} Rest: H={m['global_cm']['height_cm']}cm, "
                  f"Head={m['global_cm']['head_height_cm']}cm ({m['global_cm']['head_to_body_ratio']}H), "
                  f"Neck={m['sections']['neck_min']['width_cm']}/{m['sections']['neck_min']['circ_convex_cm']}, "
                  f"Sh={m['global_cm']['shoulder_max_width_cm']}, "
                  f"Bust={m['sections']['bust_peak']['circ_convex_cm']}/{m['sections']['bust_peak']['circ_mesh_cm']}, "
                  f"Under={m['sections']['underbust']['circ_convex_cm']}, "
                  f"Waist={m['sections']['waist_min']['width_cm']}x{m['sections']['waist_min']['depth_cm']} "
                  f"(D/W={m['sections']['waist_min']['d_over_w']}, C={m['sections']['waist_min']['circ_convex_cm']}), "
                  f"Hip={m['global_cm']['hip_max_width_cm']}@{m['global_cm']['hip_max_z_cm']}cm "
                  f"(C={m['sections']['hip_peak']['circ_convex_cm']}, proj={m['global_cm']['glute_back_proj_cm']}), "
                  f"WHR_W={m['global_cm']['whr_width']}, WHR_C={m['global_cm']['whr_circ']}, "
                  f"Crotch={m['global_cm']['crotch_z_cm']}cm, "
                  f"Thigh={m['sections']['thigh_single']['width_cm']}/{m['sections']['thigh_single']['circ_convex_cm']}, "
                  f"Gap={m['global_cm']['inner_thigh_min_gap_mm']}mm, "
                  f"Knee={m['sections']['knee_single']['circ_convex_cm']}, "
                  f"Calf={m['sections']['calf_single']['circ_convex_cm']}, "
                  f"Ankle={m['sections']['ankle_single']['circ_convex_cm']}, "
                  f"Foot={m['global_cm']['foot_len_cm']}x{m['global_cm']['foot_width_cm']}", flush=True)
            print(f"  -> PASS={m['all_pass']} Failed={m['failed_checks']}", flush=True)

    j_hang = compute_skeleton_joints(spec, pose_name="hang_0deg")
    metrics_all["hang_0deg_check"] = {
        "shoulder_center_z_cm": round(float(j_hang["shoulder"][2]) * 100.0, 2),
        "fingertip_z_cm": round(float(j_hang["fingertip"][2]) * 100.0, 2),
        "upperarm_cm": round(float(np.linalg.norm(j_hang["elbow"] - j_hang["shoulder"])) * 100.0, 2),
        "forearm_cm": round(float(np.linalg.norm(j_hang["wrist"] - j_hang["elbow"])) * 100.0, 2),
        "hand_cm": round(float(np.linalg.norm(j_hang["fingertip"] - j_hang["wrist"])) * 100.0, 2),
        "femur_cm": round(float(np.linalg.norm(j_hang["knee"] - j_hang["hip"])) * 100.0, 2),
        "tibia_cm": round(float(np.linalg.norm(j_hang["ankle"] - j_hang["knee"])) * 100.0, 2),
        "ankle_z_cm": round(float(j_hang["ankle"][2]) * 100.0, 2),
        "wingspan_cm": round(spec["skeletal_floor_m"]["wingspan_m"] * 100.0, 2),
    }

    j_rest = compute_skeleton_joints(spec, pose_name="rest")
    for jname in ["shoulder", "elbow", "wrist", "fingertip", "hip", "knee", "ankle"]:
        pt = j_rest[jname]
        for sgn, suf in [(1.0, "L"), (-1.0, "R")]:
            emp = bpy.data.objects.new(f"LM_{jname}_{suf}", None)
            emp.empty_display_type = "SPHERE"
            emp.empty_display_size = 0.015
            emp.location = (float(sgn * pt[0]), float(pt[1]), float(pt[2]))
            col_ref.objects.link(emp)

    blend_out = os.path.join(REPO_DIR, "work", "v4", "m0_v4_blockout.blend")
    os.makedirs(os.path.dirname(blend_out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    json_out = os.path.join(REPO_DIR, "qa", "v4", "m0", "m0_metrics.json")
    os.makedirs(os.path.dirname(json_out), exist_ok=True)
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(metrics_all, f, indent=2, ensure_ascii=False)

    print(f"[M0] Saved {blend_out} and {json_out} in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    build_all_m0()
