---
uid: 598c149b
id: modecontroller.backend.reshade.usecases.panel
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "面板部署与可用性", en: "Panel Deploy & Availability"}
description:
  zh: >
      我们自己的游戏内面板：底座要不要注入、面板能落到哪、现在能不能用、旧位置清理、部署与字体。
      
  en: >
      Our own in-game panel: whether the base gets injected, where the panel may land, whether it can work, legacy clean-up, deploy.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.567Z"
fingerprint: ee4e39592284ef1044efe5b1600b32478c9675dbbb81a1979a95c04bb44061e5
source:
  - path: "endfieldmodcontroller/usecases/reshade/panel.py"
    line: 1
    end_line: 261
apis:
  - protocol: rpc
    path: "reshade_integration.deploy_panel"
    description:
      zh: >
          把统一面板装进 ReShade 真的会扫的那个目录。
          
      en: >
          Deploy the unified panel into the directory ReShade actually scans.
          
  - protocol: rpc
    path: "reshade_integration.panel_status"
    description:
      zh: >
          面板现状：它在哪、字体装了没、这次能不能用。
          
      en: >
          Panel status: where it lives, whether the font is installed, whether it can work this time.
          
  - protocol: rpc
    path: "reshade_integration.cleanup_legacy_panels"
    description:
      zh: >
          退役旧位置的面板（否则会被加载两次）。
          
      en: >
          Retire panel copies left in old locations (they would load twice).
          
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.detect
    label: {zh: "先探测", en: "Detects first"}
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
