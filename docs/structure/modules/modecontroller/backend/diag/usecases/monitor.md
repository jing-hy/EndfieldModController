---
uid: 82931b8c
id: modecontroller.backend.diag.usecases.monitor
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "游戏进程监视", en: "Process Monitor"}
description:
  zh: >
      开始/停止/超时、退出判定顺序、退出码解释。
      
  en: >
      开始/停止/超时、退出判定顺序、退出码解释。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.337Z"
fingerprint: b89b4d193aabc349448dfc4a54797c31e604e6a0b338fe19f1535b9a7fc8b768
source:
  - path: "endfieldmodcontroller/usecases/diag/monitor.py"
    line: 1
    end_line: 224
apis:
  - protocol: rpc
    path: "gone_reason"
    description:
      zh: >
          对外接口 gone_reason
          
      en: >
          Public entry gone_reason
          
  - protocol: rpc
    path: "after_game_exit"
    description:
      zh: >
          对外接口 after_game_exit
          
      en: >
          Public entry after_game_exit
          
  - protocol: rpc
    path: "monitor_process"
    description:
      zh: >
          对外接口 monitor_process
          
      en: >
          Public entry monitor_process
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.exit-codes
    label: {zh: "同层用例", en: "sibling use case"}
---
