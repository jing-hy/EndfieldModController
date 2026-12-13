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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.964Z"
fingerprint: 40311383485d6b0152f5aeb90ca809668dcdf403dda5f80011f049335dd5bcd8
source:
  - path: "endfieldmodcontroller/usecases/crash/report.py"
    line: 1
    end_line: 28
  - path: "endfieldmodcontroller/usecases/crash/report_text.py"
    line: 1
    end_line: 105
apis:
  - protocol: rpc
    path: "write_report"
    description:
      zh: >
          write_report
          
      en: >
          write_report
          
---
