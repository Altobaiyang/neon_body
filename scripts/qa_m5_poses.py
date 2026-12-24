"""Render multi-angle studio clay + wireframe + switch-ON/OFF QA sheets for Milestone 5."""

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
OUT_DIR = os.path.join(REPO_DIR, "qa", "m5", "poses")

SWITCH_PROPS = [
    "sw_shoulder_clavicle",
    "sw_elbow_bicep",
    "sw_hip_glute_quad",
    "sw_knee_calf",
    "sw_torso_breast",
    "sw_wrist_ankle",
]


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)


def set_world_rot(arm, bone_name, axis_xyz, deg):
    """Apply clean rotation around a world-space axis (multiplies current bone pose)."""
    pb = arm.pose.bones[bone_name]
    pb.rotation_mode = "QUATERNION"
    R_rest = pb.bone.matrix_local.to_3x3()
    R_w = Matrix.Rotation(math.radians(deg), 3, Vector(axis_xyz).normalized())
    R_loc = R_rest.inverted() @ R_w @ R_rest
    q_add = R_loc.to_quaternion()
    pb.rotation_quaternion = pb.rotation_quaternion @ q_add


def apply_pose(arm, pose_name):
    reset_pose(arm)
    if pose_name == "double_biceps":
        # Classic Bodybuilding Front/Back Double-Biceps: upperarms abducted slightly above horizontal,
        # external rotation, forearms curled 125 deg upward, slight ribcage proud arch & athletic stance
        set_world_rot(arm, "clavicle_l", (0, 1, 0), -8)
        set_world_rot(arm, "clavicle_r", (0, 1, 0), +8)
        set_world_rot(arm, "upperarm_l", (0, 1, 0), -62)
        set_world_rot(arm, "upperarm_r", (0, 1, 0), +62)
        set_world_rot(arm, "upperarm_l", (0, 0, 1), +12)
        set_world_rot(arm, "upperarm_r", (0, 0, 1), -12)
        set_world_rot(arm, "lowerarm_l", (0, 1, 0), -118)
        set_world_rot(arm, "lowerarm_r", (0, 1, 0), +118)
        set_world_rot(arm, "spine_02", (1, 0, 0), +6)
        set_world_rot(arm, "spine_04", (1, 0, 0), +6)
        set_world_rot(arm, "thigh_l", (0, 1, 0), -10)
        set_world_rot(arm, "thigh_r", (0, 1, 0), +10)
        set_world_rot(arm, "thigh_l", (0, 0, 1), +12)
        set_world_rot(arm, "thigh_r", (0, 0, 1), -12)
    elif pose_name == "deep_squat":
        # Deep Squat: hip flex 112 deg, mild abduction 14 deg, knee flex 132 deg, ankle dorsiflex 28 deg
        set_world_rot(arm, "pelvis", (1, 0, 0), -18)
        set_world_rot(arm, "spine_01", (1, 0, 0), -6)
        set_world_rot(arm, "spine_02", (1, 0, 0), -6)
        set_world_rot(arm, "thigh_l", (1, 0, 0), -106)
        set_world_rot(arm, "thigh_r", (1, 0, 0), -106)
        set_world_rot(arm, "thigh_l", (0, 1, 0), -16)
        set_world_rot(arm, "thigh_r", (0, 1, 0), +16)
        set_world_rot(arm, "calf_l", (1, 0, 0), +132)
        set_world_rot(arm, "calf_r", (1, 0, 0), +132)
        set_world_rot(arm, "foot_l", (1, 0, 0), -25)
        set_world_rot(arm, "foot_r", (1, 0, 0), -25)
        # Arms forward counterbalance
        set_world_rot(arm, "upperarm_l", (1, 0, 0), -72)
        set_world_rot(arm, "upperarm_r", (1, 0, 0), -72)
        set_world_rot(arm, "upperarm_l", (0, 0, 1), -38)
        set_world_rot(arm, "upperarm_r", (0, 0, 1), +38)
    elif pose_name == "high_kick":
        # High front kick (L leg 108 deg forward, slight knee soften 15 deg, R standing)
        set_world_rot(arm, "thigh_l", (1, 0, 0), -108)
        set_world_rot(arm, "calf_l", (1, 0, 0), +14)
        set_world_rot(arm, "foot_l", (1, 0, 0), +24)
        set_world_rot(arm, "thigh_r", (1, 0, 0), +8)
        set_world_rot(arm, "upperarm_l", (0, 1, 0), -42)
        set_world_rot(arm, "upperarm_r", (0, 1, 0), +42)
    elif pose_name == "overhead_reach":
        # High overhead stretch (155 deg elevation!)
        set_world_rot(arm, "clavicle_l", (0, 1, 0), -16)
        set_world_rot(arm, "clavicle_r", (0, 1, 0), +16)
        set_world_rot(arm, "upperarm_l", (0, 1, 0), -122)
        set_world_rot(arm, "upperarm_r", (0, 1, 0), +122)
        set_world_rot(arm, "upperarm_l", (1, 0, 0), -14)
        set_world_rot(arm, "upperarm_r", (1, 0, 0), -14)
    elif pose_name == "low_adduction_hug":
        # Cross-chest adduction / self-hug (tests PB-180, PB-181, PB-304, TQ-304 breast cleavage!)
        set_world_rot(arm, "upperarm_l", (1, 0, 0), -52)
        set_world_rot(arm, "upperarm_r", (1, 0, 0), -52)
        set_world_rot(arm, "upperarm_l", (0, 0, 1), -58)
        set_world_rot(arm, "upperarm_r", (0, 0, 1), +58)
        set_world_rot(arm, "lowerarm_l", (0, 0, 1), -88)
        set_world_rot(arm, "lowerarm_r", (0, 0, 1), +88)
    elif pose_name == "forward_bend":
        # Spine forward bend 48 deg + slight knee soften
        set_world_rot(arm, "spine_01", (1, 0, 0), -12)
        set_world_rot(arm, "spine_02", (1, 0, 0), -14)
        set_world_rot(arm, "spine_03", (1, 0, 0), -12)
        set_world_rot(arm, "spine_04", (1, 0, 0), -10)
        set_world_rot(arm, "thigh_l", (1, 0, 0), -15)
        set_world_rot(arm, "thigh_r", (1, 0, 0), -15)
        set_world_rot(arm, "calf_l", (1, 0, 0), +15)
        set_world_rot(arm, "calf_r", (1, 0, 0), +15)
    bpy.context.view_layer.update()


def set_switches(arm, val):
    for p in SWITCH_PROPS:
        arm[p] = float(val)
    bpy.context.view_layer.update()


def render_pose_views(arm, retopo, pose_name, views, res_x=420, res_y=520, samples=16):
    apply_pose(arm, pose_name)
    qa_render.setup_render_engine(res_x=res_x, res_y=res_y, samples=samples)
    qa_render.ensure_studio_lights()
    qa_render.ensure_world(bg_rgb=(0.12, 0.13, 0.15), strength=0.14)
    cam = qa_render.ensure_camera()
    mat = qa_render.make_clay_material()
    retopo.data.materials.clear()
    retopo.data.materials.append(mat)
    paths = []
    for vname, az, el, scale, tgt in views:
        qa_render.place_camera(cam, az, el, scale, tgt)
        p = os.path.join(OUT_DIR, f"{pose_name}_{vname}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    return paths


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=M5_BLEND)
    retopo = bpy.data.objects["RETOPO"]
    arm = bpy.data.objects["Rig_Rikke"]
    arm.hide_render = True
    arm.hide_viewport = False

    # Sheet 1: Bodybuilding Double-Biceps (Front, Front-3/4, Back, Back-3/4) + Overhead Reach (Front, Back, Side, Close-Axilla)
    set_switches(arm, 1.0)
    p1 = render_pose_views(arm, retopo, "double_biceps", [
        ("front",    0.0,   4.0, 1.35, (0.0, 0.0, 1.12)),
        ("front34", -35.0,  6.0, 1.35, (0.0, 0.0, 1.12)),
        ("back",   180.0,   4.0, 1.35, (0.0, 0.0, 1.12)),
        ("back34", 142.0,   6.0, 1.35, (0.0, 0.0, 1.12)),
    ])
    p2 = render_pose_views(arm, retopo, "overhead_reach", [
        ("front",    0.0,   2.0, 1.70, (0.0, 0.0, 1.25)),
        ("back",   180.0,   2.0, 1.70, (0.0, 0.0, 1.25)),
        ("side",   -88.0,   2.0, 1.70, (0.0, 0.0, 1.25)),
        ("axilla", -38.0, -14.0, 0.72, (0.14, 0.0, 1.30)),
    ])
    qa_render.stitch_grid(p1 + p2, 2, 4, os.path.join(OUT_DIR, "sheet_m5_upper_poses.png"))

    # Sheet 2: Deep Squat (Front, Side, Back, Low-Oblique) + High Kick (Front, Side, Back-3/4) + Low Hug (Front-High)
    p3 = render_pose_views(arm, retopo, "deep_squat", [
        ("front",    0.0,   6.0, 1.50, (0.0, 0.0, 0.80)),
        ("side",   -90.0,   4.0, 1.50, (0.0, 0.0, 0.80)),
        ("back",   180.0,   6.0, 1.50, (0.0, 0.0, 0.80)),
        ("low34",  145.0, -18.0, 1.15, (0.0, 0.0, 0.65)),
    ])
    p4 = render_pose_views(arm, retopo, "high_kick", [
        ("front",    0.0,   2.0, 1.70, (0.0, 0.0, 0.88)),
        ("side",   -90.0,   2.0, 1.70, (0.0, 0.0, 0.88)),
        ("back34", 142.0,  -8.0, 1.45, (0.0, 0.0, 0.85)),
    ])
    p5 = render_pose_views(arm, retopo, "low_adduction_hug", [
        ("front_hi", -22.0, 22.0, 0.95, (0.0, 0.0, 1.24)),
    ])
    qa_render.stitch_grid(p3 + p4 + p5, 2, 4, os.path.join(OUT_DIR, "sheet_m5_lower_and_hug.png"))

    # Sheet 3: Switch-OFF (0.0) vs Switch-ON (1.0) A/B Comparison (4 poses x 2 rows: Top=OFF, Bottom=ON)
    comp_specs = [
        ("double_biceps",    "front",   0.0,   4.0, 0.95, (0.0, 0.0, 1.22)),
        ("deep_squat",       "side",  -90.0,   4.0, 1.15, (0.0, 0.0, 0.72)),
        ("high_kick",        "side",  -90.0,   2.0, 1.15, (0.0, 0.0, 0.82)),
        ("low_adduction_hug","front", -18.0,  18.0, 0.85, (0.0, 0.0, 1.24)),
    ]
    row_off, row_on = [], []
    for sw_val, bucket, tag in [(0.0, row_off, "off"), (1.0, row_on, "on")]:
        set_switches(arm, sw_val)
        for pname, vn, az, el, sc, tgt in comp_specs:
            ps = render_pose_views(arm, retopo, pname, [(f"{tag}_{vn}", az, el, sc, tgt)], res_x=400, res_y=460, samples=14)
            bucket.extend(ps)
    qa_render.stitch_grid(row_off + row_on, 2, 4, os.path.join(OUT_DIR, "sheet_m5_switch_off_vs_on.png"))

    print("[M5 Pose Sheets Done]", OUT_DIR)


if __name__ == "__main__":
    main()
