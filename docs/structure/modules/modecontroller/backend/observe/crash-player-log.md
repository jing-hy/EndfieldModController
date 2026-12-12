---
uid: 89d23829
id: modecontroller.backend.observe.crash-player-log
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "游戏自己的 Player.log：正常退出统计与崩溃段提取。", en: "Player.log Observations"}
description:
  zh: >
      游戏自己的 Player.log：正常退出统计与崩溃段提取。；游戏日志里的错误行：按签名聚合、按最后出现位置排序。
      
  en: >
      Normal-exit unload markers, crash sections, and error lines aggregated by signature.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.557Z"
fingerprint: 29e2385679756da43f0251fcfb4d4d614242c4cc1d0524fdc7b217bf0e0ce104
source:
  - path: "endfieldmodcontroller/crash/player_log.py"
    line: 1
    end_line: 70
  - path: "endfieldmodcontroller/crash/game_errors.py"
    line: 1
    end_line: 62
apis:
  - protocol: rpc
    path: "normal_exit_marker"
    description:
      zh: >
          normal_exit_marker
          
      en: >
          normal_exit_marker
          
  - protocol: rpc
    path: "player_log_text"
    description:
      zh: >
          player_log_text
          
      en: >
          player_log_text
          
  - protocol: rpc
    path: "game_errors"
    description:
      zh: >
          game_errors
          
      en: >
          game_errors
          
deps:
  - kind: reference
    to: modecontroller.backend.observe.crash-paths
    label: {zh: "用路径与正则", en: "用路径与正则"}
---
