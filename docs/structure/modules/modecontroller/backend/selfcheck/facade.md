---
uid: b57be8bf
id: modecontroller.backend.selfcheck.facade
parent: modecontroller.backend.selfcheck
tags: [selfcheck]
name: {zh: "门面与组合根", en: "Facade and Composition Root"}
description:
  zh: >
      调用方与测试按 initialize.X 取用；只剩 re-export 与 ensure_all 注入。
  en: >
      调用方与测试按 initialize.X 取用；只剩 re-export 与 ensure_all 注入。
revision: 8fa1c0ae91ef31b2be74f1cf07b32b3cb9ba6cb7
updated_at: "2026-12-10T15:44:42.133Z"
fingerprint: d719c949ade93c807c59e63f780d17c127ae9366ffb51a4311ed368d08de5a0a
source:
  - path: "endfieldmodcontroller/initialize.py"
    line: 1
    end_line: 333
apis:
  - protocol: rpc
    path: "selfcheck.initialize.vcruntimeoutdated"
    description:
      zh: >
          对外接口 vc_runtime_outdated
      en: >
          Public entry vc_runtime_outdated
  - protocol: rpc
    path: "selfcheck.initialize.ensureall"
    description:
      zh: >
          对外接口 ensure_all
      en: >
          Public entry ensure_all
---
