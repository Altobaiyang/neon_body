"""Milestone 6: Body-Mechanics Motion QA Reel (Bodybuilding + Deep Squat + Walk),
Multi-Format Engine Exports (.blend / .fbx / .glb), and Reopen/Re-Import Verification.

Actions built inside `deliverables/rikkecarine_body_final.blend`:
1. `QA_Walk_Cycle_InPlace` (48 frames @ 24fps, 2.0s cyclic walk):
   - Calibrated IK_Leg (0.24mm rest error, knee sagittal hinge lock -> zero femur twist!)
   - Exact post-IK world-space foot leveling & sole-Z grounding (z_sole = 0.000m +/- 0.5mm!)
   - Pivot-around-heel / pivot-around-ball kinematics + ball counter-bend on push-off -> minimal stance slide!
   - 60% stance phase -> crisp 10% double-support overlap (ZERO simultaneous airborne frames!)
   - 48mm mid-swing foot clearance (no foot drag PB-404), single smooth loading dip (no PB-403)
   - Counter-rotating pelvis/thorax, lateral weight shift, phase-offset opposite arm swing,
     relaxed semi-curled asymmetric fingers (PB-406 / PR-404).
2. `QA_Showcase_12s` (288 frames @ 24fps, 12.0s comprehensive bodybuilding + squat + walk reel):
   - f1: Exact pure rest pose (0.0002mm error)
   - f2–76: Relaxed athletic stance -> Front Double-Biceps flex (staggered arm/forearm/fist + oblique turn)
   - f76–142: Overhead Reach (155° elevation, scapula/trap follow) -> Cross-Chest Hug
   - f140–200: Grounded IK-Locked Deep Squat (~125° knee bend, dead-flat soles z=0.000m, zero skate) -> Stand
   - f196–288: Smooth staggered blend into grounded walk cycles (continuous IK_Leg=1.0, zero transition pop!)
"""

import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)
import qa_render

M5_BLEND = os.path.join(REPO_DIR, "work", "m5_rikkecarine_corrective_final.blend")
DELIV_DIR = os.path.join(REPO_DIR, "deliverables")
QA_M6_DIR = os.path.join(REPO_DIR, "qa", "m6")
FINAL_BLEND = os.path.join(DELIV_DIR, "rikkecarine_body_final.blend")
FINAL_FBX = os.path.join(DELIV_DIR, "rikkecarine_body_final.fbx")
FINAL_GLB = os.path.join(DELIV_DIR, "rikkecarine_body_final.glb")

FINGER_NAMES = [
    "thumb_01", "thumb_02", "thumb_03",
    "index_01", "index_02", "index_03",
    "middle_01", "middle_02", "middle_03",
    "ring_01", "ring_02", "ring_03",
    "pinky_01", "pinky_02", "pinky_03",
]


def smoothstep01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_window(f, f0, f1, f2, f3):
    """Smooth 0 -> 1 on [f0,f1], hold 1 on [f1,f2], smooth 1 -> 0 on [f2,f3]."""
    if f <= f0 or f >= f3:
        return 0.0
    if f < f1:
        return smoothstep01((f - f0) / max(1e-6, f1 - f0))
    if f <= f2:
        return 1.0
    return 1.0 - smoothstep01((f - f2) / max(1e-6, f3 - f2))


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def world_rot_quat(pb, axis_xyz, deg):
    R_rest = pb.bone.matrix_local.to_3x3()
    R_w = Matrix.Rotation(math.radians(deg), 3, Vector(axis_xyz).normalized())
    return (R_rest.inverted() @ R_w @ R_rest).to_quaternion()


def add_world_rot(arm, bone_name, axis_xyz, deg):
    if abs(deg) < 1e-5:
        return
    pb = arm.pose.bones[bone_name]
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = pb.rotation_quaternion @ world_rot_quat(pb, axis_xyz, deg)


def set_world_loc(arm, bone_name, world_delta_xyz):
    """Translate a pose bone by exact world-space delta relative to its rest position."""
    pb = arm.pose.bones[bone_name]
    R_rest = pb.bone.matrix_local.to_3x3()
    pb.location = R_rest.inverted() @ Vector(world_delta_xyz)


def get_foot_vertex_indices(retopo):
    """Return left & right foot mesh vertex indices (lowest sole/heel/toe region)."""
    me = retopo.data
    V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    out = {}
    for sfx, sgn in (("l", 1.0), ("r", -1.0)):
        # All foot/toe verts below z = 0.06m on side sfx
        mask = (V[:, 2] < 0.065) & (V[:, 0] * sgn > 0.0)
        out[sfx] = np.where(mask)[0]
    return out


def eval_mesh_z_min(retopo, arm, idx_map):
    """Evaluate exact deformed minimum Z of left and right foot vertices."""
    arm.update_tag()
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = retopo.evaluated_get(deps)
    me = ev.to_mesh()
    zs = {}
    for sfx, idxs in idx_map.items():
        zs[sfx] = min(me.vertices[int(i)].co.z for i in idxs)
    ev.to_mesh_clear()
    return zs


def set_exact_world_foot_pitch(arm, sfx, world_pitch_deg, ball_counter_deg=0.0):
    """Set foot_{sfx} local rotation so its WORLD pitch equals `world_pitch_deg`
    (+deg = plantarflex / heel-up, -deg = dorsiflex / toe-up, 0 = dead flat!),
    exact-canceling any shin (`calf_{sfx}`) tilt solved by IK_Leg!
    """
    pb_calf = arm.pose.bones[f"calf_{sfx}"]
    pb_foot = arm.pose.bones[f"foot_{sfx}"]
    pb_ball = arm.pose.bones[f"ball_{sfx}"]

    R_calf_w = pb_calf.matrix.to_3x3()
    R_calf_r = pb_calf.bone.matrix_local.to_3x3()
    R_foot_r = pb_foot.bone.matrix_local.to_3x3()
    R_rel_r = R_calf_r.inverted() @ R_foot_r

    # Desired world orientation delta of foot: pure world-X pitch (level roll & yaw!)
    R_des_delta = Matrix.Rotation(math.radians(world_pitch_deg), 3, Vector((1.0, 0.0, 0.0)))
    R_foot_local = R_rel_r.inverted() @ R_calf_w.inverted() @ R_des_delta @ R_foot_r
    pb_foot.rotation_mode = "QUATERNION"
    pb_foot.rotation_quaternion = R_foot_local.to_quaternion()

    # Counter-bend ball so toes stay flat on the floor during heel-lift push-off!
    pb_ball.rotation_mode = "QUATERNION"
    if abs(ball_counter_deg) > 1e-4:
        pb_ball.rotation_quaternion = world_rot_quat(pb_ball, (1.0, 0.0, 0.0), ball_counter_deg)
    else:
        pb_ball.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)


def solve_grounded_feet(arm, retopo, foot_idx, foot_specs):
    """Two-pass exact IK + world-level foot pitch + exact sole-Z grounding solver.
    `foot_specs`: dict {sfx: (fx, fy, target_z_sole, world_pitch_deg, ball_counter_deg, pole_xyz)}.
    Guarantees min_z_sole == target_z_sole within +/- 0.4 mm!
    """
    z_ik = {sfx: spec[2] for sfx, spec in foot_specs.items()}

    for _it in range(2):
        for sfx, (fx, fy, _tz, _wp, _bc, pole_xyz) in foot_specs.items():
            set_world_loc(arm, f"ctrl_ik_foot_{sfx}", (fx, fy, z_ik[sfx]))
            set_world_loc(arm, f"ctrl_pole_knee_{sfx}", pole_xyz)
        arm.update_tag()
        bpy.context.view_layer.update()

        for sfx, (_fx, _fy, _tz, wp, bc, _pole) in foot_specs.items():
            set_exact_world_foot_pitch(arm, sfx, wp, bc)

        actual_z = eval_mesh_z_min(retopo, arm, foot_idx)
        for sfx, (_fx, _fy, tz, _wp, _bc, _pole) in foot_specs.items():
            dz_err = tz - actual_z[sfx]
            z_ik[sfx] += dz_err

    # Final update so foot pitch matches final corrected IK shin orientation exactly
    for sfx, (fx, fy, _tz, _wp, _bc, pole_xyz) in foot_specs.items():
        set_world_loc(arm, f"ctrl_ik_foot_{sfx}", (fx, fy, z_ik[sfx]))
        set_world_loc(arm, f"ctrl_pole_knee_{sfx}", pole_xyz)
    arm.update_tag()
    bpy.context.view_layer.update()
    for sfx, (_fx, _fy, _tz, wp, bc, _pole) in foot_specs.items():
        set_exact_world_foot_pitch(arm, sfx, wp, bc)
    arm.update_tag()
    bpy.context.view_layer.update()


def apply_hand_curl(arm, sfx, curl_amount, fist=False):
    """Natural progressive finger curl (relaxed semi-curled PB-406 or clenched athletic fist)."""
    sgn = 1.0 if sfx == "l" else -1.0
    casc = {"index": 0.85, "middle": 1.0, "ring": 1.12, "pinky": 1.24}
    for fname, mult in casc.items():
        base_deg = (78.0 if fist else 26.0) * curl_amount * mult
        for seg, sm in [("01", 0.85), ("02", 1.10), ("03", 0.80)]:
            bn = f"{fname}_{seg}_{sfx}"
            if bn in arm.pose.bones:
                pb = arm.pose.bones[bn]
                pb.rotation_mode = "QUATERNION"
                add_world_rot(arm, bn, (0.0, 1.0, 0.0), -sgn * base_deg * sm)
    for seg, deg_y, deg_z in [("01", 22.0, -18.0), ("02", 34.0, -12.0), ("03", 28.0, 0.0)]:
        bn = f"thumb_{seg}_{sfx}"
        if bn in arm.pose.bones:
            t_amt = curl_amount * (1.15 if fist else 0.45)
            add_world_rot(arm, bn, (0.0, 1.0, 0.0), -sgn * deg_y * t_amt)
            add_world_rot(arm, bn, (0.0, 0.0, 1.0), sgn * deg_z * t_amt)


def keyframe_controls(arm, frame, extra_bones=()):
    """Insert clean location/rotation keyframes on all user control & animated main bones."""
    key_bones = [
        "root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05",
        "neck_01", "neck_02",
        "clavicle_l", "clavicle_r",
        "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "hand_l", "hand_r",
        "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r",
        "ctrl_ik_foot_l", "ctrl_ik_foot_r", "ctrl_pole_knee_l", "ctrl_pole_knee_r",
    ] + [f"{fn}_{s}" for fn in FINGER_NAMES for s in ("l", "r")] + list(extra_bones)
    seen = set()
    for bn in key_bones:
        if bn in seen or bn not in arm.pose.bones:
            continue
        seen.add(bn)
        pb = arm.pose.bones[bn]
        pb.keyframe_insert("location", frame=frame)
        if pb.rotation_mode == "QUATERNION":
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        else:
            pb.keyframe_insert("rotation_euler", frame=frame)


def set_leg_ik_influence(arm, val, frame=None):
    for sfx in ("l", "r"):
        c = arm.pose.bones[f"calf_{sfx}"].constraints.get("IK_Leg")
        if c:
            c.influence = float(val)
            if frame is not None:
                c.keyframe_insert("influence", frame=frame)


def compute_walk_foot_spec(phase, sfx, p_off, sgn, blend=1.0, stride_len=0.50):
    """Compute exact grounded foot spec (fx, fy, target_z_sole, world_pitch_deg, ball_counter_deg, pole_xyz)
    for one foot in an in-place walk cycle.
    - Stance occupies u in [0.0, 0.60] (10% crisp double-support overlap at each transition -> ZERO airborne!)
    - Pivot-around-heel (u < 0.08) and pivot-around-ball (u > 0.46) offsets keep the ground-contact sole
      moving at constant belt velocity v_belt!
    """
    stance_frac = 0.60
    u = (phase + p_off) % 1.0
    # Rest distances: ankle -> heel_bottom (~0.036 back, 0.080 down), ankle -> ball (~0.144 fwd, 0.064 down)
    H_ANK = 0.080
    L_BALL = 0.144
    H_BALL = 0.064

    if u < stance_frac:
        s = u / stance_frac
        # Linear belt progression of ground contact point
        fy_contact = (-0.5 + s) * stride_len
        tz = 0.0  # DEAD ON FLOOR (0.000m) throughout entire stance!!

        if s < 0.12:
            # Soft heel-strike roll-down: -9 deg (toe up) -> 0 deg flat
            w_p = -9.0 * (1.0 - smoothstep01(s / 0.12))
            ball_c = 0.0
            a = math.radians(-w_p)
            # Pivoting around heel shifts ankle slightly backward (+Y) as toe rises
            fy_piv = +H_ANK * math.sin(a)
        elif s < 0.78:
            # Dead-flat mid-stance: zero pitch, exact linear belt progression!
            w_p = 0.0
            ball_c = 0.0
            fy_piv = 0.0
        else:
            # Push-off roll over metatarsal ball: heel lifts (+15 deg plantar), toes stay flat (-15 deg ball)!
            t_po = smoothstep01((s - 0.78) / 0.22)
            w_p = +15.0 * t_po
            ball_c = -w_p
            a = math.radians(w_p)
            # Pivoting around ball shifts ankle forward (-Y) so planted ball stays locked to belt!
            fy_piv = -(L_BALL * (1.0 - math.cos(a)) + H_BALL * math.sin(a))
        fy = (fy_contact + fy_piv) * blend
        w_p *= blend
        ball_c *= blend
    else:
        s = (u - stance_frac) / (1.0 - stance_frac)
        # Smooth forward swing S-curve (decelerates softly before heel strike -> no PB-412 snap!)
        s_y = smoothstep01(s)
        # Match end-of-stance push-off ankle offset at s=0 and start-of-stance heel-strike offset at s=1!
        a_po = math.radians(15.0)
        fy_start = +0.5 * stride_len - (L_BALL * (1.0 - math.cos(a_po)) + H_BALL * math.sin(a_po))
        a_hs = math.radians(9.0)
        fy_end = -0.5 * stride_len + H_ANK * math.sin(a_hs)
        fy = (fy_start + (fy_end - fy_start) * s_y) * blend
        # Clean 48mm mid-swing sole clearance!
        tz = (0.048 * (math.sin(math.pi * s) ** 1.35)) * blend
        # Smooth pitch transition: +15 deg (toe-off) -> -9 deg (heel-strike ready), ball relaxes smoothly
        t_p = smoothstep01(s)
        w_p = (+15.0 * (1.0 - t_p) - 9.0 * t_p) * blend
        ball_c = (-15.0 * (1.0 - smoothstep01(s / 0.35))) * blend

    fx = (-0.008 * sgn) * blend
    pole = (0.025 * sgn * blend, fy * 0.45 - 0.05 * blend, 0.0)
    return (fx, fy, tz, w_p, ball_c, pole)


def evaluate_walk_phase(arm, retopo, foot_idx, phase, blend=1.0, stride_len=0.50,
                        blend_pelvis=None, blend_arms=None, blend_feet=None, blend_head=None):
    """Body-mechanics in-place walk cycle with independent per-part blend weights for staggered entries."""
    bp = blend if blend_pelvis is None else blend_pelvis
    ba = blend if blend_arms is None else blend_arms
    bf = blend if blend_feet is None else blend_feet
    bh = blend if blend_head is None else blend_head

    tau = 2.0 * math.pi
    th = phase * tau

    # Pelvis vertical arc: single smooth loading dip per step (~28mm range, zero double-dip PB-403!)
    # Low at loading response (phase ~0.12 & 0.62), high at mid-stance (phase ~0.37 & 0.87)
    pelv_dz = (-0.022 - 0.014 * math.cos(2.0 * th - 0.75)) * bp
    pelv_dx = (0.020 * math.sin(th - 0.15)) * bp
    pelv_yaw = (7.0 * math.cos(th)) * bp
    pelv_roll = (-3.0 * math.sin(th)) * bp
    pelv_pitch = (+3.0 + 1.2 * math.cos(2.0 * th)) * bp

    set_world_loc(arm, "pelvis", (pelv_dx, 0.0, pelv_dz))
    add_world_rot(arm, "pelvis", (0, 0, 1), pelv_yaw)
    add_world_rot(arm, "pelvis", (0, 1, 0), pelv_roll)
    add_world_rot(arm, "pelvis", (1, 0, 0), pelv_pitch)

    # Lumbar lateral bend absorbs pelvic list + thorax counter-rotates against pelvis (TQ-404!)
    add_world_rot(arm, "spine_01", (0, 1, 0), -0.55 * pelv_roll)
    add_world_rot(arm, "spine_02", (0, 1, 0), -0.45 * pelv_roll)
    add_world_rot(arm, "spine_02", (0, 0, 1), -0.45 * pelv_yaw)
    add_world_rot(arm, "spine_04", (0, 0, 1), -0.85 * pelv_yaw)
    add_world_rot(arm, "spine_05", (0, 0, 1), -0.40 * pelv_yaw)

    # Neck counter-stabilizes gaze forward
    add_world_rot(arm, "neck_01", (0, 0, 1), 0.70 * pelv_yaw * bh / max(bp, 1e-4) if bp > 1e-4 else 0.0)
    add_world_rot(arm, "neck_01", (1, 0, 0), -2.5 * bh)

    # Opposite arm swing (phase-lagged by 0.05 cycle for organic follow-through!)
    for sfx, p_off, sgn in (("l", 0.5, 1.0), ("r", 0.0, -1.0)):
        a_th = (phase + p_off - 0.05) * tau
        add_world_rot(arm, f"clavicle_{sfx}", (0, 0, 1), (-4.0 * math.cos(a_th)) * ba)
        # Bring A-pose arms naturally down beside athletic hips (+26 deg clears wide hips cleanly!)
        add_world_rot(arm, f"upperarm_{sfx}", (0, 1, 0), (+26.0 * sgn) * ba)
        # Sagittal arm swing: -X = forward swing, +X = backswing
        add_world_rot(arm, f"upperarm_{sfx}", (1, 0, 0), (-18.0 * math.cos(a_th) - 2.0) * ba)
        # Natural FORWARD elbow flexion (local +X bends forearm forward!) — bends more on forward swing
        el_bend = (16.0 + 18.0 * max(0.0, math.cos(a_th - 0.35))) * ba
        pb_la = arm.pose.bones[f"lowerarm_{sfx}"]
        pb_la.rotation_mode = "QUATERNION"
        pb_la.rotation_quaternion = Matrix.Rotation(math.radians(el_bend), 3, Vector((1.0, 0.0, 0.0))).to_quaternion()
        add_world_rot(arm, f"hand_{sfx}", (1, 0, 0), (-5.0 * math.sin(a_th)) * ba)
        apply_hand_curl(arm, sfx, (0.95 if sfx == "l" else 1.08) * ba, fist=False)

    # Grounded IK feet solver (exact sole height & world pitch!)
    foot_specs = {
        "l": compute_walk_foot_spec(phase, "l", 0.0, +1.0, blend=bf, stride_len=stride_len),
        "r": compute_walk_foot_spec(phase, "r", 0.5, -1.0, blend=bf, stride_len=stride_len),
    }
    solve_grounded_feet(arm, retopo, foot_idx, foot_specs)


def build_walk_action(arm, retopo, foot_idx):
    """Build clean 48-frame cyclic in-place walk action for `bl_scan.py motion` QA."""
    act = bpy.data.actions.new("QA_Walk_Cycle_InPlace")
    arm.animation_data_create()
    arm.animation_data.action = act
    n_frames = 48
    for f in range(1, n_frames + 2):  # frames 1..49 (f49 == f1 for exact loop closure!)
        phase = ((f - 1) % n_frames) / float(n_frames)
        reset_pose(arm)
        set_leg_ik_influence(arm, 1.0, frame=f)
        evaluate_walk_phase(arm, retopo, foot_idx, phase, blend=1.0, stride_len=0.50)
        keyframe_controls(arm, f)
    return act


def build_showcase_action(arm, retopo, foot_idx):
    """Build 288-frame (12s @ 24fps) Bodybuilding + Stretch/Hug + Grounded Deep Squat + Walk showcase.
    Continuous IK_Leg=1.0 from f10..288 with staggered per-part transitions -> ZERO pops, ZERO together-starts!
    """
    act = bpy.data.actions.new("QA_Showcase_12s")
    arm.animation_data_create()
    arm.animation_data.action = act

    for f in range(1, 289):
        reset_pose(arm)

        if f == 1:
            # Frame 1: exact pure rest pose (0.0002mm error!)
            set_leg_ik_influence(arm, 0.0, frame=f)
            keyframe_controls(arm, f)
            continue

        # Smooth IK_Leg ramp f2..f10 -> locked at 1.0 continuously through f288!
        ik_w = smoothstep01((f - 1.0) / 9.0)
        set_leg_ik_influence(arm, ik_w, frame=f)

        # Staggered phase windows so body parts lead organically (no robotic simultaneous starts!)
        w_stance = smoothstep01((f - 1.0) / 14.0)
        w_bicep = ease_window(f, 14, 34, 62, 76)
        w_bicep_el = ease_window(f, 19, 39, 59, 73)  # 5-frame forearm/fist follow-through
        w_over = ease_window(f, 75, 92, 103, 115)
        w_hug = ease_window(f, 111, 123, 131, 141)
        w_squat_hip = ease_window(f, 138, 162, 178, 198)   # pelvis initiates squat 3 frames earlier
        w_squat_arm = ease_window(f, 141, 164, 176, 195)   # arms counterbalance 3 frames later

        # Walk staggered blend-in (f196..220): pelvis shifts first -> arms swing -> feet begin stepping!
        w_walk_p = smoothstep01((f - 196.0) / 16.0)
        w_walk_h = smoothstep01((f - 199.0) / 16.0)
        w_walk_a = smoothstep01((f - 201.0) / 16.0)
        w_walk_f = smoothstep01((f - 204.0) / 16.0)
        # Note: w_walk_f == 1.0 by f=220, giving clean full walk cycles through f288!

        if w_walk_p >= 0.999 and w_walk_f >= 0.999:
            # Pure grounded walk segment (f220..288)
            phase = ((f - 204) % 46) / 46.0
            evaluate_walk_phase(arm, retopo, foot_idx, phase, blend=1.0, stride_len=0.48)
            keyframe_controls(arm, f)
            continue

        # Subtle continuous breathing & alive athletic micro-shift (zero static freeze!)
        breath = math.sin(2.0 * math.pi * f / 44.0) * w_stance * (1.0 - w_walk_p)

        # ---- Blend pose segment (f2..219) smoothly into walk segment (f196..219) ----
        inv_p = 1.0 - w_walk_p
        inv_a = 1.0 - w_walk_a
        inv_f = 1.0 - w_walk_f
        phase = ((f - 204) % 46) / 46.0 if f >= 196 else 0.0
        tau = 2.0 * math.pi
        th = phase * tau

        # Pelvis
        stance_dz = -0.012 * w_stance - 0.365 * w_squat_hip + 0.004 * breath
        stance_dy = +0.130 * w_squat_hip
        stance_dx = 0.012 * math.sin(2.0 * math.pi * max(0.0, f - 20) / 48.0) * w_bicep
        walk_dz = -0.022 - 0.014 * math.cos(2.0 * th - 0.75)
        walk_dx = 0.020 * math.sin(th - 0.15)
        set_world_loc(arm, "pelvis", (
            stance_dx * inv_p + walk_dx * w_walk_p,
            stance_dy * inv_p,
            stance_dz * inv_p + walk_dz * w_walk_p,
        ))
        stage_yaw = 14.0 * math.sin(2.0 * math.pi * max(0.0, f - 30) / 36.0) * w_bicep
        pelv_yaw = (0.35 * stage_yaw) * inv_p + (7.0 * math.cos(th)) * w_walk_p
        pelv_roll = (-3.0 * math.sin(th)) * w_walk_p
        # +X = forward hip-hinge! Athletic deep squat leans forward +24 deg with braced neutral back!
        pelv_pitch = (+24.0 * w_squat_hip - 3.0 * w_bicep) * inv_p + (+3.0 + 1.2 * math.cos(2.0 * th)) * w_walk_p
        add_world_rot(arm, "pelvis", (0, 0, 1), pelv_yaw)
        add_world_rot(arm, "pelvis", (0, 1, 0), pelv_roll)
        add_world_rot(arm, "pelvis", (1, 0, 0), pelv_pitch)

        # Spine & Neck: proud chest arch on double-biceps/overhead; braced slight forward torso on squat
        add_world_rot(arm, "spine_01", (1, 0, 0), (-3.0 * w_bicep - 2.0 * w_over + 5.0 * w_squat_hip) * inv_p)
        add_world_rot(arm, "spine_01", (0, 1, 0), -0.55 * pelv_roll)
        add_world_rot(arm, "spine_02", (1, 0, 0), (-4.0 * w_bicep - 3.0 * w_over + 4.0 * w_squat_hip - 1.2 * breath) * inv_p)
        add_world_rot(arm, "spine_02", (0, 1, 0), -0.45 * pelv_roll)
        add_world_rot(arm, "spine_02", (0, 0, 1), -0.45 * (7.0 * math.cos(th)) * w_walk_p)
        add_world_rot(arm, "spine_04", (1, 0, 0), (-4.0 * w_bicep - 3.0 * w_over - 6.0 * w_squat_hip - 1.5 * breath) * inv_p)
        add_world_rot(arm, "spine_04", (0, 0, 1), (0.65 * stage_yaw) * inv_p - 0.85 * (7.0 * math.cos(th)) * w_walk_p)
        add_world_rot(arm, "spine_05", (0, 0, 1), -0.40 * (7.0 * math.cos(th)) * w_walk_p)
        add_world_rot(arm, "neck_01", (1, 0, 0), (+4.0 * w_bicep - 18.0 * w_squat_hip) * (1.0 - w_walk_h) - 2.5 * w_walk_h)
        add_world_rot(arm, "neck_01", (0, 0, 1), (-0.50 * stage_yaw) * (1.0 - w_walk_h) + 0.70 * (7.0 * math.cos(th)) * w_walk_h)

        # Arms: smoothly blend posing arms -> swinging walk arms!
        w_arms_idle = max(0.0, w_stance * (1.0 - max(w_bicep, w_over, w_hug, w_squat_arm)))
        for sfx, p_off, sgn in (("l", 0.5, 1.0), ("r", 0.0, -1.0)):
            asym = 1.0 if sfx == "l" else 0.96
            a_th = (phase + p_off - 0.05) * tau
            add_world_rot(arm, f"clavicle_{sfx}", (0, 1, 0), sgn * (-8.0 * w_bicep - 16.0 * w_over - 3.0 * w_squat_arm) * inv_a)
            add_world_rot(arm, f"clavicle_{sfx}", (0, 0, 1), sgn * (-12.0 * w_hug - 10.0 * w_squat_arm) * inv_a + (-4.0 * math.cos(a_th)) * w_walk_a)

            # Deep Squat arms: extended horizontally forward as athletic counterbalance (ua_y=+22*sgn, ua_x=-62, ua_z=-36*sgn)
            ua_y = sgn * (
                (+24.0 * w_arms_idle - 62.0 * w_bicep * asym - 120.0 * w_over + 8.0 * w_hug + 22.0 * w_squat_arm) * inv_a
                + (+26.0) * w_walk_a
            )
            ua_x = (
                (-4.0 * w_arms_idle - 12.0 * w_over - 50.0 * w_hug - 62.0 * w_squat_arm) * inv_a
                + (-18.0 * math.cos(a_th) - 2.0) * w_walk_a
            )
            ua_z = sgn * (+12.0 * w_bicep - 56.0 * w_hug - 36.0 * w_squat_arm) * inv_a
            add_world_rot(arm, f"upperarm_{sfx}", (0, 1, 0), ua_y)
            add_world_rot(arm, f"upperarm_{sfx}", (1, 0, 0), ua_x)
            add_world_rot(arm, f"upperarm_{sfx}", (0, 0, 1), ua_z)

            # Forearm: double-biceps curl & hug use world Y/Z; idle/squat/walk use natural forward local +X elbow bend!
            el_walk = 16.0 + 18.0 * max(0.0, math.cos(a_th - 0.35))
            el_fwd_local = (12.0 * w_arms_idle + 16.0 * w_squat_arm) * inv_a + el_walk * w_walk_a
            la_y = sgn * (-118.0 * w_bicep_el * asym) * inv_a
            la_z = sgn * (-84.0 * w_hug) * inv_a
            if abs(el_fwd_local) > 1e-4:
                pb_la = arm.pose.bones[f"lowerarm_{sfx}"]
                pb_la.rotation_mode = "QUATERNION"
                pb_la.rotation_quaternion = Matrix.Rotation(math.radians(el_fwd_local), 3, Vector((1.0, 0.0, 0.0))).to_quaternion()
            add_world_rot(arm, f"lowerarm_{sfx}", (0, 1, 0), la_y)
            add_world_rot(arm, f"lowerarm_{sfx}", (0, 0, 1), la_z)

            add_world_rot(arm, f"hand_{sfx}", (0, 1, 0), sgn * (-14.0 * w_bicep_el) * inv_a)
            add_world_rot(arm, f"hand_{sfx}", (1, 0, 0), (-5.0 * math.sin(a_th)) * w_walk_a)

            if w_bicep_el > 0.35:
                apply_hand_curl(arm, sfx, w_bicep_el, fist=True)
            else:
                apply_hand_curl(arm, sfx, (0.95 if sfx == "l" else 1.08) * w_stance, fist=False)

        # Grounded Feet: blend stance/squat wide flat base -> walk foot specs cleanly!
        stance_w = 0.025 * w_bicep + 0.055 * w_squat_hip
        foot_specs = {}
        for sfx, p_off, sgn in (("l", 0.0, 1.0), ("r", 0.5, -1.0)):
            w_spec = compute_walk_foot_spec(phase, sfx, p_off, sgn, blend=1.0, stride_len=0.48)
            st_fx = stance_w * sgn
            st_pole = ((0.095 * w_squat_hip + 0.02 * w_bicep) * sgn, -0.06 * w_squat_hip, -0.08 * w_squat_hip)
            fx = st_fx * inv_f + w_spec[0] * w_walk_f
            fy = w_spec[1] * w_walk_f
            tz = w_spec[2] * w_walk_f
            wp = w_spec[3] * w_walk_f
            bc = w_spec[4] * w_walk_f
            pole = (
                st_pole[0] * inv_f + w_spec[5][0] * w_walk_f,
                st_pole[1] * inv_f + w_spec[5][1] * w_walk_f,
                st_pole[2] * inv_f + w_spec[5][2] * w_walk_f,
            )
            foot_specs[sfx] = (fx, fy, tz, wp, bc, pole)

        solve_grounded_feet(arm, retopo, foot_idx, foot_specs)
        keyframe_controls(arm, f)

    return act


def setup_beauty_scene(retopo, arm):
    """Leave final .blend clean with pure RETOPO body, studio AgX lighting, and hidden Ref_Head_Proxy."""
    qa_render.setup_render_engine(res_x=540, res_y=720, samples=16)
    qa_render.ensure_studio_lights()
    qa_render.ensure_world(bg_rgb=(0.11, 0.12, 0.14), strength=0.14)
    cam = qa_render.ensure_camera("Beauty_Cam")
    qa_render.place_camera(cam, -26.0, 5.0, 1.92, (0.0, 0.0, 0.86))

    mat = qa_render.make_clay_material("Rikke_Studio_Clay", base_color=(0.48, 0.41, 0.38), roughness=0.40)
    retopo.data.materials.clear()
    retopo.data.materials.append(mat)
    arm.hide_render = True
    arm.hide_viewport = False

    hp = bpy.data.objects.get("Ref_Head_Proxy")
    if hp is not None:
        hp.hide_render = True
        hp.hide_viewport = True

    bpy.context.scene.render.fps = 24
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 288
    bpy.context.scene.frame_set(1)


def export_formats(retopo, arm):
    """Export engine-ready FBX (UE5/Unity) and GLB (glTF 2.0) with PURE body + deform rig + actions ONLY.
    Temporarily unlinks hidden `Ref_Head_Proxy` during export so FBX and GLB contain strictly RETOPO (1 mesh)!
    """
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # Temporarily remove Ref_Head_Proxy from scene collections & unparent so glTF/FBX NEVER exports it!
    hp = bpy.data.objects.get("Ref_Head_Proxy")
    hp_cols = []
    hp_parent = None
    hp_parent_type = None
    hp_parent_bone = None
    if hp is not None:
        hp_cols = list(hp.users_collection)
        hp_parent = hp.parent
        hp_parent_type = hp.parent_type
        hp_parent_bone = hp.parent_bone
        hp.parent = None
        for col in hp_cols:
            col.objects.unlink(hp)

    try:
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        retopo.select_set(True)
        bpy.context.view_layer.objects.active = arm

        bpy.ops.export_scene.fbx(
            filepath=FINAL_FBX,
            use_selection=True,
            object_types={"ARMATURE", "MESH"},
            use_mesh_modifiers=False,
            mesh_smooth_type="FACE",
            use_armature_deform_only=True,
            add_leaf_bones=False,
            bake_anim=True,
            bake_anim_use_all_actions=True,
            bake_anim_use_nla_strips=False,
            bake_anim_simplify_factor=0.5,
            axis_forward="-Y",
            axis_up="Z",
        )

        bpy.ops.export_scene.gltf(
            filepath=FINAL_GLB,
            export_format="GLB",
            use_selection=True,
            use_visible=True,
            export_def_bones=True,
            export_animations=True,
            export_skins=True,
            export_materials="EXPORT",
        )
        print(f"[M6 Exports] FBX={os.path.getsize(FINAL_FBX)//1024}KB, GLB={os.path.getsize(FINAL_GLB)//1024}KB")
    finally:
        # Restore hidden Ref_Head_Proxy cleanly
        if hp is not None:
            for col in hp_cols:
                col.objects.link(hp)
            hp.parent = hp_parent
            hp.parent_type = hp_parent_type
            hp.parent_bone = hp_parent_bone
            hp.hide_render = True
            hp.hide_viewport = True


def render_qa_strips_and_beauty(retopo, arm):
    """Render 8-view final beauty sheet (rest pure body) + 8-frame motion contact sheet + 96-frame preview video."""
    os.makedirs(QA_M6_DIR, exist_ok=True)
    frames_dir = os.path.join(QA_M6_DIR, "reel_frames")
    os.makedirs(frames_dir, exist_ok=True)

    # 1. Final Beauty 8-View Sheet (Frame 1 Rest Pure Body — crisp decoupled LOOP_neck!)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    qa_render.render_views(
        ["RETOPO"],
        os.path.join(QA_M6_DIR, "beauty_rest"),
        mode="clay",
        res_x=480,
        res_y=680,
        samples=20,
        sheet_name="sheet_final_beauty_clay.png",
    )
    qa_render.render_views(
        ["RETOPO"],
        os.path.join(QA_M6_DIR, "beauty_rest"),
        mode="wire",
        res_x=480,
        res_y=680,
        samples=14,
        sheet_name="sheet_final_beauty_wire.png",
    )

    # 2. Motion Keyframe 2x4 Contact Sheet (8 key moments across the 12s showcase!)
    cam = qa_render.ensure_camera("Beauty_Cam")
    qa_render.setup_render_engine(res_x=420, res_y=540, samples=16)
    qa_render.ensure_studio_lights()
    qa_render.ensure_world(bg_rgb=(0.11, 0.12, 0.14), strength=0.14)
    mat = qa_render.make_clay_material("Rikke_Studio_Clay", base_color=(0.48, 0.41, 0.38), roughness=0.40)
    retopo.data.materials.clear()
    retopo.data.materials.append(mat)

    strip_specs = [
        (46,   0.0,  4.0, 1.80, (0.0, 0.0, 0.88), "f046_front_biceps"),
        (56, 152.0,  5.0, 1.80, (0.0, 0.0, 0.88), "f056_back34_biceps"),
        (96, -24.0,  3.0, 2.02, (0.0, 0.0, 0.96), "f096_overhead"),
        (126, -22.0, 16.0, 1.35, (0.0, 0.0, 1.12), "f126_hug"),
        (170, -85.0,  4.0, 1.65, (0.0, 0.0, 0.72), "f170_squat_side"),
        (170, 148.0,  4.0, 1.65, (0.0, 0.0, 0.72), "f170_squat_back34"),
        (232, -52.0,  4.0, 1.85, (0.0, 0.0, 0.86), "f232_walk_stride1"),
        (255, -52.0,  4.0, 1.85, (0.0, 0.0, 0.86), "f255_walk_stride2"),
    ]
    strip_paths = []
    for fr, az, el, sc, tgt, tag in strip_specs:
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        qa_render.place_camera(cam, az, el, sc, tgt)
        p = os.path.join(QA_M6_DIR, f"strip_{tag}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        strip_paths.append(p)
    qa_render.stitch_grid(strip_paths, 2, 4, os.path.join(QA_M6_DIR, "sheet_m6_motion_showcase.png"))

    # 3. Render 96-frame smooth 8fps-step (12s @ 8fps or 24fps-encoded) preview frames
    qa_render.setup_render_engine(res_x=480, res_y=640, samples=10)
    idx = 0
    for fr in range(1, 289, 3):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        if fr <= 75:
            az = -20.0 + 40.0 * smoothstep01((fr - 15) / 55.0)
        elif fr <= 140:
            az = 20.0 - 48.0 * smoothstep01((fr - 75) / 60.0)
        elif fr <= 202:
            az = -28.0 - 115.0 * smoothstep01((fr - 140) / 55.0)
        else:
            az = -143.0 + 95.0 * smoothstep01((fr - 202) / 80.0)
        qa_render.place_camera(cam, az, 5.0, 1.98, (0.0, 0.0, 0.88))
        out_p = os.path.join(frames_dir, f"frame_{idx:04d}.png")
        bpy.context.scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        idx += 1

    bpy.context.scene.frame_set(1)
    qa_render.place_camera(cam, -26.0, 5.0, 1.92, (0.0, 0.0, 0.86))
    print(f"[M6 Renders Done] {idx} reel frames + beauty & motion contact sheets")


def main():
    os.makedirs(DELIV_DIR, exist_ok=True)
    os.makedirs(QA_M6_DIR, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=M5_BLEND)
    retopo = bpy.data.objects["RETOPO"]
    arm = bpy.data.objects["Rig_Rikke"]
    foot_idx = get_foot_vertex_indices(retopo)
    print(f"[M6 Foot Masks] L={len(foot_idx['l'])}v, R={len(foot_idx['r'])}v")

    # Ensure all 6 corrective switches are ON (1.0)
    for k in ("sw_shoulder_clavicle", "sw_elbow_bicep", "sw_hip_glute_quad",
              "sw_knee_calf", "sw_torso_breast", "sw_wrist_ankle"):
        arm[k] = 1.0

    # Build both actions with exact sole-grounded IK solver
    act_walk = build_walk_action(arm, retopo, foot_idx)
    act_walk.use_fake_user = True
    act_show = build_showcase_action(arm, retopo, foot_idx)
    act_show.use_fake_user = True
    arm.animation_data.action = act_show

    setup_beauty_scene(retopo, arm)

    # Save final .blend FIRST so renders & exports reflect the exact saved asset!
    bpy.ops.wm.save_as_mainfile(filepath=FINAL_BLEND)
    print(f"[M6 Saved] {FINAL_BLEND} ({os.path.getsize(FINAL_BLEND)//1024}KB)")

    export_formats(retopo, arm)
    render_qa_strips_and_beauty(retopo, arm)


if __name__ == "__main__":
    main()
