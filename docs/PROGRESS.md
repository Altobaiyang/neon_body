# `neon_body` 建模与绑定推进进度账本

> **最后更新**：2026-12-23 17:45 UTC
> **当前阶段**：Phase 0（✅ 已完成） → 下一轮启动 **Milestone 1（固定机位 QA 渲染脚本 + 体型比例 Blockout）**
> **仓库地址**：`https://github.com/Altobaiyang/neon_body`

---

## 当前环境与依赖状态

- **Blender**：`Blender 5.2.6 LTS`（路径：`/home/antigravity/tools/blender`，若换新 VM 运行 `bash scripts/setup_env.sh` 一键恢复）
- **已安装 Skill**：
  - `character-rig-craft`（路径：`/home/antigravity/tools/skills/character-rig-craft`，728 条经验库，`bl_check.py` 已验通）
  - `quad-retopology`（路径：`/home/antigravity/tools/skills/quad-retopology`，`blender_smoketest.py` 已 `SMOKETEST PASSED`）
- **硬件规格**：4 vCPU (Intel Xeon 8581C) / 15 GB RAM / 无 GPU（使用 Cycles CPU 16-32 samples 做快速正交 QA 渲染）
- **只读输入资产**：
  - 仓库内：`主角_全身_v016_2.7z.001/.002`、`还可以，头发不行.zip`、`垫脚废品.zip`
  - Google Drive：8 个教学视频（已全部学习完毕）+ `主角_全身_v016.zip`
  - 参考目标：`@QuadwomenBi` 7 张参考截图（位于本次会话上传目录）+ X 主页前 5 条公开帖特征总结（不提交第三方原图至公开仓库）

---

## 里程碑进度总览

| 阶段 | 名称 | 状态 | 产物 | 验收结果 |
|---|---|---|---|---|
| **Phase 0** | 资料研读、资产测绘、环境搭建与方案规划 | ✅ 已完成 | `docs/FEASIBILITY_ANALYSIS.md`, `docs/MODELING_PLAN.md`, `docs/PROGRESS.md`, `scripts/setup_env.sh`, `docs/assets/sheet_*.png` | Blender 5.2.6 + 两套 Skill 冒烟全通；全部 8 个视频与 3 套已有模型定量分析完毕 |
| **Milestone 1** | 固定机位 QA 渲染脚本 + 体型比例 Blockout（三档对比） | ⏳ 待启动（下一轮） | `scripts/qa_render.py`, `work/m1_proportions_blockout.blend`, `qa/m1/` | 待执行 |
| **Milestone 2** | 肌肉解剖高模精雕（水密 `Target_Body_HighPoly`） | ⬜ 未开始 | `scripts/build_target_sculpt.py`, `work/m2_target_highpoly.blend`, `qa/m2/` | 待执行 |
| **Milestone 3** | 纯四边面重拓扑（`quad-retopology` 验收） | ⬜ 未开始 | `scripts/build_retopo.py`, `work/m3_body_retopo_quad.blend`, `qa/m3/` | 待执行 |
| **Milestone 4** | 主骨架定位、初始蒙皮与必测姿势扫描 | ⬜ 未开始 | `scripts/build_rig.py`, `work/m4_rig_base_skin.blend`, `qa/m4/` | 待执行 |
| **Milestone 5** | 大维度肌肉辅助骨修形与独立子代理盲审 | ⬜ 未开始 | `work/m5_rig_corrective_final.blend`, `qa/m5/` | 待执行 |
| **Milestone 6** | 头/发接口衔接、运动验证片与最终交付导出 | ⬜ 未开始 | `deliverables/`, `qa/m6/` | 待执行 |

---

## 下一轮（Run #1 — Milestone 1）接力指令清单

1. 若为新环境，先运行 `bash scripts/setup_env.sh` 并解压 `主角_全身_v016_2.7z.001` 与 `还可以，头发不行.zip` 到临时工作区（不污染仓库根目录）。
2. 编写 `scripts/qa_render.py`：实现固定 8 视角（前/后/左/右/前左3/4/后右3/4/俯视/斜底视）+ 灰模/线框/黑白剪影渲染。
3. 基于 `主角 · 头身` 纯四边面网格建立参数化分段解剖形变脚本（保留手足与颈口清晰结构，解开手臂至标准 `40°` A-Pose，按 `docs/MODELING_PLAN.md` 规格表重塑腰/胸/背/臀/股四头肌/小腿比例，并以 `还可以，头发不行.fbx` 下肢体量做横向参考校验）。
4. 导出并渲染 **3 档体型对照（纤韧 / 标准 / 强壮）** 以及标准档 8 视角图至 `qa/m1/`；逐张 `view_file` 冷读并记录 3 处最不像真人的点并迭代修正至达标。
5. 更新本文件 `docs/PROGRESS.md` 的迭代日志并 `git commit && git push`。

---

## 待用户确认的可选偏好（未确认前按括号内默认值自动推进，不阻塞执行）

1. **头身风格**：写实头身一体化 vs 二次元头（`主角_v016`）配 `@QuadwomenBi` 肌肉女身？（**默认**：身体先按标准颈口 `LOOP_neck` 独立解耦制作，两种头型均可无损对接）
2. **素体 vs 运动服**：是否需要在完成解剖素体后额外制作一套独立贴身健身内衣/短裤层？（**默认**：先完成干净素体，M6 附带独立可开关运动服层）
3. **目标用途**：纯 Blender 渲染/动画展示，还是需要迁移到 UE / Unity 游戏引擎？（**默认**：全程采用**全辅助骨 + 零躯干形态键**的引擎友好架构，兼顾 Blender 与 UE/Unity）
4. **肌肉体量档位**：待 M1 产出「纤韧 / 标准 / 强壮」3 档同机位对照图后确认最终锁定档位（**默认**：按 `@QuadwomenBi` 实拍比例的「标准档」推进）。

---

## 迭代日志

### Run #0 (2026-12-23) — Phase 0 完成
- **完成**：
  - 全量下载并精读 Google Drive 中全部 8 个视频（01–08）及 `主角_全身_v016.zip`（含 `hero_body16` 0.16.2 实时挤压插件源码）。
  - 通过浏览器检查 X 主页 `https://x.com/QuadwomenBi`（前 5 条公开帖可看，含正面/背面/3/4 视角；`/media` 与更多历史帖受登录墙限制）。
  - 安装 `Blender 5.2.6 LTS`、`YILING0013/character-rig-craft`、`YILING0013/quad-retopology`，全部跑通冒烟测试。
  - 对 `主角_全身_v016`、`还可以，头发不行.fbx`、`垫脚废品.fbx` 完成 4 视图渲染与 14 层水平截面定量测绘。
  - 产出 `docs/FEASIBILITY_ANALYSIS.md`、`docs/MODELING_PLAN.md`、`docs/PROGRESS.md`、`scripts/setup_env.sh`。
- **下轮焦点**：启动 Milestone 1（`scripts/qa_render.py` + `work/m1_proportions_blockout.blend` 三档比例对照）。
