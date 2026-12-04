---
uid: b1d1000e
id: modecontroller.backend.game.pso-cache
parent: modecontroller.backend.game
tags: [environment, cache]
name: {zh: "着色器缓存自动清理", en: "Shader Cache Auto-Clean"}
description:
  zh: >
      启动前比对游戏的 PSO 缓存与显卡驱动的安装时间：缓存是旧驱动时代的就自动改名（不删除、可回滚）让游戏重建，只在日志提示，不弹窗、不阻断启动。
      
  en: >
      Before each launch, compare the game's PSO cache against the GPU driver install time: a cache older than the driver is renamed (never deleted, reversible) so the game rebuilds it; log only, no dialog, never blocks the launch.
      
revision: 6feddeacd9fe34622902ab3a066ae618cd65b153
updated_at: "2026-12-04T16:07:57.728Z"
fingerprint: a1d910e989ccd99350c94dd340eb58bcbba036b5e9a95092f310e17236704237
source:
  - path: "endfieldmodcontroller/pso_cache.py"
apis: []
---

判据只比时间（缓存早于驱动 6 小时以上），不解析缓存内容。

- 目标：`%LOCALAPPDATA%\Low\<Hypergryph|Gryphline>\Endfield\vulkan_pso_cache.bin` 与 `dx11_pso_cache.bin`。
- 驱动时间取 DriverStore 里最新那份 `nvoglv64/nvwgf2umx/nvapi64.dll` 的 mtime（目录前缀随驱动包名变，按 `nv*` 扫）。
- 动作：改名为 `<name>.stale-<时间戳>`；读不到驱动就整体跳过。
