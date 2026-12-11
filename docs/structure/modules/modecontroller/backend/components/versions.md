---
uid: 1ecfa3e0
id: modecontroller.backend.components.versions
parent: modecontroller.backend.components
name: {zh: "随包组件版本表", en: "Bundled Component Versions"}
description:
  zh: >
      读随包版本表并与已装组件比对，给出该更新的清单；纯本地不联网，表不存在就返回空（兼容旧版本）。
      
  en: >
      Reads the bundled version table, compares it with installed components and lists what is out of date; purely local, and an absent table simply yields an empty list.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.328Z"
fingerprint: da1347b28d8085cd30b7f5908e5a75560e5beed1c3f40621dfef85b9c80b682d
source:
  - path: "endfieldmodcontroller/component_versions.py"
    line: 1
    end_line: 114
apis:
  - protocol: rpc
    path: "load"
    description:
      zh: >
          读取随包版本表
          
      en: >
          Load the bundled version table
          
  - protocol: rpc
    path: "outdated"
    description:
      zh: >
          列出该更新的组件
          
      en: >
          List outdated components
          
---
