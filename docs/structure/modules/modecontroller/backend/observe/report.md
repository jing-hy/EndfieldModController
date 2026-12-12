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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.674Z"
fingerprint: 83446c443726a309b068f546c831c187f35dfdffe94103fdfe554ae496c666e1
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
