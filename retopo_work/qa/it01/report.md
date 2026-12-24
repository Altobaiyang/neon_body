# Retopology QA - RETOPO

**Overall gates: FAIL**

## Counts
- verts 13345, edges 26678, faces 13334 (quads 13334, tris 0, ngons 0, quad ratio 1.0000)
- components 1, boundary loops 1, Euler 1
- poles 890 | interior valence {3: 450, 4: 12435, 5: 434, 6: 6} | boundary valence {3: 20} | max pole cluster 5

## Edge flow
- paths 2178 (closed loops 390), samples 24890
- high-frequency wobble p95 17.296 deg, max 241.937 deg
- curvature change p95 20.450 deg; zig-zag ratio 0.0282
- spacing ratio along paths p95 2.023

## Quads
- all: SJ min -0.845, SJ p05 0.708, angle dev p95 44.308
- regular: angle dev p95 30.346, aspect p95 2.931, ortho |cos| p95 0.406, opposite-edge angle p95 16.185
- density: neighbour area ratio p95 2.368

## Surface fit (relative to mean edge length)
- forward_vertices: mean 0.0009, p95 0.0035, max 0.1707
- forward_face_centers: mean 0.0369, p95 0.1055, max 0.3427
- backward: mean 0.0254, p95 0.0811, max 0.4855

## Regions
| region | faces | tris | poles | SJ min | wobble p95 | zig-zag | spacing p95 |
|---|---|---|---|---|---|---|---|
| LOOP_neck | 0 | 0 | 0 | n/a | 13.366 | 0.000 | 1.136 |
| LOOP_underbust | 0 | 0 | 0 | n/a | 2.619 | 0.000 | 1.197 |
| LOOP_waist | 0 | 0 | 0 | n/a | 3.683 | 0.011 | 1.182 |
| LOOP_high_hip | 0 | 0 | 0 | n/a | 4.779 | 0.000 | 1.181 |
| LOOP_shoulder_L | 0 | 0 | 0 | n/a | 47.504 | 0.025 | 1.587 |
| LOOP_bicep_L | 0 | 0 | 0 | n/a | 0.919 | 0.000 | 1.107 |
| LOOP_elbow_L | 0 | 0 | 0 | n/a | 6.007 | 0.000 | 1.221 |
| LOOP_wrist_L | 0 | 0 | 0 | n/a | 3.819 | 0.000 | 1.099 |
| LOOP_thigh_top_L | 0 | 0 | 0 | n/a | 1.421 | 0.000 | 1.180 |
| LOOP_mid_thigh_L | 0 | 0 | 0 | n/a | 0.680 | 0.000 | 1.152 |
| LOOP_knee_L | 0 | 0 | 0 | n/a | 2.148 | 0.000 | 1.097 |
| LOOP_calf_L | 0 | 0 | 0 | n/a | 0.432 | 0.000 | 1.096 |
| LOOP_ankle_L | 0 | 0 | 0 | n/a | 1.170 | 0.000 | 1.064 |
| LOOP_shoulder_R | 0 | 0 | 0 | n/a | 47.504 | 0.025 | 1.587 |
| LOOP_bicep_R | 0 | 0 | 0 | n/a | 0.919 | 0.000 | 1.107 |
| LOOP_elbow_R | 0 | 0 | 0 | n/a | 6.007 | 0.000 | 1.221 |
| LOOP_wrist_R | 0 | 0 | 0 | n/a | 3.819 | 0.000 | 1.099 |
| LOOP_thigh_top_R | 0 | 0 | 0 | n/a | 1.421 | 0.000 | 1.180 |
| LOOP_mid_thigh_R | 0 | 0 | 0 | n/a | 0.680 | 0.000 | 1.152 |
| LOOP_knee_R | 0 | 0 | 0 | n/a | 2.148 | 0.000 | 1.097 |
| LOOP_calf_R | 0 | 0 | 0 | n/a | 0.432 | 0.000 | 1.096 |
| LOOP_ankle_R | 0 | 0 | 0 | n/a | 1.170 | 0.000 | 1.064 |
| RG_neck | 130 | 0 | 8 | 0.729 | 19.792 | 0.054 | 1.592 |
| RG_torso | 1620 | 0 | 84 | 0.207 | 9.240 | 0.001 | 1.360 |
| RG_pelvis_glute | 518 | 0 | 10 | 0.285 | 7.307 | 0.003 | 1.238 |
| RG_shoulder_L | 112 | 0 | 0 | 0.179 | 31.506 | 0.026 | 1.539 |
| RG_shoulder_R | 112 | 0 | 0 | 0.179 | 31.506 | 0.026 | 1.539 |
| RG_arm_L | 613 | 0 | 8 | 0.759 | 2.582 | 0.000 | 1.140 |
| RG_arm_R | 613 | 0 | 8 | 0.759 | 2.582 | 0.000 | 1.140 |
| RG_hand_L | 1546 | 0 | 202 | 0.109 | 30.272 | 0.051 | 2.728 |
| RG_hand_R | 1546 | 0 | 202 | 0.109 | 30.272 | 0.051 | 2.728 |
| RG_thigh_L | 494 | 0 | 2 | 0.781 | 1.273 | 0.000 | 1.160 |
| RG_thigh_R | 494 | 0 | 2 | 0.781 | 1.273 | 0.000 | 1.160 |
| RG_knee_L | 200 | 0 | 6 | 0.541 | 5.367 | 0.002 | 1.226 |
| RG_knee_R | 200 | 0 | 6 | 0.541 | 5.367 | 0.002 | 1.226 |
| RG_calf_L | 824 | 0 | 0 | 0.918 | 0.570 | 0.000 | 1.115 |
| RG_calf_R | 824 | 0 | 0 | 0.918 | 0.570 | 0.000 | 1.115 |
| RG_foot_L | 1453 | 0 | 176 | -0.845 | 27.734 | 0.074 | 2.853 |
| RG_foot_R | 1453 | 0 | 176 | -0.845 | 27.734 | 0.074 | 2.853 |
| LOCK | 5998 | 0 | 756 | -0.845 | 29.056 | 0.062 | 2.801 |

## Gates
| gate | value | limit | result |
|---|---|---|---|
| topology.ngons | 0.0 | <= 0 | PASS |
| topology.nonmanifold_edges | 0.0 | <= 0 | PASS |
| topology.nonmanifold_verts | 0.0 | <= 0 | PASS |
| topology.orientation_inconsistent_edges | 0.0 | <= 0 | PASS |
| topology.degenerate_faces | 0.0 | <= 0 | PASS |
| topology.duplicate_verts | 0.0 | <= 0 | PASS |
| topology.duplicate_faces | 0.0 | <= 0 | PASS |
| topology.loose_verts | 0.0 | <= 0 | PASS |
| topology.loose_edges | 0.0 | <= 0 | PASS |
| quads.all.sj_min | -0.845 | >= 0.3 | **FAIL** |
| quads.all.sj_p05 | 0.7085 | >= 0.6 | PASS |
| quads.regular.angle_dev_p95_deg | 30.3458 | <= 25.0 | **FAIL** |
| quads.regular.aspect_p95 | 2.9305 | <= 2.0 | **FAIL** |
| quads.regular.ortho_cos_p95 | 0.4056 | <= 0.26 | **FAIL** |
| quads.regular.opp_edge_angle_p95_deg | 16.185 | <= 15.0 | **FAIL** |
| edge_flow.hf_residual_p95_deg | 17.2961 | <= 3.0 | **FAIL** |
| edge_flow.hf_residual_max_deg | 241.937 | <= 10.0 | **FAIL** |
| edge_flow.dturn_p95_deg | 20.4498 | <= 5.0 | **FAIL** |
| edge_flow.zigzag_ratio | 0.0282 | <= 0.03 | PASS |
| edge_flow.spacing_ratio_p95 | 2.0227 | <= 1.35 | **FAIL** |
| density.area_ratio_p95 | 2.3685 | <= 1.6 | **FAIL** |
| poles.max_cluster_size | 5.0 | <= 4 | **FAIL** |
| surface.forward_vertices.p95 | 0.0035 | <= 0.05 | PASS |
| surface.backward.p95 | 0.0811 | <= 0.25 | PASS |
| surface.backward.max | 0.4855 | <= 0.75 | PASS |
