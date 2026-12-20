---
uid: b070c808
id: modecontroller.backend.observe.crash-paths
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "崩溃取证用到的全部路径推导：LocalLow（两家厂商）、Crashes 根、各类台账文件、NVIDIA 配置根。", en: "Crash Paths & Basics"}
description:
  zh: >
      崩溃取证用到的全部路径推导：LocalLow（两家厂商）、Crashes 根、各类台账文件、NVIDIA 配置根。；查游戏进程：tasklist 解析出 Endfield.exe 的 pid。；崩溃类日志：薄转发到 diagnostics.log_event（失败也不打断取证）。；崩溃取证用到的常量与正则：阈值、文件位置、标记集合。写在**一处**，别的模块只引用。
      
  en: >
      Path derivation for both vendors, game process lookup, crash log sink and the constants table.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 38311e715d93a471f741f09b4fab6c4b96901e64e249f89254b21261ade0684a
source:
  - path: "endfieldmodcontroller/crash/paths.py"
    line: 1
    end_line: 145
  - path: "endfieldmodcontroller/crash/procs.py"
    line: 1
    end_line: 34
  - path: "endfieldmodcontroller/crash/log.py"
    line: 1
    end_line: 22
  - path: "endfieldmodcontroller/crash/constants.py"
    line: 1
    end_line: 218
apis:
  - protocol: rpc
    path: "local_low"
    description:
      zh: >
          local_low
          
      en: >
          local_low
          
  - protocol: rpc
    path: "crash_root"
    description:
      zh: >
          crash_root
          
      en: >
          crash_root
          
  - protocol: rpc
    path: "game_pids"
    description:
      zh: >
          game_pids
          
      en: >
          game_pids
          
---
