---
uid: b4000004
id: modecontroller.web.viewmodels.use-crash-watch
parent: modecontroller.web.viewmodels
tags: [frontend, viewmodel]
name: {zh: "崩溃与注入提醒", en: "Crash Watch VM"}
description:
  zh: >
      崩溃轮询、异常退出取证弹窗、注入缺失提醒、强力修复。
      
  en: >
      Crash polling, exit evidence dialogs, injection notices, strong repair.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.030Z"
fingerprint: f23453b46b47f5025da3b4c4c26070ea4e8fe3d4b5fa1531661f71bd4b9f645c
source:
  - path: "frontend/src/viewmodels/useCrashWatch.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useCrashWatch.CRASH_POLL_MS"
    description:
      zh: >
          CRASH_POLL_MS 的对外入口。
          
      en: >
          Public entry CRASH_POLL_MS of Crash Watch VM.
          
  - protocol: rpc
    path: "viewmodels.useCrashWatch.useCrashWatch"
    description:
      zh: >
          useCrashWatch 的对外入口。
          
      en: >
          Public entry useCrashWatch of Crash Watch VM.
          
---
