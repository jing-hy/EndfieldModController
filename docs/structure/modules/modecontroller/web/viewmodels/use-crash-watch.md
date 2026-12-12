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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:32.476Z"
fingerprint: eb49560dcc01e1375671ea570f2e3b4daaedf620c66f9a4f73feb184b5fb3ad8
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
