---
uid: 00bfec70
id: modecontroller.backend.selfcheck.usecases.orchestrate
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "自检编排", en: "Orchestration"}
description:
  zh: >
      唯一顺序：Lite 分支、先后依赖、末尾所有人按开关归位。
      
  en: >
      唯一顺序：Lite 分支、先后依赖、末尾所有人按开关归位。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.576Z"
fingerprint: 0a8f89a58d5424e973522fefec7a143ae09c5f6a417a2e5092a0f020b274f0a8
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/orchestrate.py"
    line: 1
    end_line: 188
apis:
  - protocol: rpc
    path: "selfcheck.orchestrate.ensureall"
    description:
      zh: >
          对外接口 ensure_all
          
      en: >
          Public entry ensure_all
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
