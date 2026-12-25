# `neon_body`（`rikkecarine` 分支）建模与绑定进度账本

> **分支**：`rikkecarine`（`main` 未改动） | **目标**：Instagram 博主 `@rikkecarine` 健美 X 型纯净素体（`LOOP_neck` 20 边闭合颈口解耦，零形态键全辅助骨修形，保留 `v1` / `v2.2` / `v3` 全版本归档）

## 版本归档与里程碑进度

| 阶段 / 版本 | 名称 | 状态 | 核心产物 |
|---|---|---|---|
| **Phase 0** | 分支创建、Blender 5.2.6 & 两套 Skill 初始化、参考图与原模测绘 | ✅ 已完成 | `scripts/setup_env.sh`, `docs/FEASIBILITY_ANALYSIS.md`, `docs/MODELING_PLAN.md` |
| **v1 (`v1.0`)** | 首版 M1–M6 全流程基线（完整保留归档） | ✅ 已归档 | `deliverables/v1/`（8 项文件） |
| **v2.2 (`v2.2`)** | 腰腹立体厚度、膝后/小腿 S 线、手部手性与零穿插握拳、腋窝自交清零与双轮盲审（完整保留归档） | ✅ 已归档 | `deliverables/v2.2/`（9 项文件） |
| **v3 M1–M3** | 极坐标椭圆圆润胯部重塑（`fr_r=0.996–1.038`，`W=405.6mm`，臀峰 `+181.0mm`，WHR `0.632`）+ 严格对称 M3 固化（`SJ p05=0.7145`，`RG_shoulder SJ=0.876`，`0` 静息自交） | ✅ 已完成 | `work/m1..m3_*.blend`, `retopo_work/report.md` |
| **v3 M4–M5** | 无断崖平滑腋窝与 4 环护指腕部基础权重 + 4 组**同心关节枢轴半角辅助骨**（`aux_hip_outer` / `aux_glute_lower` / `aux_patella` / `aux_wrist_vol`）+ 钟形腘窝填缝曲线（`122` 骨 / `151` 驱动 / `6` 开关） | ✅ 已完成 | `work/m4_rikkecarine_base_rig.blend`, `work/m5_rikkecarine_corrective_final.blend` |
| **v3 M6 (`v3.0`)** | 过顶锁骨 `-34°` 随动、零穿插错层抱胸、零碰腿直立步态（滑移峰 `3.2 mm/帧`）+ 两轮独立盲审 & v3.3 全量复验 + `audit.py gate` 放行 + GitHub/Drive 三版本分离交付 | ✅ 已完成 | `deliverables/v3/`（11 项文件）, `deliverables/rikkecarine_body_final.{blend,fbx,glb}`, `docs/DELIVERY_REPORT.md` |
| **v3 独立复审** | 针对 v3 终版执行全视角冷读与脚本复测：定位颈肩割裂（`7.2cm` 细颈/平肩）、臂短手大（`21.5/21.7/19.5cm`）、小脚分趾（`19.7cm`）、手脚占 `45.1%` 面数、`0` UV、无锁骨自动随动、深蹲 `F165` 裆底垂尖与 `110°` 肘水滴缝 → 决策脱离 `主角_v016` 底模重开 v4 | ✅ 已完成 | 结论已沉淀进 `docs/V4_REBUILD_PLAN.md` |
| **v4 规划定稿（v4.3）** | **单一锚定 `@rikkecarine` 实拍真实比例 + 体素/SDF 高模施工细则定稿**：在 v4.2 拓扑/双态姿/4+1 UDIM/Blender 5.2.6 绑定定稿基础上，吸收 `08_体素法详解` 与 `屁股.png` 实战经验，写入零歧义**四级 Coarse-to-Fine 解剖体块 SDF/OpenVDB 体素融合规范**、臀腿/躯干定量体块与微笑弧/腰窝/大圆角中缝参数、保体积 Taubin 平滑、独立高精头/手/足缝合、1D 法线剖面凹凸断言、`4×(3+1)` 局部特写板及双对话执行/审核接口；目录隔离于 `v4/`，`v1/v2.2/v3` 零删除 | 📋 v4.3 已定稿（待执行对话启动 M0） | [`docs/V4_REBUILD_PLAN.md`](V4_REBUILD_PLAN.md) |
