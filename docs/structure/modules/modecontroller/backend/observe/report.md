---
uid: b1d0f006
id: modecontroller.backend.observe.report
parent: modecontroller.backend.observe
tags: [report]
name: {zh: "报告渲染", en: "Report Rendering"}
description:
  zh: >
      渲染人读的崩溃/退出报告：进程存活时间、注入快照、XXMI 注入记录、CrashSight 摘要、游戏崩溃栈片段与 Player.log 尾部 —— 每条事实都带出处，不写猜测。
      
  en: >
      Render the human-readable crash/exit report: process lifetime, injection snapshot, XXMI injection records, CrashSight summary, the game's crash stack excerpt, and the Player.log tail — every fact with its source, no speculation.
      
revision: 0a27aba831aafce77c143a76e949eafc36342f80
updated_at: "2026-12-05T06:48:16.669Z"
fingerprint: 77c86564595198f227c4784aafb2e4a031beae49476ec040277ad8ce115949bd
source:
  - path: "endfieldmodcontroller/crashwatch.py"
    line: 3001
    end_line: 5785
  - path: "endfieldmodcontroller/crashwatch.py"
    line: 3082
    end_line: 5935
apis:
  - protocol: rpc
    path: "write_report"
    description:
      zh: >
          写人读的崩溃/退出报告 —— 每条事实带出处，不写猜测。
          
      en: >
          Write the human-readable crash/exit report — every fact with its source, no speculation.
          
---
