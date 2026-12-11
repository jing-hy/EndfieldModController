---
uid: 07f7ab26
id: modecontroller.backend.launch.procs
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "进程", en: "Processes"}
description:
  zh: >
      进程层：探测、查杀、多开判定；只有这一层碰 taskkill/WMI。
      
  en: >
      Process layer: detect, kill, multi-instance checks.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.352Z"
fingerprint: 12ef94eceb42b5026d84063c4ca80147ada9405aa8d401f67efcd58d5dc34773
source:
  - path: "endfieldmodcontroller/launch/procs.py"
    line: 1
    end_line: 322
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.spawn
    label: {zh: "导入并使用", en: "imports and uses"}
---
