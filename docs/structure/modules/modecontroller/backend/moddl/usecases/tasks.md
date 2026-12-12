---
uid: 61c5413b
id: modecontroller.backend.moddl.usecases.tasks
parent: modecontroller.backend.moddl.usecases
state: planned
tags: [refactor-v2]
name: {zh: "任务计数", en: "Task Counting"}
description:
  zh: >
      汇总口径（等待中/下载中/已入库/需手动/失败）；批次推进仍归既有队列状态机。
      
  en: >
      Counting semantics for the five states; batch progression still belongs to the existing queue state machine.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.535Z"
fingerprint: 4b9a22afd5f97826ff80cafa17ac4690a470549bebda8e0ec7664417da63afbc
source:
  - path: "endfieldmodcontroller/usecases/moddl/tasks.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.tasks.summarize"
    description:
      zh: >
          计数。
          
      en: >
          Count.
          
---
