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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.688Z"
fingerprint: 684c0e091dbdf455d8368119e271116730e895454a1edee2c9ecb2fffe9b63e6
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
