---
uid: e3b7237f
id: modecontroller.backend.observe.crash-addon-log
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "ReShade addon 日志与生效 ReShade.log：判断 addon 是自己退出还是被强杀。", en: "Add-on Log & Dialog Observations"}
description:
  zh: >
      ReShade addon 日志与生效 ReShade.log：判断 addon 是自己退出还是被强杀。；CRT 运行时错误弹窗：进程卡在模态框上时事件日志与 WER 都不会有记录，只能枚举窗口。
      
  en: >
      Whether the add-on exited by itself or was killed, and whether the process sits on a CRT error dialog.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.779Z"
fingerprint: eb7d229c394f550847e6fa55915e90f0a062033ee665d6049e67313c943b443f
source:
  - path: "endfieldmodcontroller/crash/addon_log.py"
    line: 1
    end_line: 99
  - path: "endfieldmodcontroller/crash/crt_dialog.py"
    line: 1
    end_line: 72
apis:
  - protocol: rpc
    path: "addon_exit_kind"
    description:
      zh: >
          addon_exit_kind
          
      en: >
          addon_exit_kind
          
  - protocol: rpc
    path: "reshade_log_verdict"
    description:
      zh: >
          reshade_log_verdict
          
      en: >
          reshade_log_verdict
          
  - protocol: rpc
    path: "stuck_on_crt_dialog"
    description:
      zh: >
          stuck_on_crt_dialog
          
      en: >
          stuck_on_crt_dialog
          
---
