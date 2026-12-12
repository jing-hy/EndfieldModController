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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.813Z"
fingerprint: 8e1ede4780bbb67ec710802a423f97da625c977e16afcc15b318b34eca592a0f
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
