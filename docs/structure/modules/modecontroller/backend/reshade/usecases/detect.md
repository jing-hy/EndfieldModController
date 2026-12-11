---
uid: e18f8835
id: modecontroller.backend.reshade.usecases.detect
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "游戏目录与渲染 API 探测", en: "Game Dir & API Detection"}
description:
  zh: >
      找到真正的游戏目录（配置 / XXMI 生效 / 官方启动器 / XXMI 日志 / 兜底扫盘五条路），判出渲染 API，识别已有的 ReShade。
      
  en: >
      Finds the real game folder (config, XXMI effective, official launcher, XXMI log, last-resort scan), detects the render API, recognises an existing ReShade.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.516Z"
fingerprint: ed9ce891af8f02c1a7ac7dbf1392c5097314b6136cfe659cb618df694c7c6b8b
source:
  - path: "endfieldmodcontroller/usecases/reshade/detect.py"
    line: 1
    end_line: 307
apis:
  - protocol: rpc
    path: "reshade_integration.detect_game_dir"
    description:
      zh: >
          找出真正的游戏目录：配置、XXMI 生效目录、启动器推断、日志与扫盘。
          
      en: >
          Find the real game folder: config, XXMI effective dir, launcher hint, logs, scan.
          
  - protocol: rpc
    path: "reshade_integration.detect_render_api"
    description:
      zh: >
          判出游戏实际用的渲染 API。
          
      en: >
          Detect which render API the game actually uses.
          
  - protocol: rpc
    path: "reshade_integration.detect_existing_reshade"
    description:
      zh: >
          识别已有的 ReShade，而不是与它硬碰。
          
      en: >
          Detect an already-installed ReShade instead of fighting it.
          
deps:
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "记一条不一致", en: "Logs a mismatch"}
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
---
