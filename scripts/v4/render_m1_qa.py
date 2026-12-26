#!/usr/bin/env python3
"""Render complete Section 4.5 M1 Visual QA suite from work/v4/m1_v4_highpoly.blend.

Produces all raw renders in qa/v4/m1/raw/ for composition into 7 mandatory QA sheets:
  1. 1:1 Set 2B Ortho Clay & Black-on-White Silhouette (Front, Side, Back)
  2. 8-View Studio Clay Turnaround (PERSP 85 mm)
  3. Zebra Reflection Stripes (Front, Side, Back, Back 3/4) + Under-Crotch & Top-Shoulder views
  4. 4 Fixed-Camera `3+1` Local Close-Up Sets:
       - Board 1: Glutes & Thighs (Left Back 3/4, Right Back 3/4, Back, 100% Sacral/Infragluteal Macro)
       - Board 2: Neck, Shoulder, Bust & Axilla (Front, Front 3/4, Side, 100% Clavicle/Cleavage/Axilla Macro)
       - Board 3: Head, Face, Ears & Neck Weld (Front, Side, Front 3/4, 100% Eye/Lip/Ear/Weld Macro)
       - Board 4: 5-Finger Hand, 5-Toe Foot & Wrist/Ankle Weld (Dorsal Hand, Palmar Hand, 5-Toe Foot 3/4, Achilles+Malleoli, Wrist Weld Macro)
"""
import math
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def make_warm_clay_mat():
    import bpy
    mat = bpy.data.materials.new("M1_WarmClay")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        # Rich gallery warm-beige ZBrush sculpting clay with crisp anatomical contrast (zero white blowout!)
        bsdf.inputs["Base Color"].default_value = (0.46, 0.36, 0.29, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.40
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.45
    return mat


def make_zebra_mat():
    """Bold Alias/ZBrush-style reflection-vector Zebra stripe diagnostic shader."""
    import bpy
    mat = bpy.data.materials.new("M1_Zebra")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    wave = nt.nodes.new("ShaderNodeTexWave")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 4.2
    wave.inputs["Distortion"].default_value = 0.0

    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.04, 0.045, 0.055, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.94, 0.95, 0.97, 1.0)

    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(tc.outputs["Reflection"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_silhouette_mat():
    import bpy
    mat = bpy.data.materials.new("M1_Silhouette")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.015, 0.018, 0.022, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def set_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def setup_studio(scene, target_obj):
    import bpy
    from mathutils import Vector

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True

    vt_items = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vt_items else "Standard"
    scene.view_settings.exposure = -0.52

    world = bpy.data.worlds.new("M1StudioWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.12, 0.13, 0.15, 1.0)
        bg.inputs[1].default_value = 0.24

    # Gallery ZBrush 4-point raking light rig for crisp midtone anatomical relief
    lights = [
        ("KeyFront", "AREA", (2.1, -3.1, 2.7), (0.0, 0.0, 0.92), 195.0, 1.4, (1.0, 0.96, 0.91)),
        ("FillFront", "AREA", (-2.7, -2.0, 1.2), (0.0, 0.0, 0.88), 52.0, 2.2, (0.82, 0.90, 1.0)),
        ("KeyBack", "AREA", (-2.0, 3.1, 2.6), (0.0, 0.0, 0.90), 195.0, 1.4, (1.0, 0.96, 0.91)),
        ("RimSide", "AREA", (3.0, 0.6, 2.0), (0.0, 0.0, 0.90), 95.0, 1.4, (0.92, 0.95, 1.0)),
        ("UnderBounce", "AREA", (0.0, -0.6, -0.6), (0.0, 0.0, 0.80), 38.0, 1.8, (0.92, 0.90, 0.88)),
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

    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = (o != target_obj)
            o.hide_viewport = (o != target_obj)


def aim_camera(cam_o, loc, tgt, roll_deg=0.0):
    from mathutils import Vector
    v_loc = Vector(loc)
    v_tgt = Vector(tgt)
    direction = v_tgt - v_loc
    rot_q = direction.to_track_quat("-Z", "Y")
    cam_o.location = v_loc
    cam_o.rotation_euler = rot_q.to_euler()
    if abs(roll_deg) > 1e-4:
        cam_o.rotation_euler.rotate_axis("Z", math.radians(roll_deg))


def render_all():
    import bpy

    t0 = time.time()
    blend_path = os.path.join(REPO_DIR, "work", "v4", "m1_v4_highpoly.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    obj = bpy.data.objects.get("Target_Body_HighPoly")
    if obj is None:
        raise RuntimeError("Target_Body_HighPoly not found in work/v4/m1_v4_highpoly.blend!")

    scene = bpy.context.scene
    setup_studio(scene, obj)

    mat_clay = make_warm_clay_mat()
    mat_zebra = make_zebra_mat()
    mat_sil = make_silhouette_mat()
    set_material(obj, mat_clay)

    cam_d = bpy.data.cameras.new("QACam")
    cam_d.clip_start = 0.03
    cam_d.clip_end = 50.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    out_dir = os.path.join(REPO_DIR, "qa", "v4", "m1", "raw")
    os.makedirs(out_dir, exist_ok=True)

    def do_render(fname, rx, ry, samples, loc, tgt, cam_type="PERSP", lens=85.0, ortho_scale=1.8178):
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.cycles.samples = samples
        cam_d.type = cam_type
        cam_d.sensor_fit = "VERTICAL"
        if cam_type == "ORTHO":
            cam_d.ortho_scale = ortho_scale
        else:
            cam_d.lens = lens
        aim_camera(cam_o, loc, tgt)
        scene.render.filepath = os.path.join(out_dir, f"{fname}.png")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 1. Exact 1:1 Set 2B Ortho Clay & Black Silhouette Views (448x756)
    # ------------------------------------------------------------------
    ortho_scale = 1.700 * (756.0 / 707.0)
    z_mid = (738.0 - 378.0) / 707.0 * 1.700
    ortho_views = [
        ("front", (0.0, -4.0, z_mid), (0.0, 0.0, z_mid)),
        ("side",  (4.0, 0.0, z_mid), (0.0, 0.0, z_mid)),
        ("back",  (0.0, 4.0, z_mid), (0.0, 0.0, z_mid)),
    ]
    for tag, loc, tgt in ortho_views:
        do_render(f"ortho_{tag}", 448, 756, 18, loc, tgt, cam_type="ORTHO", ortho_scale=ortho_scale)

    # ------------------------------------------------------------------
    # 2. Full-Body 8-View Studio Clay Turnaround (520x880, PERSP 85 mm, full head-to-sole framing!)
    # ------------------------------------------------------------------
    r_turn = 6.75
    z_turn = 0.855
    for tag, ang_deg in [
        ("00_front",      0.0),
        ("01_front34_L", 45.0),
        ("02_side_L",    90.0),
        ("03_back34_L", 135.0),
        ("04_back",     180.0),
        ("05_back34_R", 225.0),
        ("06_side_R",   270.0),
        ("07_front34_R",315.0),
    ]:
        a = math.radians(ang_deg)
        loc = (r_turn * math.sin(a), -r_turn * math.cos(a), z_turn)
        do_render(f"turn_{tag}", 520, 880, 18, loc, (0.0, 0.0, z_turn), cam_type="PERSP", lens=85.0)

    # ------------------------------------------------------------------
    # 3. Extreme Inspection Views (Under-Crotch & Top-Shoulder)
    # ------------------------------------------------------------------
    do_render("ext_under_crotch", 680, 680, 18, (0.0, -0.60, 0.24), (0.0, 0.05, 0.82), cam_type="PERSP", lens=60.0)
    do_render("ext_top_shoulder", 680, 680, 18, (0.0, -0.45, 2.42), (0.0, 0.02, 1.32), cam_type="PERSP", lens=62.0)

    # ------------------------------------------------------------------
    # 4. Fixed-Camera 3+1 Local Close-Up QA Boards (640x640, 22-26 samples)
    # ------------------------------------------------------------------
    # Board 1: Glutes & Thighs (replicating 屁股.png 3+1 loop)
    do_render("cu1_back34_L",     640, 640, 22, (-1.18, 1.56, 0.82), (0.01, 0.04, 0.78), lens=85.0)
    do_render("cu1_back34_R",     640, 640, 22, (+1.18, 1.56, 0.82), (-0.01, 0.04, 0.78), lens=85.0)
    do_render("cu1_back_full",    640, 640, 22, (0.0, 1.85, 0.84),   (0.0, 0.04, 0.80), lens=85.0)
    do_render("cu1_macro_sacrum", 640, 640, 26, (-0.18, 0.92, 0.85), (0.03, 0.14, 0.83), lens=95.0)

    # Board 2: Neck, Shoulder, Bust & Axilla
    do_render("cu2_front_chest",      640, 640, 22, (0.0, -1.42, 1.28),   (0.0, -0.02, 1.26), lens=85.0)
    do_render("cu2_front34",          640, 640, 22, (1.02, -1.10, 1.29),  (0.04, -0.02, 1.25), lens=85.0)
    do_render("cu2_side_bust",        640, 640, 22, (1.42, -0.02, 1.28),  (0.0, -0.02, 1.26), lens=85.0)
    do_render("cu2_macro_clav_axilla",640, 640, 26, (0.30, -0.84, 1.31),  (0.06, -0.05, 1.29), lens=95.0)

    # Board 3: Head, Face, Ears & Neck Weld
    do_render("cu3_head_front",      640, 640, 24, (0.0, -0.92, 1.56),   (0.0, 0.00, 1.55), lens=90.0)
    do_render("cu3_head_side",       640, 640, 24, (0.92, -0.01, 1.56),  (0.0, 0.00, 1.55), lens=90.0)
    do_render("cu3_head_34",         640, 640, 24, (0.64, -0.68, 1.57),  (0.0, -0.01, 1.55), lens=90.0)
    do_render("cu3_macro_face_ear",  640, 640, 28, (0.56, -0.40, 1.54),  (0.02, -0.01, 1.525), lens=100.0)

    # Board 4: Hands (full fingertips + wrist!), Feet (full 5 toes + heel!) & Weld Bands
    do_render("cu4_hand_dorsal",     640, 640, 24, (1.16, -0.22, 0.85),  (0.435, -0.03, 0.825), lens=88.0)
    do_render("cu4_hand_palmar",     640, 640, 24, (0.20, -0.58, 0.68),  (0.430, -0.03, 0.825), lens=85.0)
    do_render("cu4_foot_34_toes",    640, 640, 24, (0.34, -0.62, 0.28),  (0.10, -0.04, 0.045), lens=82.0)
    do_render("cu4_foot_achilles",   640, 640, 24, (0.10, +0.62, 0.14),  (0.10, 0.05, 0.110), lens=88.0)
    do_render("cu4_macro_wrist_weld",640, 640, 26, (0.86, -0.28, 0.92),  (0.400, -0.018, 0.90), lens=100.0)

    # ------------------------------------------------------------------
    # 5. Zebra Reflection Stripes (Pure Emission -> 4 samples, instant!)
    # ------------------------------------------------------------------
    set_material(obj, mat_zebra)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    for tag, ang_deg in [
        ("front", 0.0),
        ("side", 90.0),
        ("back", 180.0),
        ("back34", 140.0),
    ]:
        a = math.radians(ang_deg)
        loc = (r_turn * math.sin(a), -r_turn * math.cos(a), z_turn)
        do_render(f"zebra_{tag}", 520, 880, 4, loc, (0.0, 0.0, z_turn), cam_type="PERSP", lens=85.0)

    # ------------------------------------------------------------------
    # 6. Pure Black Silhouettes (4 samples, instant!)
    # ------------------------------------------------------------------
    set_material(obj, mat_sil)
    for tag, loc, tgt in ortho_views:
        do_render(f"sil_{tag}", 448, 756, 4, loc, tgt, cam_type="ORTHO", ortho_scale=ortho_scale)

    print(f"[M1 Render] All 36 Section 4.5 raw QA views rendered in {time.time()-t0:.2f}s!", flush=True)


if __name__ == "__main__":
    render_all()
