#!/usr/bin/env python3
"""Single-source-of-truth anatomical specification (spec_v4.json) for v4 @rikkecarine rebuild."""
import json
import os


def build_default_spec():
    """Return complete Section 3.1/3.2/3.3 parameter spec for Tier A & Tier B."""
    return {
        "schema_version": "4.3",
        "anchor_subject": "@rikkecarine (Rikke Carine Gronlund)",
        "anchor_images": [
            "references/original_images/02_rikkecarine_ig_profile_grid1.png",
            "references/original_images/03_rikkecarine_ig_grid2_front_back_quads.png",
            "references/original_images/04_rikkecarine_ig_grid3_double_biceps_back.png",
            "references/original_images/05_rikkecarine_ig_grid4_fullbody_side.png",
            "references/original_images/06_rikkecarine_ig_grid5_glute_back_side.png",
        ],
        "coordinate_convention": {
            "forward": "-Y",
            "backward": "+Y",
            "up": "+Z",
            "character_left": "+X",
            "units": "meters",
        },
        "global": {
            "height_m": 1.700,
            "head_height_m": 0.236,
            "head_to_body_ratio": 7.203,
            "cranial_depth_m": 0.180,
            "cranial_width_m": 0.148,
        },
        "vertical_landmarks_m": {
            "crown": 1.700,
            "eye_line": 1.590,
            "chin": 1.464,
            "neck_min": 1.430,
            "acromion_top": 1.400,
            "shoulder_center": 1.370,
            "bust_peak": 1.225,
            "underbust": 1.150,
            "waist_min": 1.075,
            "navel": 1.020,
            "iliac_crest": 0.985,
            "hip_center": 0.875,
            "trochanter_hip_peak": 0.855,
            "crotch": 0.780,
            "infragluteal_fold": 0.765,
            "thigh_quad_peak": 0.680,
            "fingertip_hang_0deg": 0.672,
            "knee_center": 0.465,
            "calf_peak": 0.345,
            "ankle_min": 0.135,
            "ankle_center": 0.075,
            "sole": 0.000,
        },
        "skeletal_floor_m": {
            "asis_width": 0.255,
            "iliac_crest_bone_width": 0.280,
            "trochanter_bone_width": 0.330,
            "hip_joint_spacing": 0.175,
            "hip_joint_x": 0.0875,
            "shoulder_joint_spacing": 0.325,
            "shoulder_joint_x": 0.1625,
            "femur_len": 0.410,
            "tibia_len": 0.390,
            "ankle_height": 0.075,
            "upperarm_len": 0.285,
            "forearm_len": 0.238,
            "hand_len": 0.175,
            "wingspan_m": 1.721,
            "foot_len": 0.238,
            "foot_width": 0.090,
        },
        "rest_pose_deg": {
            "arm_a_pose_from_vertical": 40.0,
            "elbow_prebend_forward": 2.0,
            "hip_abduction_outward": 3.0,
            "shin_vertical_correction": -1.5,
            "knee_prebend_backward": 2.0,
            "target_inner_thigh_gap_mm": [6.0, 10.0],
        },
        "targets_cm": {
            "neck_width": [10.2, 10.8],
            "neck_depth": [9.6, 10.2],
            "neck_circ": [31.0, 33.0],
            "shoulder_width": [43.0, 44.5],
            "bust_width": [31.5, 33.0],
            "bust_depth": [26.0, 27.5],
            "bust_circ_convex": [91.0, 95.0],
            "bust_circ_mesh": [94.0, 99.0],
            "underbust_circ": [77.0, 80.0],
            "thigh_width_single": [19.5, 20.5],
            "thigh_circ_single": [61.0, 64.0],
            "knee_circ_single": [35.0, 36.5],
            "calf_circ_single": [36.0, 38.0],
            "ankle_circ_single": [20.5, 21.5],
            "upperarm_circ_single": [30.5, 33.5],
            "glute_back_proj_cm": [6.2, 7.8],
            "waist_d_over_w_min": 0.73,
        },
        "tiers": {
            "tier_A": {
                "label": "A档（严格原片态）",
                "waist_width_cm": 27.0,
                "waist_depth_cm": 19.8,
                "waist_circ_cm": 74.0,
                "hip_width_cm": 42.0,
                "hip_depth_cm": 28.0,
                "hip_circ_cm": 112.0,
                "whr_width_target": [0.62, 0.66],
                "whr_circ_target": [0.64, 0.68],
                "sdf_overrides": {
                    "waist_rx": 0.1345,
                    "waist_ry": 0.1000,
                    "abdomen_rx": 0.1460,
                    "hip_lat_rx": 0.2100,
                    "glute_max_y_back": 0.1680,
                    "glute_max_rx": 0.1140,
                    "glute_med_x_off": 0.1320,
                    "thigh_scale": 1.00,
                },
            },
            "tier_B": {
                "label": "B档（主推：原片收腹精炼态）",
                "waist_width_cm": 25.5,
                "waist_depth_cm": 19.0,
                "waist_circ_cm": 70.5,
                "hip_width_cm": 42.5,
                "hip_depth_cm": 28.5,
                "hip_circ_cm": 114.0,
                "whr_width_target": [0.59, 0.63],
                "whr_circ_target": [0.60, 0.64],
                "sdf_overrides": {
                    "waist_rx": 0.1270,
                    "waist_ry": 0.0945,
                    "abdomen_rx": 0.1410,
                    "hip_lat_rx": 0.2125,
                    "glute_max_y_back": 0.1720,
                    "glute_max_rx": 0.1165,
                    "glute_med_x_off": 0.1345,
                    "thigh_scale": 1.005,
                },
            },
        },
        "active_tier": "tier_B",
        "frozen": False,
    }


def save_spec(path, spec=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if spec is None:
        spec = build_default_spec()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
    return spec


if __name__ == "__main__":
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = os.path.join(repo, "work", "v4", "spec_v4.json")
    save_spec(out)
    print(f"Wrote {out}")
