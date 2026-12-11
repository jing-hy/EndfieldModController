---
uid: 0644cba9
id: modecontroller.backend.diag.usecases.reveal
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "打开放行", en: "Reveal Guard"}
description:
  zh: >
      只允许本程序目录与游戏目录、不执行任何文件。
      
  en: >
      只允许本程序目录与游戏目录、不执行任何文件。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.337Z"
fingerprint: 2004acad00ce9747b51138ec46b1b3405b24457a9977314f6fae580b7c172b02
source:
  - path: "endfieldmodcontroller/usecases/diag/reveal.py"
    line: 1
    end_line: 55
apis:
  - protocol: rpc
    path: "open_target"
    description:
      zh: >
          对外接口 open_target
          
      en: >
          Public entry open_target
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
