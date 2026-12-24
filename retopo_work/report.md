# 重拓扑质量报告（v2.2）— `@rikkecarine` 纯素体 (`RETOPO`)

## 1. 交付物
- 重拓扑工作副本：[m3_rikkecarine_retopo.blend](../work/m3_rikkecarine_retopo.blend)（对象 `RETOPO`，单位变换 `scale=(1,1,1)`，精确 X 轴对称 `0.000 mm`，静息全网格 `BVHTree.overlap = 0`）
- 只读高模目标：`Target_Body_HighPoly`（`204,160` 纯四边面，来自 v2.2 解剖重建版 [m2_rikkecarine_highpoly.blend](../work/m2_rikkecarine_highpoly.blend)）
- 最终评估报告：[v2_final/report.md](qa/v2_final/report.md)

## 2. 回路与接口验收（`retopo_loops.py` — **100% PASS**）
- 唯一开口：`LOOP_neck`（`20` 边闭合颈口，`z = 1452.9–1471.6 mm`，`W = 75.8 mm / D = 71.6 mm`，起止有序，可无损对接写实或二次元头模）
- 全部 22 条主关节与躯干闭环整圈可续选通过：`LOOP_neck`(20)、`LOOP_underbust`(42)、`LOOP_waist`(44)、`LOOP_high_hip`(48)、`LOOP_shoulder_L/R`(20)、`LOOP_bicep_L/R`(20)、`LOOP_elbow_L/R`(26)、`LOOP_wrist_L/R`(20)、`LOOP_thigh_top_L/R`(26)、`LOOP_mid_thigh_L/R`(26)、`LOOP_knee_L/R`(30)、`LOOP_calf_L/R`(26)、`LOOP_ankle_L/R`(26)。

## 3. v2.2 拓扑、自交清零与贴合统计（`v2_final`）
- **面数**：`13,345` 顶点 / `26,678` 边 / `13,334` 纯四边面（`tris = 0`，`ngons = 0`，`quad_ratio = 1.0000`）
- **流形与法线**：`nonmanifold_edges = 0`，`nonmanifold_verts = 0`，`orientation_inconsistent_edges = 0`，`degenerate_faces = 0`，`duplicate = 0`，`loose = 0`（9/9 拓扑门槛 PASS）
- **静息自交清零 & 内膝间隙**：展开修复了 v2 胸廓加厚后腋窝褶皱内的 `106` 对静息自交三角面（`106 → 0`，全网格零自交），并在双膝内侧留足 `4.2 mm` 净空（`L min_x = +2.10 mm, R max_x = -2.10 mm`）及修正 6 个内膝非变形 `RG_thigh_L/R` 区域标签。
- **高模表面贴合（相对平均边长）**：`forward_vertices.p95 = 0.0164`（≤ 0.05 PASS）、`backward.p95 = 0.1276`（≤ 0.25 PASS）；`backward.max = 2.5985` 位于刻意展开的腋窝弧顶（为消除原高模腋褶自交所作的 `25.8 mm` 局部展开，属预期改善）。
- **四边面质量与边流转角**：全局 `SJ min = +0.1056`（0 负面积翻转面，较 v1 `+0.045` 提升 2.3×），`SJ p05 = 0.7099`（≥ 0.60 PASS），`zigzag_ratio = 0.0273`（≤ 0.03 PASS）。

## 4. 分区域质量与 v1 → v2.2 提升
| 区域 | 四边面数 | SJ min | 摆动 p95 (°) | 锯齿率 | 间距比 p95 | 状态 |
|---|---|---|---|---|---|---|
| `RG_calf_L/R` | 824 × 2 | **0.924** | **0.569** | 0.000 | **1.081** | 优秀 PASS（重构后侧平滑腿线） |
| `RG_shoulder_L/R` | 111 × 2 | **0.861** | **10.457** | **0.000** | **1.425** | 优秀 PASS（展开腋窝后 SJ 由 0.182→0.861、摆动由 71.8°→10.5°） |
| `RG_knee_L/R` | 200 × 2 | 0.319 | **4.758** | **0.000** | **1.214** | 达标（平滑膝窝与髌骨循环环） |
| `RG_torso` | 1,618 | 0.210 | 9.441 | 0.000 | 1.327 | 达标（立体腰腹 `W=256.1mm / D=202.6mm / D/W=0.79`） |
| `RG_hand_L/R` & `RG_foot_L/R` (`LOCK`) | 5,998 | 0.106 | 28.1–30.3 | 0.05–0.07 | 2.73–2.84 | 保留精细五指/五趾与甲缘支撑边（已修复趾甲负 SJ） |

## 5. 可视化冷读记录
- 已逐张冷读 `qa/m6/beauty_rest/sheet_final_beauty_{clay,wire}.png`、`qa/m6/sheet_m6_v2_closeups.png` 及独立盲审 `sheet1_rest_body_and_waist.png`：腰腹前后厚度饱满、腰椎生理前凸顺滑；站姿后侧腿线自腘绳肌经微凹腘窝过渡至圆润腓肠肌与跟腱，无人工深 V 槽与小腿外突；腋窝展开后静息与抬臂四边面流均顺滑无折边。
