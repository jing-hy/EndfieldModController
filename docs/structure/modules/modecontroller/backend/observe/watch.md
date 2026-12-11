---
uid: b1d0f005
id: modecontroller.backend.observe.watch
parent: modecontroller.backend.observe
tags: [watch]
name: {zh: "崩溃监视器", en: "Crash Watcher"}
description:
  zh: >
      后台监视器：从启动盯到退出，其间采样，退出时收证据、写报告、打崩溃包，并判定这一次是“跑通了”还是“崩了”。
      
  en: >
      The background watcher: follow the game process from launch to exit, sample it meanwhile, and when it exits collect evidence, write the report, build the bundle and decide whether this run was a success or a crash.
      
revision: fa2daeddae65f6d895d15e37638926d54fbf40bd
updated_at: "2026-12-11T13:15:16.155Z"
fingerprint: a88f17480874f7976f848b8ff86c453007ffaaa413b656ccc4e27197bee4c8f0
source:
  - path: "endfieldmodcontroller/usecases/crash/watch.py"
    line: 1
    end_line: 293
  - path: "endfieldmodcontroller/usecases/crash/watch_state.py"
    line: 1
    end_line: 33
apis:
  - protocol: rpc
    path: "start_watch"
    description:
      zh: >
          start_watch
          
      en: >
          start_watch
          
  - protocol: rpc
    path: "on_game_exit"
    description:
      zh: >
          on_game_exit
          
      en: >
          on_game_exit
          
  - protocol: rpc
    path: "arm_runtime_watch"
    description:
      zh: >
          arm_runtime_watch
          
      en: >
          arm_runtime_watch
          
  - protocol: rpc
    path: "poll_runtime_watch"
    description:
      zh: >
          poll_runtime_watch
          
      en: >
          poll_runtime_watch
          
deps:
  - kind: call
    to: modecontroller.backend.observe.evidence
    label: {zh: "退出时收集", en: "Collects on exit"}
  - kind: call
    to: modecontroller.backend.observe.sample
    label: {zh: "其间做采样", en: "Samples meanwhile"}
  - kind: call
    to: modecontroller.backend.observe.inject-trace
    label: {zh: "调用其函数", en: "Calls its functions"}
---
