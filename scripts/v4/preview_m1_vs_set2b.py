#!/usr/bin/env python3
"""Fast 3.0 mm Level-2/3 preview & 1:1 orthographic overlay against Set 2B blueprint."""
import math
import os
import sys
import time
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from sdf_core import extract_vdb_arrays, taubin_smooth_arrays, mesh_from_arrays_fast
from m1_anatomy_sdf import make_m1_body_sdf


def render_preview():
    import bpy
    from mathutils import Vector

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    sdf_fn, joints = make_m1_body_sdf(include_level3_cuts=True)
    bbox = ((0.0, 0.56), (-0.22, 0.28), (-0.02, 1.73))
    pts, quads, tris, tiles = extract_vdb_arrays(sdf_fn, bbox, voxel_size=0.0032, symmetric_x=True)
    pts = taubin_smooth_arrays(pts, quads, tris, iterations=8, lam=0.45, mu=-0.47, lock_x0=True)
    obj = mesh_from_arrays_fast("M1_Preview_L3", pts, quads, tris, smooth_shade=True)
    print(f"[Preview] Extracted {len(pts)} verts, {len(quads)+len(tris)} faces ({tiles} tiles) in {time.time()-t0:.2f}s", flush=True)

    # Setup warm-beige ZBrush studio clay lighting matching Set 2B
    scene = bpy.context.scene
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
    scene.view_settings.exposure = -0.15

    world = bpy.data.worlds.new("ClayWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.12, 0.13, 0.15, 1.0)
        bg.inputs[1].default_value = 0.30

    lights = [
        ("Key", "AREA", (1.8, -3.2, 2.5), (0.0, 0.0, 0.92), 210.0, 1.6, (1.0, 0.96, 0.91)),
        ("Fill", "AREA", (-2.6, -2.0, 1.4), (0.0, 0.0, 0.88), 70.0, 2.2, (0.85, 0.91, 1.0)),
        ("BackKey", "AREA", (-1.8, 3.2, 2.4), (0.0, 0.0, 0.92), 195.0, 1.6, (1.0, 0.96, 0.91)),
        ("SideKey", "AREA", (3.0, -0.8, 2.1), (0.0, 0.0, 0.92), 130.0, 1.5, (1.0, 0.97, 0.93)),
    ]
    for lname, ltype, loc, tgt, energy, size, col in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    mat = bpy.data.materials.new("WarmClay")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.56, 0.45, 0.37, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.44
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.42
    obj.data.materials.append(mat)

    cam_d = bpy.data.cameras.new("Cam")
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    cam_d.type = "ORTHO"
    cam_d.sensor_fit = "VERTICAL"
    # Match Set 2B exact framing: H_px=707 out of 756 -> ortho_scale = 1.700 * (756 / 707) = 1.8178 m!
    # Vertical center: y1=738 (z=0), y0=31 (z=1.700) -> image mid y=378 -> z_mid = (738 - 378) / 707 * 1.700 = 0.8656 m!
    cam_d.ortho_scale = 1.700 * (756.0 / 707.0)
    z_mid = (738.0 - 378.0) / 707.0 * 1.700

    out_dir = os.path.join(REPO_DIR, "qa", "v4", "m1", "raw")
    os.makedirs(out_dir, exist_ok=True)
    scene.render.resolution_x = 448
    scene.render.resolution_y = 756

    views = [
        ("prev_front", (0.0, -4.0, z_mid), (0.0, 0.0, z_mid)),
        # Side facing LEFT (matching Set 2B middle view!): camera at (+4.0, 0, z_mid) looking -X -> -Y (front) is on SCREEN LEFT!
        ("prev_side",  (4.0, 0.0, z_mid), (0.0, 0.0, z_mid)),
        ("prev_back",  (0.0, 4.0, z_mid), (0.0, 0.0, z_mid)),
        ("prev_back34", (-2.6, 3.0, z_mid), (0.0, 0.0, z_mid)),
    ]
    for vname, loc, tgt in views:
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{vname}.png")
        bpy.ops.render.render(write_still=True)

    print(f"[Preview] Rendered 4 views in {time.time()-t0:.2f}s", flush=True)


if __name__ == "__main__":
    render_preview()
