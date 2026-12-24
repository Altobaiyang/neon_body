"""Reopen & Re-Import Verification for M6 Deliverables (.blend, .fbx, .glb) under --disable-autoexec."""

import json
import os
import bpy
import numpy as np

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELIV_DIR = os.path.join(REPO_DIR, "deliverables")
QA_M6_DIR = os.path.join(REPO_DIR, "qa", "m6")
FINAL_BLEND = os.path.join(DELIV_DIR, "rikkecarine_body_final.blend")
FINAL_FBX = os.path.join(DELIV_DIR, "rikkecarine_body_final.fbx")
FINAL_GLB = os.path.join(DELIV_DIR, "rikkecarine_body_final.glb")


def eval_verts(obj, arm=None, frame=None):
    if arm is not None:
        arm.update_tag()
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    ev.to_mesh_clear()
    return V


def test_blend_reopen():
    bpy.ops.wm.open_mainfile(filepath=FINAL_BLEND)
    retopo = bpy.data.objects["RETOPO"]
    arm = bpy.data.objects["Rig_Rikke"]
    me = retopo.data

    n_v = len(me.vertices)
    n_f = len(me.polygons)
    n_quads = sum(1 for p in me.polygons if len(p.vertices) == 4)
    n_sk = 0 if me.shape_keys is None else len(me.shape_keys.key_blocks)

    # Check frame 1 rest vs base mesh
    V_rest = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    V_f1 = eval_verts(retopo, arm, frame=1)
    f1_err_mm = float(np.linalg.norm(V_f1 - V_rest, axis=1).max() * 1000.0)

    # Check every single one of the 6 switches has measurable live effect when toggled 1.0 -> 0.0
    # under --disable-autoexec!
    switch_frames = {
        "sw_shoulder_clavicle": 96,   # Overhead reach
        "sw_elbow_bicep":       46,   # Double-Biceps flex
        "sw_hip_glute_quad":   170,   # Deep Squat
        "sw_knee_calf":        170,   # Deep Squat
        "sw_torso_breast":     126,   # Cross-Chest Hug
        "sw_wrist_ankle":      170,   # Deep Squat (~30 deg ankle dorsiflexion!)
    }
    sw_effects = {}
    for sw, fr in switch_frames.items():
        for k in switch_frames:
            arm[k] = 1.0
        V_on = eval_verts(retopo, arm, frame=fr)
        arm[sw] = 0.0
        V_off = eval_verts(retopo, arm, frame=fr)
        sw_effects[sw] = round(float(np.linalg.norm(V_on - V_off, axis=1).max() * 1000.0), 2)
        arm[sw] = 1.0

    # Also test wrist at double-biceps frame 46 and keep max of ankle/wrist
    V_on = eval_verts(retopo, arm, frame=46)
    arm["sw_wrist_ankle"] = 0.0
    V_off = eval_verts(retopo, arm, frame=46)
    sw_effects["sw_wrist_ankle"] = max(
        sw_effects["sw_wrist_ankle"],
        round(float(np.linalg.norm(V_on - V_off, axis=1).max() * 1000.0), 2),
    )
    arm["sw_wrist_ankle"] = 1.0

    # Check all-switches-OFF evaluation at deep squat frame 170 (no NaN, no blowup)
    for k in switch_frames:
        arm[k] = 0.0
    V_all_off = eval_verts(retopo, arm, frame=170)
    all_off_finite = bool(np.isfinite(V_all_off).all())
    all_off_bbox_m = [round(float(c), 3) for c in (V_all_off.max(axis=0) - V_all_off.min(axis=0))]

    actions = sorted([a.name for a in bpy.data.actions])
    return {
        "verts": n_v,
        "faces": n_f,
        "quads": n_quads,
        "shape_keys": n_sk,
        "bones_total": len(arm.data.bones),
        "bones_deform": sum(1 for b in arm.data.bones if b.use_deform),
        "drivers": len(arm.animation_data.drivers) if arm.animation_data else 0,
        "actions": actions,
        "frame1_rest_err_mm": round(f1_err_mm, 4),
        "switch_max_delta_mm": sw_effects,
        "all_switches_off_finite": all_off_finite,
        "all_switches_off_squat_bbox_m": all_off_bbox_m,
    }


def test_import_fbx():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FINAL_FBX)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    m = meshes[0]
    a = arms[0]
    V46 = eval_verts(m, a, frame=46)
    V1 = eval_verts(m, a, frame=1)
    anim_disp_mm = float(np.linalg.norm(V46 - V1, axis=1).max() * 1000.0)
    return {
        "meshes": len(meshes),
        "mesh_names": [o.name for o in meshes],
        "verts": len(m.data.vertices),
        "faces": len(m.data.polygons),
        "vgroups": len(m.vertex_groups),
        "bones": len(a.data.bones),
        "actions": len(bpy.data.actions),
        "anim_f1_to_f46_max_disp_mm": round(anim_disp_mm, 1),
    }


def read_glb_mesh_names(path):
    """Parse GLB 2.0 JSON chunk directly to confirm exact exported mesh nodes (independent of importer helpers)."""
    import struct
    with open(path, "rb") as f:
        magic, version, length = struct.unpack("<III", f.read(12))
        assert magic == 0x46546C67 and version == 2, "Not a valid GLB 2.0 file"
        chunk_len, chunk_type = struct.unpack("<II", f.read(8))
        assert chunk_type == 0x4E4F534A, "First GLB chunk is not JSON"
        gltf = json.loads(f.read(chunk_len).decode("utf-8"))
    return [m.get("name", "") for m in gltf.get("meshes", [])]


def test_import_glb():
    glb_binary_meshes = read_glb_mesh_names(FINAL_GLB)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=FINAL_GLB)
    # Note: Blender's glTF importer creates a helper `Icosphere` custom bone-shape object for Armature display;
    # exclude it from body mesh count (raw GLB binary header is also directly asserted to have 1 mesh!).
    body_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "Icosphere"]
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    m = body_meshes[0]
    a = arms[0]
    for act in bpy.data.actions:
        if "Showcase" in act.name:
            if a.animation_data is None:
                a.animation_data_create()
            a.animation_data.action = act
            break
    V46 = eval_verts(m, a, frame=46)
    V1 = eval_verts(m, a, frame=1)
    anim_disp_mm = float(np.linalg.norm(V46 - V1, axis=1).max() * 1000.0)
    return {
        "glb_binary_meshes": glb_binary_meshes,
        "body_meshes": len(body_meshes),
        "mesh_names": [o.name for o in body_meshes],
        "verts": len(m.data.vertices),
        "faces": len(m.data.polygons),
        "vgroups": len(m.vertex_groups),
        "bones": len(a.data.bones),
        "actions": len(bpy.data.actions),
        "anim_f1_to_f46_max_disp_mm": round(anim_disp_mm, 1),
    }


def main():
    os.makedirs(QA_M6_DIR, exist_ok=True)
    report = {
        "blend_reopen_no_autoexec": test_blend_reopen(),
        "fbx_reimport": test_import_fbx(),
        "glb_reimport": test_import_glb(),
    }
    out_p = os.path.join(QA_M6_DIR, "export_verification.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    # Hard assertions
    b = report["blend_reopen_no_autoexec"]
    assert b["verts"] == 13345 and b["quads"] == 13334 and b["shape_keys"] == 0
    assert b["frame1_rest_err_mm"] < 0.05
    assert all(v > 0.5 for v in b["switch_max_delta_mm"].values()), f"Dead switch detected: {b['switch_max_delta_mm']}"
    assert report["fbx_reimport"]["meshes"] == 1 and report["fbx_reimport"]["verts"] == 13345
    assert report["fbx_reimport"]["anim_f1_to_f46_max_disp_mm"] > 50.0
    assert report["glb_reimport"]["glb_binary_meshes"] == ["RETOPO_Mesh"]
    assert report["glb_reimport"]["body_meshes"] == 1 and report["glb_reimport"]["verts"] == 13345
    assert report["glb_reimport"]["anim_f1_to_f46_max_disp_mm"] > 50.0
    print("[M6 Export Verification] ALL ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
