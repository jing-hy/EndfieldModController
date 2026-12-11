---
uid: 973a4eb0
id: modecontroller.backend.observe.crash-store
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "崩溃记忆：记住「这套组合崩过」，一键启动前预警。", en: "Crash Ledger Storage"}
description:
  zh: >
      崩溃记忆：记住「这套组合崩过」，一键启动前预警。；已跑通组合台账：这套组合进得去，就不再报它的静态冲突。；staging 里当前会加载哪些 Mod（排掉控制器自己的目录）。；连续启动失败计数 → 界面「强力修复」提示。
      
  en: >
      Read/write primitives for crash memory, proven combos and launch failures, plus the staging scan.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.366Z"
fingerprint: 7b765a8dd92f31c1e3aa7343d40750015123e9c677838444df8252b8971a7438
source:
  - path: "endfieldmodcontroller/crash/memory_store.py"
    line: 1
    end_line: 67
  - path: "endfieldmodcontroller/crash/proven.py"
    line: 1
    end_line: 44
  - path: "endfieldmodcontroller/crash/staging.py"
    line: 1
    end_line: 59
  - path: "endfieldmodcontroller/crash/launch_failures.py"
    line: 1
    end_line: 57
apis:
  - protocol: rpc
    path: "read_crash_memory"
    description:
      zh: >
          read_crash_memory
          
      en: >
          read_crash_memory
          
  - protocol: rpc
    path: "staging_mods"
    description:
      zh: >
          staging_mods
          
      en: >
          staging_mods
          
  - protocol: rpc
    path: "read_launch_failures"
    description:
      zh: >
          read_launch_failures
          
      en: >
          read_launch_failures
          
deps:
  - kind: reference
    to: modecontroller.backend.observe.crash-paths
    label: {zh: "用台账路径", en: "用台账路径"}
---
