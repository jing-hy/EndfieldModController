---
uid: b1c0b00a
id: modecontroller.backend.observe
parent: modecontroller.backend
tags: [crash, diagnostics]
name: {zh: "崩溃监控与诊断", en: "Crash Watch & Diagnostics"}
description:
  zh: >
      看清到底发生了什么：盯游戏进程并每几秒采样，收崩溃证据（CrashSight 标记、Player.log、模块列表、事件日志），判定崩因，打崩溃包/诊断包，维护「哪套 Mod 组合崩过」的记忆，并报告设备与显卡事实。
      
  en: >
      Seeing what actually happened: watch the game process and sample it every few seconds, collect crash evidence (CrashSight markers, Player.log, module list, event log), classify the cause, build crash/diagnostic bundles, keep a crash memory of mod combinations, and report device/GPU facts.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.892Z"
fingerprint: b37e7ec05787c78a8f3f443b0b1a9ca8513b65a67023c57d29593807d61cfc0c
source:
  - path: "endfieldmodcontroller/crashwatch.py"
    line: 1
    end_line: 3462
  - path: "endfieldmodcontroller/diagnostics.py"
    line: 1
    end_line: 3691
  - path: "endfieldmodcontroller/deviceinfo.py"
    line: 1
    end_line: 418
---
