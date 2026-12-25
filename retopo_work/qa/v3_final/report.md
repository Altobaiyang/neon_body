# Retopology QA - RETOPO

**Overall gates: FAIL**

## Counts
- verts 13345, edges 26678, faces 13334 (quads 13334, tris 0, ngons 0, quad ratio 1.0000)
- components 1, boundary loops 1, Euler 1
- poles 890 | interior valence {3: 450, 4: 12435, 5: 434, 6: 6} | boundary valence {3: 20} | max pole cluster 5

## Edge flow
- paths 2178 (closed loops 390), samples 24890
- high-frequency wobble p95 16.901 deg, max 191.133 deg
- curvature change p95 19.387 deg; zig-zag ratio 0.0268
- spacing ratio along paths p95 2.013

## Quads
- all: SJ min 0.106, SJ p05 0.714, angle dev p95 43.867
- regular: angle dev p95 29.357, aspect p95 2.874, ortho |cos| p95 0.387, opposite-edge angle p95 15.819
- density: neighbour area ratio p95 2.359

## Surface fit (relative to mean edge length)
- forward_vertices: mean 0.0238, p95 0.0040, max 1.9614
- forward_face_centers: mean 0.0590, p95 0.1408, max 2.0040
- backward: mean 0.0489, p95 0.1151, max 2.0558

## Regions
| region | faces | tris | poles | SJ min | wobble p95 | zig-zag | spacing p95 |
|---|---|---|---|---|---|---|---|
| LOOP_neck | 0 | 0 | 0 | n/a | 13.224 | 0.000 | 1.139 |
| LOOP_underbust | 0 | 0 | 0 | n/a | 3.028 | 0.000 | 1.202 |
| LOOP_waist | 0 | 0 | 0 | n/a | 3.663 | 0.011 | 1.169 |
| LOOP_high_hip | 0 | 0 | 0 | n/a | 4.701 | 0.000 | 1.197 |
| LOOP_shoulder_L | 0 | 0 | 0 | n/a | 7.658 | 0.000 | 1.414 |
| LOOP_bicep_L | 0 | 0 | 0 | n/a | 1.124 | 0.000 | 1.084 |
| LOOP_elbow_L | 0 | 0 | 0 | n/a | 6.131 | 0.000 | 1.216 |
| LOOP_wrist_L | 0 | 0 | 0 | n/a | 2.844 | 0.000 | 1.086 |
| LOOP_thigh_top_L | 0 | 0 | 0 | n/a | 1.182 | 0.000 | 1.163 |
| LOOP_mid_thigh_L | 0 | 0 | 0 | n/a | 0.689 | 0.000 | 1.142 |
| LOOP_knee_L | 0 | 0 | 0 | n/a | 2.069 | 0.000 | 1.106 |
| LOOP_calf_L | 0 | 0 | 0 | n/a | 0.316 | 0.000 | 1.092 |
| LOOP_ankle_L | 0 | 0 | 0 | n/a | 1.072 | 0.000 | 1.065 |
| LOOP_shoulder_R | 0 | 0 | 0 | n/a | 7.658 | 0.000 | 1.414 |
| LOOP_bicep_R | 0 | 0 | 0 | n/a | 1.124 | 0.000 | 1.084 |
| LOOP_elbow_R | 0 | 0 | 0 | n/a | 6.131 | 0.000 | 1.216 |
| LOOP_wrist_R | 0 | 0 | 0 | n/a | 2.844 | 0.000 | 1.086 |
| LOOP_thigh_top_R | 0 | 0 | 0 | n/a | 1.182 | 0.000 | 1.163 |
| LOOP_mid_thigh_R | 0 | 0 | 0 | n/a | 0.689 | 0.000 | 1.142 |
| LOOP_knee_R | 0 | 0 | 0 | n/a | 2.069 | 0.000 | 1.106 |
| LOOP_calf_R | 0 | 0 | 0 | n/a | 0.316 | 0.000 | 1.092 |
| LOOP_ankle_R | 0 | 0 | 0 | n/a | 1.072 | 0.000 | 1.065 |
| RG_neck | 134 | 0 | 8 | 0.353 | 6.738 | 0.000 | 1.264 |
| RG_torso | 1612 | 0 | 84 | 0.213 | 8.873 | 0.001 | 1.350 |
| RG_pelvis_glute | 528 | 0 | 10 | 0.317 | 6.844 | 0.003 | 1.250 |
| RG_shoulder_L | 113 | 0 | 0 | 0.876 | 5.284 | 0.000 | 1.297 |
| RG_shoulder_R | 113 | 0 | 0 | 0.876 | 5.284 | 0.000 | 1.297 |
| RG_arm_L | 611 | 0 | 8 | 0.769 | 2.803 | 0.000 | 1.140 |
| RG_arm_R | 611 | 0 | 8 | 0.769 | 2.803 | 0.000 | 1.140 |
| RG_hand_L | 1551 | 0 | 202 | 0.106 | 30.304 | 0.051 | 2.723 |
| RG_hand_R | 1551 | 0 | 202 | 0.106 | 30.304 | 0.051 | 2.723 |
| RG_thigh_L | 493 | 0 | 2 | 0.761 | 1.256 | 0.000 | 1.150 |
| RG_thigh_R | 493 | 0 | 2 | 0.761 | 1.256 | 0.000 | 1.150 |
| RG_knee_L | 200 | 0 | 6 | 0.496 | 5.810 | 0.000 | 1.225 |
| RG_knee_R | 200 | 0 | 6 | 0.496 | 5.810 | 0.000 | 1.225 |
| RG_calf_L | 824 | 0 | 0 | 0.925 | 0.569 | 0.000 | 1.108 |
| RG_calf_R | 824 | 0 | 0 | 0.925 | 0.569 | 0.000 | 1.108 |
| RG_foot_L | 1453 | 0 | 176 | 0.115 | 28.131 | 0.074 | 2.808 |
| RG_foot_R | 1453 | 0 | 176 | 0.115 | 28.131 | 0.074 | 2.808 |
| LOCK | 6008 | 0 | 756 | 0.106 | 29.457 | 0.062 | 2.777 |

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
| quads.all.sj_min | 0.1056 | >= 0.3 | **FAIL** |
| quads.all.sj_p05 | 0.7145 | >= 0.6 | PASS |
| quads.regular.angle_dev_p95_deg | 29.3569 | <= 25.0 | **FAIL** |
| quads.regular.aspect_p95 | 2.8745 | <= 2.0 | **FAIL** |
| quads.regular.ortho_cos_p95 | 0.387 | <= 0.26 | **FAIL** |
| quads.regular.opp_edge_angle_p95_deg | 15.8195 | <= 15.0 | **FAIL** |
| edge_flow.hf_residual_p95_deg | 16.9007 | <= 3.0 | **FAIL** |
| edge_flow.hf_residual_max_deg | 191.1331 | <= 10.0 | **FAIL** |
| edge_flow.dturn_p95_deg | 19.3874 | <= 5.0 | **FAIL** |
| edge_flow.zigzag_ratio | 0.0268 | <= 0.03 | PASS |
| edge_flow.spacing_ratio_p95 | 2.0135 | <= 1.35 | **FAIL** |
| density.area_ratio_p95 | 2.3587 | <= 1.6 | **FAIL** |
| poles.max_cluster_size | 5.0 | <= 4 | **FAIL** |
| surface.forward_vertices.p95 | 0.004 | <= 0.05 | PASS |
| surface.backward.p95 | 0.1151 | <= 0.25 | PASS |
| surface.backward.max | 2.0558 | <= 0.75 | **FAIL** |
