---
uid: 081066a1
id: modecontroller.scripts.who-is-running
parent: modecontroller.scripts
name: {zh: "实例检测命令", en: "Instance Detection Command"}
description:
  zh: >
      四条独立证据（可见窗口 / 同名进程 / .mc.lock 的 PID 指纹 / exe 能否独占打开）判断控制器是否在跑，避免只看进程名误判。
      
  en: >
      Decides whether a controller instance is running from four independent signals (visible window, same-name process, .mc.lock PID fingerprint, exe exclusivity) instead of the process name alone.
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.739Z"
fingerprint: 1b070d6704a5e6396f6d737e8aff3ec1fe2c60c92dbcb638b7862d3d7cce2670
source:
  - path: "scripts/who_is_running.py"
    line: 1
    end_line: 180
apis:
  - protocol: rpc
    path: "who_is_running.judge"
    description:
      zh: >
          按四条证据下结论
          
      en: >
          Decide from the four signals
          
  - protocol: rpc
    path: "who_is_running.collect"
    description:
      zh: >
          采集四条证据
          
      en: >
          Collect the evidence
          
  - protocol: rpc
    path: "who_is_running.main"
    description:
      zh: >
          命令行入口
          
      en: >
          CLI entry point
          
---
