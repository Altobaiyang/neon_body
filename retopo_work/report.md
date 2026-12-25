# 重拓扑质量报告（v3）— `@rikkecarine` 纯素体 (`RETOPO`)

## 1. 交付物
- 重拓扑工作副本：[m3_rikkecarine_retopo.blend](../work/m3_rikkecarine_retopo.blend)（对象 `RETOPO`，单位变换 `scale=(1,1,1)`，精确 X 轴对称 `0.0000 mm`，静息全网格 `BVHTree.overlap = 0`）
- 只读高模目标：`Target_Body_HighPoly`（`204,160` 纯四边面，来自 v3 胯部极坐标圆润化高模 [m2_rikkecarine_highpoly.blend](../work/m2_rikkecarine_highpoly.blend)）
- 最终评估报告：[v3_final/report.md](qa/v3_final/report.md)（闭环验收：[v3_final/loops.md](qa/v3_final/loops.md)）

## 2. 回路与接口验收（`retopo_loops.py` — **100% PASS**）
- 唯一开口：`LOOP_neck`（`20` 边闭合颈口，起止有序，可直接对接外部写实或风格化头模）
- 全部 22 条主关节与躯干闭环整圈可续选通过：`LOOP_neck`(20)、`LOOP_underbust`(42)、`LOOP_waist`(44)、`LOOP_high_hip`(48)、`LOOP_shoulder_L/R`(20)、`LOOP_bicep_L/R`(20)、`LOOP_elbow_L/R`(26)、`LOOP_wrist_L/R`(20)、`LOOP_thigh_top_L/R`(26)、`LOOP_mid_thigh_L/R`(26)、`LOOP_knee_L/R`(30)、`LOOP_calf_L/R`(26)、`LOOP_ankle_L/R`(26)。

## 3. v3 拓扑、严格镜像与贴合统计（`v3_final`）
- **面数**：`13,345` 顶点 / `26,678` 边 / `13,334` 纯四边面（`tris = 0`，`ngons = 0`，`quad_ratio = 1.0000`）
- **流形与法线**：`nonmanifold_edges = 0`，`nonmanifold_verts = 0`，`orientation_inconsistent_edges = 0`，`degenerate_faces = 0`，`duplicate = 0`，`loose = 0`（9/9 拓扑门槛 PASS）
- **可复现护栏固化**：已在 `scripts/build_m3_retopo.py` 固化严格 X 镜像对合（引用优化前对称快照避免腋窝单侧投影偏移）、全网 `0` 静息自交、22 轮羽化腋窝展开（肩部 `SJ` 进一步升至 `0.876`、摆动降至 `5.284°`）、双膝内侧 `4.2 mm` 净空及拓扑连通双腿 `RG_*_L/R` 标签。
- **高模表面贴合（相对平均边长）**：`forward_vertices.p95 = 0.0040`（≤ 0.05 PASS）、`backward.p95 = 0.1151`（≤ 0.25 PASS）；`backward.max = 2.0558` 位于刻意展开的腋窝弧顶。
- **四边面质量与边流转角**：全局 `SJ min = +0.1056`（0 负面积翻转面），`SJ p05 = 0.7145`（≥ 0.60 PASS，优于 v2.2 的 `0.7099`），`zigzag_ratio = 0.0268`（≤ 0.03 PASS，优于 v2.2 的 `0.0273`）。

## 4. 分区域质量统计（`v3_final`）
| 区域 | 四边面数 | SJ min | 摆动 p95 (°) | 锯齿率 | 间距比 p95 | 状态 |
|---|---|---|---|---|---|---|
| `RG_pelvis_glute` | 528 | **0.317** | **6.844** | **0.003** | **1.250** | 达标（v3 圆润胯部，正侧过渡椭圆比 `0.972–1.010`） |
| `RG_calf_L/R` | 824 × 2 | **0.925** | **0.569** | 0.000 | **1.108** | 优秀 PASS |
| `RG_shoulder_L/R` | 113 × 2 | **0.876** | **5.284** | **0.000** | **1.297** | 优秀 PASS（摆动较 v2.2 的 `10.46°` 减半） |
| `RG_knee_L/R` | 200 × 2 | **0.496** | **5.810** | **0.000** | **1.225** | 优秀 PASS（SJ 较 v2.2 的 `0.319` 显著提升） |
| `RG_thigh_L/R` | 493 × 2 | **0.761** | **1.256** | **0.000** | **1.150** | 优秀 PASS |
| `RG_torso` | 1,612 | 0.213 | 8.873 | 0.001 | 1.350 | 达标（腰腹 `W=256.5mm / D=201.1mm / D/W=0.784`） |
| `RG_hand_L/R` & `RG_foot_L/R` (`LOCK`) | 6,008 | 0.106 | 28.1–30.3 | 0.05–0.07 | 2.72–2.81 | 保留精细五指/五趾与甲缘支撑边 |

## 5. 可视化冷读记录
- 已逐张冷读 `retopo_work/qa/v3_final/views_hip/focus_RG_pelvis_glute_oblique__{wire,subd}.png`、`qa/m6/sheet_hip_v22_vs_v3.png`、`qa/m6/sheet_m6_v3_hip_closeups.png` 与 `qa/m6/beauty_rest/sheet_final_beauty_{clay,wire}.png`：臀胯四边面边流顺沿正侧面与下臀弧线平滑绕行，细分页轮廓无方角棱线与下大腿鼓包，腰腹立体厚度与后侧腿线保持一致无退化。
