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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 3627354e1b8b2b5e571429ee636b0a1bf3391c2434efe38151d54550ceed5e54
source:
  - path: "endfieldmodcontroller/crash/addon_log.py"
    line: 1
    end_line: 103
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
