# MSN Squelette · 镂空机械腕表

![License](https://img.shields.io/badge/code-MIT-3b82f6) ![Status](https://img.shields.io/badge/reproducible-verified-16a34a)

> AI-assisted procedural product modeling, Blender Python and geometry validation.

[在线作品集 / Portfolio](https://msn-ai-portfolio.pages.dev/) · Blender 5.2 · Python · Shapely

![MSN Squelette silver render](docs/silver-hero.webp)

## Overview / 项目简介

MSN Squelette 是作品集中的镂空机械腕表概念模型。本公开版保留了原项目的可复建参数设计、Blender 建模与白模/材质镜头配置、命名装配层级、间隙/几何检查脚本。不是工业制造图或经认证的真实计时机械装置。

| 项目 | 本次开源候选复建已验证 |
|---|---:|
| 独立零件 | 505 |
| 设计配对约束 | 157 |
| 壳体目标宽度 | 46 mm |
| 白模/银色模型 | 同一几何，独立材质 |

![MSN Squelette clay render](docs/clay-hero.webp)

## Rebuild locally / 本地复建

Requirements: Python 3.11+、Shapely 2.1+、Blender 5.2（其他版本未测试）。

```bash
python -m pip install -r requirements.txt
python rebuild.py --blender /path/to/blender --models-only
```

Windows 将 `/path/to/blender` 换为 `blender.exe` 的完整路径。去掉 `--models-only` 可运行原静帧渲染流程（CPU/GPU耗时因设备而异）。运行会创建新的 `Rebuild_YYYYMMDD_HHMMSS/` 子目录，不覆盖源文件。

## Pipeline

```text
Parametric geometry / Shapely → parts.json + targets.json
 → Blender mesh construction → clay / silver materials
 → geometry, fit and pose audits → camera / still renders
```

- `src/design.py` — 参数化零件数据与装配关系
- `src/build.py` — Blender 网格、层级及材质
- `src/movement.py`, `src/band.py` — 轮系与闭环表带构造
- `qa/` — 模型几何、装配、有限姿态验证脚本
- `docs/prior-validation.json` — 原交付时实际验证记录
- `docs/current-validation.json` — 2026-12-24 已在此独立副本执行 `--models-only` 全量复建与数值检查，505 部件、157 配对，审计通过；不等同于重复渲染所有静帧

## Limitations / 边界

仅为静态闭合展示模型和命名数值采样；不证明连续计时、柔体动态、加工可行性或生产认证。没有分发旧商业参考片、音乐或第三方原始素材。原创源码采用 [MIT License](LICENSE)；渲染效果图仅用作项目展示，保留其权利，不在软件许可范围内。第三方依赖遵循各自许可证。

Created by **[MSN](https://github.com/linzexinstill2-jpg)** · AI-assisted creative tooling.
