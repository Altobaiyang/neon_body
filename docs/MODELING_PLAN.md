# `@rikkecarine` 纯素体建模、重拓扑与全辅助骨绑定六阶段执行计划（v1–v3 归档）

> **最新规划**：v4 全新重开计划（单一锚定 `@rikkecarine` 实拍真实比例、四级解剖多体块 SDF/体素高模细则、重做写实头部、`28k–34k` 均衡重拓扑与 4+1 UDIM UV、Blender 5.2.6 专用动画绑定与反算形态键修形）已更新至 **v4.3 执行定稿**，详见 **[`docs/V4_REBUILD_PLAN.md`](V4_REBUILD_PLAN.md)**。下方保留 v1–v3 历史执行计划不变。

> **分支**：`rikkecarine` | **交付形态**：纯净解剖素体（标准 20 边闭合颈口 `LOOP_neck` 解耦，无服装层）| **目标深度**：全流程推进至 **Milestone 6**（含全辅助骨修形、独立无上下文子代理盲审、动作 QA 演示与多格式导出）。

## 里程碑总览

| 阶段 | 核心产出 | 硬门槛（Gate） |
|---|---|---|
| **Phase 0** | 独立分支 `rikkecarine`、`Blender 5.2.6 LTS` + 两套开源 Skill 冒烟通过、素材只读解包 | `kb.py` 728 条 + `blender_smoketest.py` PASS |
| **Milestone 1** | `scripts/qa_render.py`、`scripts/measure_body.py`、`scripts/build_m1_blockout.py`、`work/m1_rikkecarine_blockout.blend`、三档（修长/标准/强壮）与 8 视角剪影/灰模/线框图 | 严格对称 `<0.5 mm`、`z_min=0`、截面比值对齐 `rikkecarine` X 型基准、8 视角冷读达标 |
| **Milestone 2** | `scripts/build_m2_highpoly.py`、`work/m2_rikkecarine_highpoly.blend`（水密解剖高模 `Target_Body_HighPoly`）、8 剖面法线检查与 8 视角斜光粘土图 | `0` 非流形/`0` 破洞、三角肌/背阔肌/臀/股四头肌/VMO/小腿肌群解剖真实、无充气感或法线反转 |
| **Milestone 3** | `work/plan.md`、`scripts/build_m3_retopo.py`、`work/m3_rikkecarine_retopo.blend`、`retopo_work/qa/` | `100%` 纯四边面（`tri=0, ngon=0`）、`retopo_loops.py` 与 `retopo_metrics.py` 退出码 `0`、裸线/细分/热图逐张冷读通过 |
| **Milestone 4** | `scripts/build_m4_base_rig.py`、`work/m4_rikkecarine_base_rig.blend`、`audit.py` 账本、无修形必测姿势扫描基线 | 关节环质心定骨、路径无关扭转分转骨、`bl_scan.py mirror` 零单侧异常、基础权重零泄漏 |
| **Milestone 5** | `scripts/build_m5_corrective.py`、`work/m5_rikkecarine_corrective_final.blend`、健美大肌群全辅助骨修形（零躯干形态键、每组独立开关）+ **独立无历史上下文子代理盲审** | `bl_check.py fold/ring` 与 `--preset shoulder/hip` 达标、开关关闭不崩塌、独立盲审真问题全清零、`audit.py gate` 通过 |
| **Milestone 6** | `scripts/build_m6_motion_deliver.py`、`deliverables/`（`.blend` / `.fbx` / `.glb` / 综合动作验证片 / 多视角终版渲染套图 / 验收对账报告） | 重开保存 `.blend` 完整生效、`bl_scan.py motion` 通过、导出包后台无报错验证 |
