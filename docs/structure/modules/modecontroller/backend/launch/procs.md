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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.752Z"
fingerprint: 5de15c704dd060529bf72a9d0498d53c256914adcba7df77f0c55e71e660a1a1
source:
  - path: "endfieldmodcontroller/launch/procs.py"
    line: 1
    end_line: 314
apis:
  - protocol: rpc
    path: "launch.procs.GRYPHLINK_LAUNCHER_IMAGE"
    description:
      zh: >
          GRYPHLINK_LAUNCHER_IMAGE
          
      en: >
          GRYPHLINK_LAUNCHER_IMAGE
          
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
