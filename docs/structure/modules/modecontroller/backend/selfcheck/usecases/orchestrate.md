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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.382Z"
fingerprint: e910acb35bd3b2d87721c115d848603ad0e9c0e901f622aa05926668335c57f4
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
