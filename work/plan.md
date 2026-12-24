# Retopology Plan — `@rikkecarine` Pure Anatomical Body (`RETOPO`)

```yaml
target_object: Target_Body_HighPoly   # Read-only 204,160-quad sculpted anatomical target (work/m2_rikkecarine_highpoly.blend)
retopo_object: RETOPO                 # Unit transform, 100% pure quads, exact X-symmetry
target_edge: 1.4 cm                   # Base torso/limb edge length; refined on joints, hands, feet, navel, clavicles
symmetry: x                           # Bilateral X=0 symmetry plane

regions:
  - id: RG_neck
    scheme: "20-edge concentric neck cylinder with planar closed LOOP_neck border for head decoupling"
    edge: 1.0 cm
  - id: RG_torso
    scheme: "Vertical anterior/posterior spine & abdominal bands wrapping horizontally around ribs, waist, and lats V-taper"
    edge: 1.5 cm
  - id: RG_shoulder_L
    scheme: "20-edge shoulder-sleeve cap surrounding 3-head deltoid & clean axilla compression band"
    edge: 1.2 cm
  - id: RG_arm_L
    scheme: "20-edge muscular biceps/triceps shaft expanding cleanly to 26-edge elbow crease/olecranon band, tapering to 20-edge wrist"
    edge: 1.1 cm
  - id: RG_pelvis_glute
    scheme: "High-density gluteal dome & crisp gluteal fold arc feeding smoothly into thigh-root inguinal loop"
    edge: 1.5 cm
  - id: RG_thigh_L
    scheme: "26-edge sweeping quad/hamstring cylinder reinforced with extra longitudinal rings across vastus lateralis & VMO"
    edge: 1.4 cm
  - id: RG_knee_L
    scheme: "30-edge patella & popliteal-fossa compression band for 0-135 deg deep squat folding"
    edge: 1.1 cm
  - id: RG_calf_L
    scheme: "26-edge high-set gastrocnemius tapering smoothly to 26-edge slender ankle & Achilles"
    edge: 1.2 cm
  - id: RG_hand_L
    scheme: "Preserved articulated 5-finger pure-quad hand locked during macro optimization"
  - id: RG_foot_L
    scheme: "Preserved articulated 5-toe flat-foot pure-quad base locked during macro optimization"

loops:
  - { group: LOOP_neck,        closed: true, edges: 20, purpose: "Decoupled head-fitting opening" }
  - { group: LOOP_underbust,   closed: true, edges: 42, purpose: "Ribcage & inframammary support" }
  - { group: LOOP_waist,       closed: true, edges: 44, purpose: "Hourglass waist & spine flexion band" }
  - { group: LOOP_high_hip,    closed: true, edges: 48, purpose: "Iliac crest & oblique transition" }
  - { group: LOOP_shoulder_L,  closed: true, edges: 20, purpose: "Left deltoid/axilla sleeve pivot" }
  - { group: LOOP_shoulder_R,  closed: true, edges: 20, purpose: "Right deltoid/axilla sleeve pivot" }
  - { group: LOOP_bicep_L,     closed: true, edges: 20, purpose: "Left biceps/triceps mid-belly" }
  - { group: LOOP_bicep_R,     closed: true, edges: 20, purpose: "Right biceps/triceps mid-belly" }
  - { group: LOOP_elbow_L,     closed: true, edges: 26, purpose: "Left elbow crease & olecranon" }
  - { group: LOOP_elbow_R,     closed: true, edges: 26, purpose: "Right elbow crease & olecranon" }
  - { group: LOOP_wrist_L,     closed: true, edges: 20, purpose: "Left wrist twist & hand interface" }
  - { group: LOOP_wrist_R,     closed: true, edges: 20, purpose: "Right wrist twist & hand interface" }
  - { group: LOOP_thigh_top_L, closed: true, edges: 26, purpose: "Left hip-root / inguinal-gluteal loop" }
  - { group: LOOP_thigh_top_R, closed: true, edges: 26, purpose: "Right hip-root / inguinal-gluteal loop" }
  - { group: LOOP_mid_thigh_L, closed: true, edges: 26, purpose: "Left sweeping vastus lateralis & rectus femoris" }
  - { group: LOOP_mid_thigh_R, closed: true, edges: 26, purpose: "Right sweeping vastus lateralis & rectus femoris" }
  - { group: LOOP_knee_L,      closed: true, edges: 30, purpose: "Left patella & popliteal crease" }
  - { group: LOOP_knee_R,      closed: true, edges: 30, purpose: "Right patella & popliteal crease" }
  - { group: LOOP_calf_L,      closed: true, edges: 26, purpose: "Left gastrocnemius peak" }
  - { group: LOOP_calf_R,      closed: true, edges: 26, purpose: "Right gastrocnemius peak" }
  - { group: LOOP_ankle_L,     closed: true, edges: 26, purpose: "Left slender ankle & foot interface" }
  - { group: LOOP_ankle_R,     closed: true, edges: 26, purpose: "Right slender ankle & foot interface" }

protect: [LOOP_neck border, articulated 5-finger hands, articulated 5-toe feet]
```
