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
revision: 8fa1c0ae91ef31b2be74f1cf07b32b3cb9ba6cb7
updated_at: "2026-12-10T15:44:42.133Z"
fingerprint: 5108369ab29ac28d4b093096e07b623a3f38adbeabc772ddbea12c59cdaae6f4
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
