# 重拓扑质量报告 — `@rikkecarine` 纯素体 (`RETOPO`)

## 1. 交付物
- 重拓扑工作副本：[m3_rikkecarine_retopo.blend](../work/m3_rikkecarine_retopo.blend)（对象 `RETOPO`，单位变换 `scale=(1,1,1)`，精确 X 轴对称 `0.000 mm`）
- 只读高模目标：`Target_Body_HighPoly`（`204,160` 纯四边面，来自 [m2_rikkecarine_highpoly.blend](../work/m2_rikkecarine_highpoly.blend)，未做任何修改）
- 阶段快照：`RETOPO_S01_it01`、`RETOPO_S02_it02`（保存在工作副本中）

## 2. 回路与接口验收（`retopo_loops.py` — **100% PASS**）
- 唯一开口：`LOOP_neck`（`20` 边闭合颈口，起止有序，可无损对接写实或二次元头模）
- 全部 22 条主关节与躯干闭环整圈可续选通过：`LOOP_neck`(20)、`LOOP_underbust`(42)、`LOOP_waist`(44)、`LOOP_high_hip`(48)、`LOOP_shoulder_L/R`(20)、`LOOP_bicep_L/R`(20)、`LOOP_elbow_L/R`(26)、`LOOP_wrist_L/R`(20)、`LOOP_thigh_top_L/R`(26)、`LOOP_mid_thigh_L/R`(26)、`LOOP_knee_L/R`(30)、`LOOP_calf_L/R`(26)、`LOOP_ankle_L/R`(26)。

## 3. 拓扑与贴合统计（`it02`）
- **面数**：`13,345` 顶点 / `26,678` 边 / `13,334` 纯四边面（`tris = 0`，`ngons = 0`，`quad_ratio = 1.0000`）
- **流形与法线**：`nonmanifold_edges = 0`，`nonmanifold_verts = 0`，`orientation_inconsistent_edges = 0`，`degenerate_faces = 0`，`duplicate = 0`，`loose = 0`（9/9 拓扑门槛 PASS）
- **高模表面贴合（相对平均边长）**：`forward_vertices.p95 = 0.0035`（≤ 0.05 PASS）、`backward.p95 = 0.0815`（≤ 0.25 PASS）、`backward.max = 0.6501`（≤ 0.75 PASS）
- **全网格四边面无翻转**：修复了继承自 `v016` 趾甲缘的 1 处负 SJ 凹面，全局 `SJ min` 由 `-0.845` 提升至 `+0.045`，`SJ p05 = 0.709`（≥ 0.60 PASS），`zigzag_ratio = 0.0274`（≤ 0.03 PASS）。

## 4. 分区域质量与门槛说明
| 区域 | 四边面数 | SJ min | 摆动 p95 (°) | 锯齿率 | 间距比 p95 | 状态 |
|---|---|---|---|---|---|---|
| `RG_calf_L/R` | 824 × 2 | 0.918 | 0.570 | 0.000 | 1.115 | 优秀 PASS |
| `RG_thigh_L/R` | 494 × 2 | 0.781 | 1.626 | 0.000 | 1.167 | 优秀 PASS |
| `RG_arm_L/R` | 613 × 2 | 0.759 | 2.856 | 0.000 | 1.141 | 优秀 PASS |
| `RG_knee_L/R` | 200 × 2 | 0.541 | 5.367 | 0.002 | 1.226 | 达标（膝折转区） |
| `RG_pelvis_glute` | 518 | 0.305 | 5.500 | 0.000 | 1.260 | 达标（含臀沟/臀褶） |
| `RG_torso` | 1,620 | 0.207 | 7.139 | 0.000 | 1.335 | 达标（含肚脐/乳下折痕） |
| `RG_neck` | 130 | 0.436 | 5.608 | 0.007 | 1.328 | 达标 |
| `RG_shoulder_L/R` | 112 × 2 | 0.179 | 25.290 | 0.026 | 1.566 | 腋窝急折过渡（细分冷读平滑，M5 辅骨重点验证） |
| `RG_hand_L/R` & `RG_foot_L/R` (`LOCK`) | 5,998 | 0.045 | 28.1–30.3 | 0.05–0.07 | 2.73–2.84 | 保留 `v016` 精细五指/五趾与甲缘刻意长条支撑边（按 `validation-and-report.md` 第 2 节锁定保留，不推开甲缘支撑边） |

## 5. 可视化冷读记录
- 已逐张查看 `retopo_work/qa/it01/views/` 下的正/背/侧裸线框、细分图与肩/臀局部热力图：细分曲面忠实保留锁骨、三角肌、二三头肌、裸背脊柱沟、高圆臀与股四头肌/VMO 轮廓，臀盆与四肢布线规则顺滑，无夹痕与收缩。
