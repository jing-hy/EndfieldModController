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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.974Z"
fingerprint: 55e8957d518dd09d470c3356a4f1d665dc1d076fa6745253651e8128f89867a0
source:
  - path: "endfieldmodcontroller/initialize.py"
    line: 1
    end_line: 321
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
