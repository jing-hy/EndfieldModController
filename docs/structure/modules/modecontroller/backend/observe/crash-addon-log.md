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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.341Z"
fingerprint: ea15582e6eac74f20c6376aac6d5d73f44e88de79d1a111c47830d6da6a3d6c0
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
