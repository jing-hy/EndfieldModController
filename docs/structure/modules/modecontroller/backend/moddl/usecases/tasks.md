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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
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
