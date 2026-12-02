---
uid: b1d1000d
id: modecontroller.backend.game.game-original
parent: modecontroller.backend.game
tags: [baseline, integrity]
name: {zh: "游戏原版基线", en: "Game Original Baseline"}
description:
  zh: >
      把游戏目录里我们会覆盖的系统模块（d3dcompiler_47 / vulkan-1）原样备份到数据根下的 game_original，记 sha256 与游戏版本锚点；启动前核对、游戏更新后自动刷新，并预留官方清单导入。
      
  en: >
      Back up the system modules we may overwrite (d3dcompiler_47 / vulkan-1) into game_original under the data root, with sha256 and launch-anchor fingerprints; verify before each launch, refresh after game updates, and accept an imported official manifest.
      
revision: b379f4ce4954b1594299a204a83e2fc6cb165895
updated_at: "2026-12-02T17:02:09.789Z"
fingerprint: c98c3155ad7228d6b7ecd7c1c661c8a2926bcb0d2ef889fb14e86a3b6bd41934
source:
  - path: "endfieldmodcontroller/game_original.py"
apis:
  - protocol: rpc
    path: "game_original.capture"
    description:
      zh: >
          采集/刷新原版基线（拒绝把 proxy 当原版）
          
      en: >
          Capture or refresh the baseline (refuses proxies)
          
  - protocol: rpc
    path: "game_original.preflight"
    description:
      zh: >
          启动前核对：锚点未变不动、更新后刷新、proxy 在位只报不改
          
      en: >
          Pre-launch check: no-op, refresh on update, report proxies
          
  - protocol: rpc
    path: "game_original.restore_module"
    description:
      zh: >
          用可信基线把某个系统模块放回游戏目录
          
      en: >
          Restore one module from a trusted baseline
          
  - protocol: rpc
    path: "game_original.import_official"
    description:
      zh: >
          导入外部官方清单 JSON（预留接口）
          
      en: >
          Import an external official manifest
          
deps:
  - kind: reference
    to: modecontroller.backend.game.clean-restore
    label: {zh: "净化用它还原原版", en: "Cleaning restores via it"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "一次性迁移填注入方式", en: "Migration fills injection mode"}
---

游戏原版基线的存放、核对与刷新。

- 目录：`<数据根>\game_original\`（不在依赖清空的清理白名单里）。
- 判定：原版只由基线 sha256 认定，`proxy` 用内容标记 + 随包 proxy 的 sha256 白名单识别。
- 官方清单在本地是加密文件（`game_files` / `verify_files`），因此只能当版本锚点；逐文件核对需要导入外部 JSON。
