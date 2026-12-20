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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 8417d8bf448eb3d5e27b1cada8d0706f1e9f87a3b49ffe91340422fd95ff0d8a
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/orchestrate.py"
    line: 1
    end_line: 196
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
