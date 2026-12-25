#!/usr/bin/env python3
"""Render M0 Level-1 blockouts in Blender 5.2.6 (EEVEE) for:
  1) Standard orthographic 6 views (Rest Pose, Tier A & Tier B)
  2) Smartphone mirror-selfie perspective (f=26mm, z=1.20m, d=3.60m) RGBA views for photo overlays.
"""
import math
import os
import sys
import time
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
BLEND_PATH = os.path.join(REPO_DIR, "work", "v4", "m0_v4_blockout.blend")
RAW_DIR = os.path.join(REPO_DIR, "qa", "v4", "m0", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def setup_scene():
    scene = bpy.context.scene
    # Fast CPU Cycles (matches proven qa_render.py settings: ~1.5s/frame headless)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.10

    # Soft neutral studio world
    world = bpy.data.worlds.new("M0_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.14, 0.14, 0.16, 1.0)
        bg.inputs[1].default_value = 0.35

    # Studio 3-point lighting (key front-left-top, fill front-right, rim back)
    lights = [
        ("KeyLight", "AREA", (2.2, -3.0, 2.6), (0.0, 0.0, 1.0), 180.0, 1.8, (1.0, 0.97, 0.93)),
        ("FillLight", "AREA", (-2.6, -2.2, 1.6), (0.0, 0.0, 0.95), 75.0, 2.4, (0.88, 0.93, 1.0)),
        ("RimBack", "AREA", (-1.2, 3.2, 2.2), (0.0, 0.0, 1.0), 140.0, 1.6, (0.95, 0.97, 1.0)),
        ("RimFrontBack", "AREA", (1.8, 2.8, 1.4), (0.0, 0.0, 0.9), 85.0, 1.8, (1.0, 0.96, 0.92)),
    ]
    for lname, ltype, loc, target, energy, size, col in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    # Create studio clay material
    mat = bpy.data.materials.new("M0_Clay")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.68, 0.57, 0.50, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.52
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35

    # Camera
    cam_data = bpy.data.cameras.new("M0_Cam")
    cam_obj = bpy.data.objects.new("M0_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return scene, cam_obj, mat


def aim_camera(cam_obj, loc, target):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def hide_all_meshes():
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_render = True
            obj.hide_viewport = True


def render_view(scene, cam_obj, obj_name, out_path, res=(720, 1080),
                cam_type="ORTHO", ortho_scale=1.92, lens=26.0,
                loc=(0.0, -4.0, 0.85), target=(0.0, 0.0, 0.85), mat=None):
    hide_all_meshes()
    obj = bpy.data.objects[obj_name]
    obj.hide_render = False
    obj.hide_viewport = False
    if mat is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat

    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    cam_obj.data.type = cam_type
    if cam_type == "ORTHO":
        cam_obj.data.ortho_scale = ortho_scale
    else:
        cam_obj.data.lens = lens
        cam_obj.data.sensor_width = 36.0
        cam_obj.data.sensor_fit = "HORIZONTAL"
    aim_camera(cam_obj, loc, target)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)


def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene, cam_obj, mat = setup_scene()

    # 1. Orthographic 6 views for Tier A and Tier B (Rest Pose)
    # Using fixed ortho_scale=1.92 (width for portrait res 720x1080 -> vertical height = 1.92m when sensor_fit=VERTICAL)
    cam_obj.data.sensor_fit = "VERTICAL"
    z_mid = 0.85
    dist = 4.0
    ortho_views = [
        ("front", (0.0, -dist, z_mid)),
        ("back", (0.0, dist, z_mid)),
        ("left", (dist, 0.0, z_mid)),          # Viewer sees character's left side (front faces right? Wait: from +X looking -X: -Y is left, +Y is right)
        ("right", (-dist, 0.0, z_mid)),        # From -X looking +X: -Y (front) faces RIGHT (+screen X), matching 06_leopard!
        ("front34", (dist * 0.62, -dist * 0.78, z_mid)),
        ("back34", (-dist * 0.62, dist * 0.78, z_mid)),
    ]
    for tier_tag, obj_name in [("tierA", "Blockout_TierA_Rest"), ("tierB", "Blockout_TierB_Rest")]:
        for vname, loc in ortho_views:
            out_p = os.path.join(RAW_DIR, f"ortho_{tier_tag}_{vname}.png")
            cam_obj.data.sensor_fit = "VERTICAL"
            render_view(
                scene, cam_obj, obj_name, out_p,
                res=(540, 864), cam_type="ORTHO", ortho_scale=1.92,
                loc=loc, target=(0.0, 0.0, z_mid), mat=mat,
            )

    # 2. Smartphone mirror-selfie perspective views (f = 26mm equiv, z_cam = 1.20m, d = 3.60m)
    persp_d = 3.60
    persp_z = 1.20
    persp_target_z = 0.90
    for tier_tag, t_cap in [("tierA", "TierA"), ("tierB", "TierB")]:
        render_view(
            scene, cam_obj, f"Blockout_{t_cap}_CompareFront",
            os.path.join(RAW_DIR, f"persp_{tier_tag}_front.png"),
            res=(540, 720), cam_type="PERSP", lens=26.0,
            loc=(0.0, -persp_d, persp_z), target=(0.0, 0.0, persp_target_z), mat=mat,
        )
        render_view(
            scene, cam_obj, f"Blockout_{t_cap}_CompareSide",
            os.path.join(RAW_DIR, f"persp_{tier_tag}_side.png"),
            res=(540, 720), cam_type="PERSP", lens=26.0,
            loc=(-persp_d, 0.0, persp_z), target=(0.0, 0.0, persp_target_z), mat=mat,
        )
        # Back 3/4 matching 06_brown (face/chest left, glutes projecting RIGHT -> camera at +X, +Y looking toward origin)
        ang = math.radians(122.0)
        render_view(
            scene, cam_obj, f"Blockout_{t_cap}_CompareSide",
            os.path.join(RAW_DIR, f"persp_{tier_tag}_back34.png"),
            res=(540, 720), cam_type="PERSP", lens=26.0,
            loc=(+persp_d * math.sin(ang), -persp_d * math.cos(ang), persp_z),
            target=(0.0, 0.0, persp_target_z), mat=mat,
        )
        render_view(
            scene, cam_obj, f"Blockout_{t_cap}_CompareBack",
            os.path.join(RAW_DIR, f"persp_{tier_tag}_back.png"),
            res=(540, 720), cam_type="PERSP", lens=26.0,
            loc=(0.0, persp_d, persp_z), target=(0.0, 0.0, persp_target_z), mat=mat,
        )
        # Head pure left profile framed tightly (vertical ortho_scale=0.34 centered at z=1.582 -> exact chin-to-crown calibration!)
        cam_obj.data.sensor_fit = "VERTICAL"
        render_view(
            scene, cam_obj, f"Blockout_{t_cap}_Rest",
            os.path.join(RAW_DIR, f"persp_{tier_tag}_head_side.png"),
            res=(540, 720), cam_type="ORTHO", ortho_scale=0.34,
            loc=(1.40, 0.0, 1.582), target=(0.0, -0.008, 1.582), mat=mat,
        )

    print(f"[M0 Render] All raw renders completed in {time.time() - t0:.2f}s -> {RAW_DIR}")


if __name__ == "__main__":
    main()
