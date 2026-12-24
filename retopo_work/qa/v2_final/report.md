# Retopology QA - RETOPO

**Overall gates: FAIL**

## Counts
- verts 13345, edges 26678, faces 13334 (quads 13334, tris 0, ngons 0, quad ratio 1.0000)
- components 1, boundary loops 1, Euler 1
- poles 890 | interior valence {3: 450, 4: 12435, 5: 434, 6: 6} | boundary valence {3: 20} | max pole cluster 5

## Edge flow
- paths 2178 (closed loops 390), samples 24890
- high-frequency wobble p95 17.085 deg, max 191.133 deg
- curvature change p95 19.529 deg; zig-zag ratio 0.0273
- spacing ratio along paths p95 2.018

## Quads
- all: SJ min 0.106, SJ p05 0.710, angle dev p95 44.049
- regular: angle dev p95 29.198, aspect p95 2.835, ortho |cos| p95 0.378, opposite-edge angle p95 15.908
- density: neighbour area ratio p95 2.368

## Surface fit (relative to mean edge length)
- forward_vertices: mean 0.0242, p95 0.0164, max 2.0425
- forward_face_centers: mean 0.0600, p95 0.1575, max 2.1227
- backward: mean 0.0515, p95 0.1276, max 2.5985

## Regions
| region | faces | tris | poles | SJ min | wobble p95 | zig-zag | spacing p95 |
|---|---|---|---|---|---|---|---|
| LOOP_neck | 0 | 0 | 0 | n/a | 13.223 | 0.000 | 1.139 |
| LOOP_underbust | 0 | 0 | 0 | n/a | 2.262 | 0.000 | 1.167 |
| LOOP_waist | 0 | 0 | 0 | n/a | 3.820 | 0.011 | 1.152 |
| LOOP_high_hip | 0 | 0 | 0 | n/a | 4.459 | 0.000 | 1.173 |
| LOOP_shoulder_L | 0 | 0 | 0 | n/a | 13.232 | 0.000 | 1.419 |
| LOOP_bicep_L | 0 | 0 | 0 | n/a | 9.396 | 0.000 | 1.464 |
| LOOP_elbow_L | 0 | 0 | 0 | n/a | 6.159 | 0.000 | 1.223 |
| LOOP_wrist_L | 0 | 0 | 0 | n/a | 2.844 | 0.000 | 1.086 |
| LOOP_thigh_top_L | 0 | 0 | 0 | n/a | 1.221 | 0.000 | 1.163 |
| LOOP_mid_thigh_L | 0 | 0 | 0 | n/a | 0.632 | 0.000 | 1.110 |
| LOOP_knee_L | 0 | 0 | 0 | n/a | 2.021 | 0.000 | 1.097 |
| LOOP_calf_L | 0 | 0 | 0 | n/a | 0.355 | 0.000 | 1.067 |
| LOOP_ankle_L | 0 | 0 | 0 | n/a | 0.965 | 0.000 | 1.061 |
| LOOP_shoulder_R | 0 | 0 | 0 | n/a | 13.232 | 0.000 | 1.419 |
| LOOP_bicep_R | 0 | 0 | 0 | n/a | 9.396 | 0.000 | 1.464 |
| LOOP_elbow_R | 0 | 0 | 0 | n/a | 6.159 | 0.000 | 1.223 |
| LOOP_wrist_R | 0 | 0 | 0 | n/a | 2.844 | 0.000 | 1.086 |
| LOOP_thigh_top_R | 0 | 0 | 0 | n/a | 1.221 | 0.000 | 1.163 |
| LOOP_mid_thigh_R | 0 | 0 | 0 | n/a | 0.632 | 0.000 | 1.110 |
| LOOP_knee_R | 0 | 0 | 0 | n/a | 2.021 | 0.000 | 1.097 |
| LOOP_calf_R | 0 | 0 | 0 | n/a | 0.355 | 0.000 | 1.067 |
| LOOP_ankle_R | 0 | 0 | 0 | n/a | 0.965 | 0.000 | 1.061 |
| RG_neck | 130 | 0 | 8 | 0.287 | 7.013 | 0.007 | 1.285 |
| RG_torso | 1618 | 0 | 84 | 0.210 | 9.441 | 0.000 | 1.327 |
| RG_pelvis_glute | 518 | 0 | 10 | 0.307 | 6.030 | 0.000 | 1.249 |
| RG_shoulder_L | 111 | 0 | 0 | 0.861 | 10.457 | 0.000 | 1.425 |
| RG_shoulder_R | 111 | 0 | 0 | 0.861 | 10.457 | 0.000 | 1.425 |
| RG_arm_L | 612 | 0 | 8 | 0.786 | 5.005 | 0.004 | 1.135 |
| RG_arm_R | 612 | 0 | 8 | 0.786 | 5.005 | 0.004 | 1.135 |
| RG_hand_L | 1551 | 0 | 202 | 0.106 | 30.304 | 0.051 | 2.723 |
| RG_hand_R | 1551 | 0 | 202 | 0.106 | 30.304 | 0.051 | 2.723 |
| RG_thigh_L | 494 | 0 | 2 | 0.775 | 1.150 | 0.000 | 1.127 |
| RG_thigh_R | 494 | 0 | 2 | 0.775 | 1.150 | 0.000 | 1.127 |
| RG_knee_L | 200 | 0 | 6 | 0.319 | 4.758 | 0.000 | 1.214 |
| RG_knee_R | 200 | 0 | 6 | 0.319 | 4.758 | 0.000 | 1.214 |
| RG_calf_L | 824 | 0 | 0 | 0.924 | 0.569 | 0.000 | 1.081 |
| RG_calf_R | 824 | 0 | 0 | 0.924 | 0.569 | 0.000 | 1.081 |
| RG_foot_L | 1453 | 0 | 176 | 0.115 | 27.703 | 0.075 | 2.853 |
| RG_foot_R | 1453 | 0 | 176 | 0.115 | 27.703 | 0.075 | 2.853 |
| LOCK | 6008 | 0 | 756 | 0.106 | 29.326 | 0.063 | 2.800 |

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
| quads.all.sj_p05 | 0.7099 | >= 0.6 | PASS |
| quads.regular.angle_dev_p95_deg | 29.1982 | <= 25.0 | **FAIL** |
| quads.regular.aspect_p95 | 2.8346 | <= 2.0 | **FAIL** |
| quads.regular.ortho_cos_p95 | 0.3782 | <= 0.26 | **FAIL** |
| quads.regular.opp_edge_angle_p95_deg | 15.9084 | <= 15.0 | **FAIL** |
| edge_flow.hf_residual_p95_deg | 17.0854 | <= 3.0 | **FAIL** |
| edge_flow.hf_residual_max_deg | 191.1331 | <= 10.0 | **FAIL** |
| edge_flow.dturn_p95_deg | 19.5294 | <= 5.0 | **FAIL** |
| edge_flow.zigzag_ratio | 0.0273 | <= 0.03 | PASS |
| edge_flow.spacing_ratio_p95 | 2.0179 | <= 1.35 | **FAIL** |
| density.area_ratio_p95 | 2.3679 | <= 1.6 | **FAIL** |
| poles.max_cluster_size | 5.0 | <= 4 | **FAIL** |
| surface.forward_vertices.p95 | 0.0164 | <= 0.05 | PASS |
| surface.backward.p95 | 0.1276 | <= 0.25 | PASS |
| surface.backward.max | 2.5985 | <= 0.75 | **FAIL** |
