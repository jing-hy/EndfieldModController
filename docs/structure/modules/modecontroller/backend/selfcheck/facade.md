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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.256Z"
fingerprint: 2ebdab48218c515b70f1e6618152a477a5e418061e00fad41907c1bfb1b530f1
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
