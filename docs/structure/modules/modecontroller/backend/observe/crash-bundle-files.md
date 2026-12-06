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
      
revision: 0996f0840d682bc1599012b5c30045c26b60db87
updated_at: "2026-12-06T09:08:27.684Z"
fingerprint: 7dd397e9164f0eed40e81cdc685dec7e5d781c2b8b8ba754925e3a16cf21be7e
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
