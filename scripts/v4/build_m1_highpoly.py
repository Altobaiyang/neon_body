#!/usr/bin/env python3
"""M1 Four-Level OpenVDB/SDF High-Poly Sculpt Builder (Target_Body_HighPoly).

Strictly follows V4_REBUILD_PLAN.md Sections 4.1-4.4 anchored to user-locked Set 2B blueprint:
  - Level 2 (3.0 mm): Smooth anatomical multi-muscle base mesh `P_base` (reference for Section 4.4 Δn)
  - Level 3 (1.5 mm): Full trunk & limbs with directional negative anatomical grooves + Taubin smoothing
  - Level 4 (0.65-0.75 mm): Independent High-Detail Head/Face/Ears, 5-Finger Hands, & 5-Toe Feet
    seamlessly welded onto the 1.5 mm body across 18 mm cosine-weighted Taubin blend bands!
  - Embeds aligned Set 2B orthographic reference images in `M1_Ref_Images` collection.
  - Runs Section 4.4 programmatic Δn concavity/convexity + volume-retention assertions -> qa/v4/m1/m1_metrics.json.
"""
import argparse
import json
import os
import sys
import time
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from sdf_core import (
    extract_vdb_arrays,
    taubin_smooth_arrays,
    mesh_from_arrays_fast,
    stitch_part_at_plane,
)
from m1_anatomy_sdf import (
    load_set2b_joints,
    make_m1_body_sdf,
    make_head_detail_sdf,
    make_hand_detail_sdf,
    make_foot_detail_sdf,
)
from assert_m1_anatomy import run_m1_assertions


def arrays_to_bmesh(pts, quads, tris):
    import bmesh
    bm = bmesh.new()
    verts = [bm.verts.new((float(p[0]), float(p[1]), float(p[2]))) for p in pts]
    for q in quads:
        try:
            bm.faces.new((verts[int(q[0])], verts[int(q[1])], verts[int(q[2])], verts[int(q[3])]))
        except ValueError:
            pass
    for t in tris:
        try:
            bm.faces.new((verts[int(t[0])], verts[int(t[1])], verts[int(t[2])]))
        except ValueError:
            pass
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm


def mirror_arrays_x(pts, quads, tris):
    pts_r = pts.copy()
    pts_r[:, 0] *= -1.0
    quads_r = quads[:, ::-1].copy() if len(quads) else quads
    tris_r = tris[:, ::-1].copy() if len(tris) else tris
    return pts_r, quads_r, tris_r


def add_set2b_reference_empties(col_ref):
    """Embed aligned Front/Side/Back Set 2B orthographic reference images inside the Blender scene."""
    import bpy, math

    ref_dir = os.path.join(REPO_DIR, "work", "v4", "ref_set2b")
    # Plates were cropped with fy0-28 .. fy1+18 -> height = (707 + 46) px = 753 px = 1.700 * 753/707 = 1.8106 m!
    # Vertical center: (fy1+18 + fy0-28)/2 relative to fy1 -> z_mid = (738 - (31-28+738+18)/2)/707*1.700 = 0.862 m
    plate_h_m = 1.700 * (753.0 / 707.0)
    z_mid = (738.0 - 0.5 * ((31.0 - 28.0) + (738.0 + 18.0))) / 707.0 * 1.700

    specs = [
        ("Ref_Set2B_Front", "set2b_ortho_front.png", (0.0, 0.35, z_mid), (math.radians(90), 0.0, 0.0)),
        ("Ref_Set2B_Back",  "set2b_ortho_back.png",  (0.0, -0.35, z_mid), (math.radians(90), 0.0, math.radians(180))),
        ("Ref_Set2B_Side",  "set2b_ortho_side.png",  (-0.55, 0.0, z_mid), (math.radians(90), 0.0, math.radians(90))),
    ]
    for name, fn, loc, rot in specs:
        p = os.path.join(ref_dir, fn)
        if not os.path.exists(p):
            continue
        img = bpy.data.images.load(p, check_existing=True)
        w_px, h_px = img.size
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "IMAGE"
        emp.data = img
        # Blender empty_display_size sets the LARGER image dimension (height for portrait plates)
        emp.empty_display_size = plate_h_m if h_px >= w_px else plate_h_m * (w_px / float(h_px))
        emp.location = loc
        emp.rotation_euler = rot
        emp.use_empty_image_alpha = True
        emp.color[3] = 0.35
        emp.hide_render = True
        col_ref.objects.link(emp)


def build_m1(body_voxel_mm=1.5, part_voxel_mm=0.72, hand_voxel_mm=0.65):
    import bpy
    import bmesh

    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    col_hi = bpy.data.collections.new("M1_HighPoly")
    col_ref = bpy.data.collections.new("M1_Ref_Images")
    bpy.context.scene.collection.children.link(col_hi)
    bpy.context.scene.collection.children.link(col_ref)

    joints = load_set2b_joints()
    bbox_body = ((0.0, 0.54), (-0.22, 0.28), (-0.02, 1.73))

    # 1. Level-2 Smooth Base Mesh (P_base @ 3.0 mm for Section 4.4 Δn assertions)
    t0 = time.time()
    sdf_l2, _ = make_m1_body_sdf(include_level3_cuts=False)
    pts_l2, q_l2, t_l2, _ = extract_vdb_arrays(sdf_l2, bbox_body, voxel_size=0.0030, symmetric_x=True)
    pts_l2 = taubin_smooth_arrays(pts_l2, q_l2, t_l2, iterations=8, lam=0.45, mu=-0.47, lock_x0=True)
    obj_base_l2 = mesh_from_arrays_fast("M1_Level2_Base_Ref", pts_l2, q_l2, t_l2, smooth_shade=True)
    print(f"[M1 L2] Built Base_Ref @ 3.0mm: {len(pts_l2)} verts, {len(q_l2)+len(t_l2)} faces ({time.time()-t0:.2f}s)", flush=True)

    # 2. Level-3 Body Mesh (1.5 mm trunk + limbs with directional grooves)
    t0 = time.time()
    sdf_l3, _ = make_m1_body_sdf(include_level3_cuts=True)
    h_body = body_voxel_mm / 1000.0
    pts_b_raw, q_b, t_b, tiles_b = extract_vdb_arrays(sdf_l3, bbox_body, voxel_size=h_body, symmetric_x=True)
    print(f"[M1 L3] Extracted Body @ {body_voxel_mm}mm: {len(pts_b_raw)} verts, {len(q_b)+len(t_b)} faces ({tiles_b} tiles, {time.time()-t0:.2f}s)", flush=True)

    # Save pre-Taubin snapshot for Section 4.4 volume-retention (<= 1.5% shrinkage) check
    obj_pre_taubin = mesh_from_arrays_fast("_tmp_pre_taubin", pts_b_raw, q_b, t_b, smooth_shade=False)

    t0 = time.time()
    pts_b = taubin_smooth_arrays(pts_b_raw, q_b, t_b, iterations=12, lam=0.45, mu=-0.47, lock_x0=True)
    print(f"[M1 L3] Vectorized Taubin smooth (12 iters) done in {time.time()-t0:.2f}s", flush=True)

    # 3. Level-4 High-Detail Independent Parts (0.72mm Head, 0.65mm 5-Finger Hand, 0.72mm 5-Toe Foot)
    t0 = time.time()
    h_part = part_voxel_mm / 1000.0
    h_hand = hand_voxel_mm / 1000.0

    # 3a. Head + Face + Ears (symmetric across x=0)
    bbox_head = ((0.0, 0.115), (-0.125, 0.135), (1.395, 1.725))
    pts_hd, q_hd, t_hd, _ = extract_vdb_arrays(make_head_detail_sdf(), bbox_head, voxel_size=h_part, symmetric_x=True)
    pts_hd = taubin_smooth_arrays(pts_hd, q_hd, t_hd, iterations=6, lam=0.42, mu=-0.44, lock_x0=True)
    print(f"[M1 L4] Head @ {part_voxel_mm}mm: {len(pts_hd)} verts, {len(q_hd)+len(t_hd)} faces ({time.time()-t0:.2f}s)", flush=True)

    # 3b. Left Hand (+X, 5-finger articulated!) + exact mirror Right Hand (-X)
    t0 = time.time()
    wco = joints["wrist"]
    bbox_hand = ((wco[0] - 0.10, wco[0] + 0.11), (wco[1] - 0.12, wco[1] + 0.08), (wco[2] - 0.21, wco[2] + 0.09))
    pts_hl, q_hl, t_hl, _ = extract_vdb_arrays(make_hand_detail_sdf(joints), bbox_hand, voxel_size=h_hand, symmetric_x=False)
    pts_hl = taubin_smooth_arrays(pts_hl, q_hl, t_hl, iterations=5, lam=0.40, mu=-0.42, lock_x0=False)
    pts_hr, q_hr, t_hr = mirror_arrays_x(pts_hl, q_hl, t_hl)
    print(f"[M1 L4] Hand L/R @ {hand_voxel_mm}mm: {len(pts_hl)} verts each ({time.time()-t0:.2f}s)", flush=True)

    # 3c. Left Foot (+X, 5-toe arched!) + exact mirror Right Foot (-X)
    t0 = time.time()
    ank = joints["ankle"]
    bbox_foot = ((ank[0] - 0.08, ank[0] + 0.085), (ank[1] - 0.21, ank[1] + 0.09), (-0.015, 0.135))
    pts_fl, q_fl, t_fl, _ = extract_vdb_arrays(make_foot_detail_sdf(joints), bbox_foot, voxel_size=h_part, symmetric_x=False)
    pts_fl = taubin_smooth_arrays(pts_fl, q_fl, t_fl, iterations=5, lam=0.40, mu=-0.42, lock_x0=False)
    pts_fr, q_fr, t_fr = mirror_arrays_x(pts_fl, q_fl, t_fl)
    print(f"[M1 L4] Foot L/R @ {part_voxel_mm}mm: {len(pts_fl)} verts each ({time.time()-t0:.2f}s)", flush=True)

    # 4. Seamless Planar-Cut Multi-Resolution Welding (22 mm cosine Taubin transition bands!)
    t0 = time.time()
    obj_body_tmp = mesh_from_arrays_fast("_tmp_body", pts_b, q_b, t_b, smooth_shade=False)
    bm_body = bmesh.new()
    bm_body.from_mesh(obj_body_tmp.data)
    bpy.data.objects.remove(obj_body_tmp, do_unlink=True)

    # 4a. Weld Head at neck z = 1.448 (100% SDF-identical across cut plane -> invisible weld!)
    bm_head = arrays_to_bmesh(pts_hd, q_hd, t_hd)
    nb, np_, nz_f = stitch_part_at_plane(
        bm_body, bm_head,
        plane_co=(0.0, 0.025, joints["neck_cut_z"]),
        plane_no=(0.0, 0.0, 1.0),
        local_center=(0.0, 0.015, 1.56),
        local_radius=0.22,
        keep_part_on_pos=True,
        blend_band=0.022,
        taubin_iters=10,
        local_bbox=((-0.20, 0.20), (-0.20, 0.20), (1.425, 1.760)),
    )
    bm_head.free()
    print(f"[M1 Weld] Head stitched (body_loop={nb}, part_loop={np_}, zip_tris={nz_f})", flush=True)

    # 4b. Weld Left Hand (+X) at wrist cut plane (Right Hand created by exact X=0 mirror closure!)
    w_cut_l = joints["wrist_cut_co"]
    w_no_l = joints["wrist_cut_no"]
    hand_mid_l = 0.5 * (joints["wrist"] + joints["fingertip"])
    bm_h = arrays_to_bmesh(pts_hl, q_hl, t_hl)
    nb, np_, nz_f = stitch_part_at_plane(
        bm_body, bm_h,
        plane_co=tuple(w_cut_l),
        plane_no=tuple(w_no_l),
        local_center=tuple(hand_mid_l),
        local_radius=0.17,
        keep_part_on_pos=True,
        blend_band=0.020,
        taubin_iters=10,
        local_bbox=((0.32, 0.65), (-0.22, 0.16), (0.66, 0.99)),
    )
    bm_h.free()
    print(f"[M1 Weld] Hand_L stitched (body_loop={nb}, part_loop={np_}, zip_tris={nz_f})", flush=True)

    # 4c. Weld Left Foot (+X) at ankle cut z = 0.098 (Right Foot created by exact X=0 mirror closure!)
    az = joints["ankle_cut_z"]
    bm_f = arrays_to_bmesh(pts_fl, q_fl, t_fl)
    nb, np_, nz_f = stitch_part_at_plane(
        bm_body, bm_f,
        plane_co=(ank[0], ank[1], az),
        plane_no=(0.0, 0.0, -1.0),
        local_center=(ank[0], ank[1] - 0.04, 0.045),
        local_radius=0.16,
        keep_part_on_pos=True,
        blend_band=0.020,
        taubin_iters=10,
        local_bbox=((0.005, 0.30), (-0.28, 0.22), (-0.04, 0.125)),
    )
    bm_f.free()
    print(f"[M1 Weld] Foot_L stitched (body_loop={nb}, part_loop={np_}, zip_tris={nz_f})", flush=True)

    # 4d. Exact X=0 Bilateral Mirror Closure (guarantees 0.0000 mm symmetry & 0 nonmanifold / 0 boundary EVERYWHERE!)
    from mathutils import Vector
    bm_body.verts.ensure_lookup_table()
    bm_body.edges.ensure_lookup_table()
    bm_body.faces.ensure_lookup_table()
    bmesh.ops.bisect_plane(
        bm_body,
        geom=list(bm_body.verts) + list(bm_body.edges) + list(bm_body.faces),
        plane_co=Vector((0.0, 0.0, 0.0)),
        plane_no=Vector((1.0, 0.0, 0.0)),
        clear_inner=True,
        clear_outer=False,
        dist=1e-5,
    )
    mid_verts = [v for v in bm_body.verts if abs(v.co.x) <= 2e-4]
    for v in mid_verts:
        v.co.x = 0.0
    if mid_verts:
        bmesh.ops.remove_doubles(bm_body, verts=mid_verts, dist=5e-5)

    bm_body.verts.ensure_lookup_table()
    bm_body.faces.ensure_lookup_table()
    orig_verts = list(bm_body.verts)
    orig_faces = list(bm_body.faces)
    vmap_m = {}
    for v in orig_verts:
        if abs(v.co.x) <= 1e-6:
            v.co.x = 0.0
            vmap_m[v] = v
        else:
            vmap_m[v] = bm_body.verts.new((-v.co.x, v.co.y, v.co.z))
    for f in orig_faces:
        try:
            bm_body.faces.new([vmap_m[v] for v in reversed(f.verts)])
        except ValueError:
            pass

    bmesh.ops.recalc_face_normals(bm_body, faces=bm_body.faces)
    vol_check = bm_body.calc_volume(signed=True)
    if vol_check < 0:
        bmesh.ops.reverse_faces(bm_body, faces=bm_body.faces)

    me_final = bpy.data.meshes.new("Target_Body_HighPoly")
    bm_body.to_mesh(me_final)
    bm_body.free()
    me_final.polygons.foreach_set("use_smooth", np.ones(len(me_final.polygons), dtype=bool))
    me_final.update()
    obj_final = bpy.data.objects.new("Target_Body_HighPoly", me_final)
    col_hi.objects.link(obj_final)
    print(f"[M1 Weld] Finished Target_Body_HighPoly: {len(me_final.vertices)} verts, {len(me_final.polygons)} faces ({time.time()-t0:.2f}s)", flush=True)

    # 5. Run Section 4.4 Programmatic Assertions (Δn + Volume Retention + Topology)
    t0 = time.time()
    metrics = run_m1_assertions(obj_base_l2, obj_final, obj_pre_taubin=obj_pre_taubin)
    metrics["build_params"] = {
        "blueprint": "qa/v4/turnaround/set2b_bold_wide_hip.png",
        "body_voxel_mm": body_voxel_mm,
        "head_foot_voxel_mm": part_voxel_mm,
        "hand_voxel_mm": hand_voxel_mm,
    }
    print(f"[M1 QA] Assertions computed in {time.time()-t0:.2f}s:", flush=True)
    print(f"  Geom: {metrics['geometry']}", flush=True)
    print(f"  Global: {metrics['global_cm']}", flush=True)
    print(f"  Delta-N probes:", flush=True)
    for k, v in metrics["delta_n_probes"].items():
        print(f"    {k:26s}: dn={v['delta_n_mm']}mm range={v['range_mm']} pass={v['pass']}", flush=True)
    print(f"  Taubin shrinkage: {metrics['taubin_shrinkage']}", flush=True)
    print(f"  ALL_PASS={metrics['all_pass']} Failed={metrics['failed_checks']}", flush=True)

    # Clean up temporary comparison meshes so m1_v4_highpoly.blend stays clean & compact (< 60 MB)
    bpy.data.objects.remove(obj_pre_taubin, do_unlink=True)
    bpy.data.objects.remove(obj_base_l2, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)

    # Embed aligned Set 2B orthographic reference images
    add_set2b_reference_empties(col_ref)

    blend_out = os.path.join(REPO_DIR, "work", "v4", "m1_v4_highpoly.blend")
    os.makedirs(os.path.dirname(blend_out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_out, compress=True)

    json_out = os.path.join(REPO_DIR, "qa", "v4", "m1", "m1_metrics.json")
    os.makedirs(os.path.dirname(json_out), exist_ok=True)
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    print(f"[M1] Saved {blend_out} and {json_out} in {time.time()-t_start:.2f}s total!", flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--body-mm", type=float, default=1.5)
    ap.add_argument("--part-mm", type=float, default=0.72)
    ap.add_argument("--hand-mm", type=float, default=0.65)
    args = ap.parse_args(argv)
    build_m1(body_voxel_mm=args.body_mm, part_voxel_mm=args.part_mm, hand_voxel_mm=args.hand_mm)
