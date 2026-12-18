---
uid: ab282fe2
id: modecontroller.backend.observe.crash-bundle-files
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "崩溃包·环境侧：environment.txt（设备与显卡）与额外证据。", en: "Crash Bundle Files"}
description:
  zh: >
      崩溃包·环境侧：environment.txt（设备与显卡）与额外证据。；崩溃包·游戏侧：终末地自己的日志、全量 Player.log、崩溃转储、游戏配置、注入文件。；崩溃包·旁证：Mods 树清单、Windows 事件日志、XXMI 日志与配置。；崩溃包落盘：唯一目录、打 zip、找最近一个包。
      
  en: >
      Actions that fill a crash bundle: game logs, dumps, configs, mods tree, event log, XXMI logs, environment, zipping.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.781Z"
fingerprint: 8576fad589c7b9978827a8e1eab8907e3a7451bda6b9aedf09059c4d66af2b78
source:
  - path: "endfieldmodcontroller/crash/bundle_env.py"
    line: 1
    end_line: 93
  - path: "endfieldmodcontroller/crash/bundle_game.py"
    line: 1
    end_line: 194
  - path: "endfieldmodcontroller/crash/bundle_side.py"
    line: 1
    end_line: 130
  - path: "endfieldmodcontroller/crash/bundle_zip.py"
    line: 1
    end_line: 52
apis:
  - protocol: rpc
    path: "collect_game_logs"
    description:
      zh: >
          collect_game_logs
          
      en: >
          collect_game_logs
          
  - protocol: rpc
    path: "make_zip"
    description:
      zh: >
          make_zip
          
      en: >
          make_zip
          
deps:
  - kind: reference
    to: modecontroller.backend.observe.crash-paths
    label: {zh: "用路径推导", en: "用路径推导"}
---
