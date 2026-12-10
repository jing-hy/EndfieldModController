---
uid: 348094d3
id: modecontroller.backend.diag.usecases.state
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "运行期状态", en: "Runtime State"}
description:
  zh: >
      会话 id、写日志锁、监视线程、最近启动时刻、环境报告缓存。
  en: >
      会话 id、写日志锁、监视线程、最近启动时刻、环境报告缓存。
revision: 8fa1c0ae91ef31b2be74f1cf07b32b3cb9ba6cb7
updated_at: "2026-12-10T15:44:02.410Z"
fingerprint: 7ea00b894ccc9fc10992e5db12287ad19c77d833568d6f1a0bcba72c6a652c51
source:
  - path: "endfieldmodcontroller/usecases/diag/state.py"
    line: 1
    end_line: 78
apis:
  - protocol: rpc
    path: "mark_game_started"
    description:
      zh: >
          对外接口 mark_game_started
      en: >
          Public entry mark_game_started
  - protocol: rpc
    path: "mark_game_started_now"
    description:
      zh: >
          对外接口 mark_game_started_now
      en: >
          Public entry mark_game_started_now
  - protocol: rpc
    path: "game_started_at"
    description:
      zh: >
          对外接口 game_started_at
      en: >
          Public entry game_started_at
---
