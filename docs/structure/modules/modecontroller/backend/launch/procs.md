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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.746Z"
fingerprint: c1eb8d615068bbd48e41e958665da4ab46e6f7c64e153ff9927999e0ccf51050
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
