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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 102f200a5770fbf195474fee8ef2ee069ec168f1cb34b50fee3097fce85a9ebb
source:
  - path: "frontend/src/viewmodels/useCrashWatch.ts"
    line: 1
    end_line: 314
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
