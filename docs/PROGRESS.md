# `neon_body`（`rikkecarine` 分支）建模与绑定进度账本

> **分支**：`rikkecarine`（`main` 未改动） | **目标**：Instagram 博主 `@rikkecarine` 健美 X 型纯净素体（`LOOP_neck` 20 边闭合颈口解耦，零形态键全辅助骨修形，推进至 M6 交付并完成 v2 解剖与两轮盲审精修）

## 里程碑进度

| 阶段 | 名称 | 状态 | 核心产物 |
|---|---|---|---|
| **Phase 0** | 分支创建、Blender 5.2.6 & 两套 Skill 初始化、参考图与原模测绘 | ✅ 已完成 | `scripts/setup_env.sh`, `docs/FEASIBILITY_ANALYSIS.md`, `docs/MODELING_PLAN.md` |
| **Milestone 1 (v2)** | 固定 8 机位 QA 管线 + 立体腰腹/平滑后侧腿线解剖重塑 Blockout | ✅ 已完成 | `work/m1_rikkecarine_blockout.blend`, `qa/m1/proportions_m1.json` |
| **Milestone 2 (v2.2)** | 204k 纯四边面水密肌肉解剖高模精雕 (`Target_Body_HighPoly`) | ✅ 已完成 | `work/m2_rikkecarine_highpoly.blend`, `qa/m2/sheet_highpoly_{clay,closeups}.png` |
| **Milestone 3 (v2.2)** | 生产级纯四边面重拓扑（22/22 闭环、静息自交 `106→0`、内膝净空 `4.2mm`、`RG_shoulder SJ=0.861`） | ✅ 已完成 | `work/m3_rikkecarine_retopo.blend`, `retopo_work/report.md` |
| **Milestone 4 (v2.2)** | 5 层骨架质心定骨、`SWING_TWIST_Y` 3 段分转、6 圈无阶跃肩部蒙皮与收紧膝部过渡、IK 极向角标定 | ✅ 已完成 | `work/m4_rikkecarine_base_rig.blend`, `qa/m4/` |
| **Milestone 5 (v2.2)** | 42 辅助骨全姿态修形（0 形态键、147 简单驱动、6 组独立开关；`aux_patella`/`aux_popliteal` 挂 `thigh` 封缝去尖嘴） | ✅ 已完成 | `work/m5_rikkecarine_corrective_final.blend`, `qa/m5/v2d_*`, `qa/rig_audit.json` |
| **Milestone 6 (v2.2)** | 健美/深蹲/行走动作演示片（修正过顶掌心、零穿插拳击握拳、C1 Hermite 步态）+ 净场景 `.blend/.fbx/.glb` + 两轮独立盲审 & `audit.py gate` 放行 | ✅ 已完成 | `deliverables/rikkecarine_body_final.{blend,fbx,glb}`, `deliverables/rikkecarine_qa_reel.mp4`, `docs/DELIVERY_REPORT.md` |
