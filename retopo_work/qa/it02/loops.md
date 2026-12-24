# Loop / opening check - RETOPO

mesh: control; overall: **PASS**

## Vertex-group loops and arcs

| group | expect | verts | ok | traced edges | problems / ends |
|---|---|---|---|---|---|
| LOOP_ankle_L | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_ankle_R | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_bicep_L | closed | 20 | yes | 20, 20, 20, 20 |  |
| LOOP_bicep_R | closed | 20 | yes | 20, 20, 20, 20 |  |
| LOOP_calf_L | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_calf_R | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_elbow_L | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_elbow_R | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_high_hip | closed | 48 | yes | 48, 48, 48, 48 |  |
| LOOP_knee_L | closed | 30 | yes | 30, 30, 30, 30 |  |
| LOOP_knee_R | closed | 30 | yes | 30, 30, 30, 30 |  |
| LOOP_mid_thigh_L | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_mid_thigh_R | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_neck | closed | 20 | yes | 20, 20, 20, 20 |  |
| LOOP_shoulder_L | closed | 20 | yes | 20, 20, 20, 20 |  |
| LOOP_shoulder_R | closed | 20 | yes | 20, 20, 20, 20 |  |
| LOOP_thigh_top_L | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_thigh_top_R | closed | 26 | yes | 26, 26, 26, 26 |  |
| LOOP_underbust | closed | 42 | yes | 42, 42, 42, 42 |  |
| LOOP_waist | closed | 44 | yes | 44, 44, 44, 44 |  |
| LOOP_wrist_L | closed | 20 | yes | 20, 20, 20, 20 |  |
| LOOP_wrist_R | closed | 20 | yes | 20, 20, 20, 20 |  |

## Openings (open borders)

| # | edges | closed | perimeter | centroid | first verts |
|---|---|---|---|---|---|
| 0 | 20 | True | 0.2425 | [0.0, 0.028412, 1.465241] | [12744, 12763, 12762, 12769, 12764, 12765] |

Connectivity only: shape, spacing and deformation are checked separately (retopo_metrics.py, retopo_views.py, pose tests).
