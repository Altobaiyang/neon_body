"""Fixed-camera multi-angle QA rendering suite for rikkecarine body modeling & rigging.

Renders locked orthographic & perspective cameras across 8 views:
  front, back, left, right, front_34_l, back_34_r, top, low_oblique
Supports 3 visual inspection modes:
  - clay: raking 3-point studio light + subtle gloss clay shader (exposes every muscle ridge/dip)
  - wire: bare quad wireframe over light matte clay (verifies edge flow and loop regularity)
  - silhouette: crisp pure black silhouette on pure white background (verifies outer outline)
Auto-stitches a 2x4 contact sheet using numpy + Blender image I/O (zero external dependencies)
and supports side-by-side multi-object comparison sheets (e.g., 3-tier blockout lock).
"""

import argparse
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector, Euler


CAM_SPECS = [
    # (name, azim_deg_from_front_neg_Y, elev_deg, ortho_scale, target_z)
    ("front",       0.0,    0.0,  1.88, 0.85),
    ("front_34_l", -38.0,   4.0,  1.88, 0.85),
    ("left",       -90.0,   0.0,  1.88, 0.85),
    ("back_34_r",  142.0,   5.0,  1.88, 0.85),
    ("back",       180.0,   0.0,  1.88, 0.85),
    ("right",       90.0,   0.0,  1.88, 0.85),
    ("top",          0.0,  72.0,  1.30, 0.92),
    ("low_oblique", 32.0, -24.0,  1.55, 0.88),
]


def setup_render_engine(res_x=540, res_y=760, samples=20):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.15


def ensure_world(bg_rgb=(0.11, 0.12, 0.14), strength=0.14):
    scene = bpy.context.scene
    if not scene.world:
        scene.world = bpy.data.worlds.new("QA_World")
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def ensure_studio_lights():
    for o in list(bpy.data.objects):
        if o.name.startswith("QA_Light_"):
            bpy.data.objects.remove(o, do_unlink=True)
    # ZBrush/sculptural raking lighting: reveals subtle deltoid, lat, quad, glute, and ab contours cleanly
    lights = [
        ("QA_Light_Key",  (2.4, -1.9, 2.6), 135.0, 1.0, (1.00, 0.96, 0.91)),
        ("QA_Light_Fill", (-2.6, -1.6, 1.3),  38.0, 1.8, (0.82, 0.90, 1.00)),
        ("QA_Light_Rim1", (-1.7,  2.4, 2.2), 105.0, 0.9, (0.94, 0.97, 1.00)),
        ("QA_Light_Rim2", ( 2.0,  2.1, 1.6),  78.0, 1.0, (1.00, 0.94, 0.88)),
        ("QA_Light_Low",  ( 0.0, -2.2, 0.30), 18.0, 1.4, (0.90, 0.92, 0.98)),
    ]
    for name, loc, energy, size, col in lights:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        direction = Vector((0.0, 0.0, 0.90)) - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_clay_material(name="QA_Mat_Clay", base_color=(0.48, 0.41, 0.38), roughness=0.40):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.12
        bsdf.inputs["Coat Roughness"].default_value = 0.28
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_wire_material(name="QA_Mat_Wire"):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.15
    bsdf_base = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_base.inputs["Base Color"].default_value = (0.76, 0.74, 0.72, 1.0)
    bsdf_base.inputs["Roughness"].default_value = 0.55
    bsdf_line = nt.nodes.new("ShaderNodeEmission")
    bsdf_line.inputs["Color"].default_value = (0.04, 0.05, 0.07, 1.0)
    bsdf_line.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(wf.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(bsdf_base.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf_line.outputs["Emission"], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_silhouette_material(name="QA_Mat_Sil"):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.02, 0.02, 0.03, 1.0)
    em.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def ensure_camera(name="QA_Camera"):
    cam_obj = bpy.data.objects.get(name)
    if cam_obj is None:
        cam_data = bpy.data.cameras.new(name)
        cam_obj = bpy.data.objects.new(name, cam_data)
        bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def place_camera(cam_obj, azim_deg, elev_deg, ortho_scale, target_xyz, dist=3.8):
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    # Front is looking from -Y toward +Y (az=0 -> dir=(0, -1, 0))
    dx = math.sin(az) * math.cos(el)
    dy = -math.cos(az) * math.cos(el)
    dz = math.sin(el)
    tgt = Vector(target_xyz)
    cam_obj.location = tgt + Vector((dx, dy, dz)) * dist
    cam_obj.rotation_euler = (tgt - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.type = "ORTHO"
    cam_obj.data.ortho_scale = ortho_scale
    cam_obj.data.clip_start = 0.05
    cam_obj.data.clip_end = 50.0


def set_only_visible(target_names):
    tset = set(target_names)
    saved = {}
    for o in bpy.data.objects:
        if o.type in ("MESH",):
            saved[o.name] = (o.hide_render, o.hide_viewport)
            show = o.name in tset
            o.hide_render = not show
            o.hide_viewport = not show
    return saved


def restore_visibility(saved):
    for name, (hr, hv) in saved.items():
        o = bpy.data.objects.get(name)
        if o:
            o.hide_render = hr
            o.hide_viewport = hv


def load_png_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img)
    return arr


def save_png_rgba(arr, path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("QA_Sheet_Tmp", width=w, height=h, alpha=True)
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def stitch_grid(img_paths, rows, cols, out_path, pad=8, bg=(0.10, 0.11, 0.13, 1.0)):
    tiles = [load_png_rgba(p) for p in img_paths]
    th, tw, _ = tiles[0].shape
    out_h = rows * th + (rows + 1) * pad
    out_w = cols * tw + (cols + 1) * pad
    canvas = np.zeros((out_h, out_w, 4), dtype=np.float32)
    canvas[:, :] = bg
    # Note: Blender image rows are bottom-to-top! Row 0 should be at TOP of image.
    for idx, tile in enumerate(tiles):
        r = idx // cols
        c = idx % cols
        # top row -> highest y index in Blender bottom-up array
        y0 = out_h - (r + 1) * (th + pad)
        x0 = pad + c * (tw + pad)
        canvas[y0:y0 + th, x0:x0 + tw] = tile
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    save_png_rgba(canvas, out_path)


def render_views(
    obj_names,
    out_dir,
    mode="clay",
    views=None,
    res_x=480,
    res_y=680,
    samples=18,
    target_xy=(0.0, 0.0),
    z_offset=0.0,
    ortho_mult=1.0,
    sheet_name=None,
    grid_shape=(2, 4),
):
    os.makedirs(out_dir, exist_ok=True)
    setup_render_engine(res_x=res_x, res_y=res_y, samples=samples)
    ensure_studio_lights()

    if mode == "silhouette":
        ensure_world(bg_rgb=(0.98, 0.98, 0.98), strength=1.0)
        mat = make_silhouette_material()
    elif mode == "wire":
        ensure_world(bg_rgb=(0.16, 0.17, 0.19), strength=0.45)
        mat = make_wire_material()
    else:
        ensure_world(bg_rgb=(0.12, 0.13, 0.15), strength=0.32)
        mat = make_clay_material()

    saved_vis = set_only_visible(obj_names)
    saved_mats = {}
    for nm in obj_names:
        o = bpy.data.objects.get(nm)
        if o and o.type == "MESH":
            saved_mats[nm] = list(o.data.materials)
            o.data.materials.clear()
            if nm.startswith("Ref_Head"):
                # Subtle translucent/matte neutral gray for proportion proxy head
                if mode == "silhouette":
                    o.data.materials.append(mat)
                else:
                    hm = make_clay_material("QA_Mat_HeadProxy", base_color=(0.42, 0.44, 0.48), roughness=0.65)
                    o.data.materials.append(hm)
            else:
                o.data.materials.append(mat)

    cam_obj = ensure_camera()
    specs = CAM_SPECS if views is None else [s for s in CAM_SPECS if s[0] in views]
    rendered = []
    for vname, az, el, scale, tz in specs:
        place_camera(cam_obj, az, el, scale * ortho_mult, (target_xy[0], target_xy[1], tz + z_offset))
        out_p = os.path.join(out_dir, f"{mode}_{vname}.png")
        bpy.context.scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        rendered.append(out_p)

    # Restore original materials & visibility
    for nm, mats in saved_mats.items():
        o = bpy.data.objects.get(nm)
        if o:
            o.data.materials.clear()
            for m in mats:
                o.data.materials.append(m)
    restore_visibility(saved_vis)

    if sheet_name and len(rendered) == grid_shape[0] * grid_shape[1]:
        sheet_path = os.path.join(out_dir, sheet_name)
        bg = (0.94, 0.94, 0.94, 1.0) if mode == "silhouette" else (0.08, 0.09, 0.11, 1.0)
        stitch_grid(rendered, grid_shape[0], grid_shape[1], sheet_path, bg=bg)
        return rendered, sheet_path
    return rendered, None


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--objects", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--modes", nargs="+", default=["clay"])
    ap.add_argument("--views", nargs="+", default=None)
    ap.add_argument("--res", nargs=2, type=int, default=[480, 680])
    ap.add_argument("--samples", type=int, default=18)
    ap.add_argument("--ortho-mult", type=float, default=1.0)
    ap.add_argument("--grid", nargs=2, type=int, default=[2, 4])
    args = ap.parse_args(argv)

    for mode in args.modes:
        sheet = f"sheet_{mode}.png" if (args.views is None or len(args.views) == args.grid[0] * args.grid[1]) else None
        render_views(
            args.objects,
            args.out,
            mode=mode,
            views=args.views,
            res_x=args.res[0],
            res_y=args.res[1],
            samples=args.samples,
            ortho_mult=args.ortho_mult,
            sheet_name=sheet,
            grid_shape=tuple(args.grid),
        )


if __name__ == "__main__":
    main()
