---
uid: abf9cb6b
id: modecontroller.backend.baseline.adapters
parent: modecontroller.backend.baseline
tags: [baseline]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把基线域声明的每个端口方法逐个薄转发到接口层与既有门面（ReShade 卡的游戏目录/代理判定、fsutil），零判断。
      
  en: >
      把基线域声明的每个端口方法逐个薄转发到接口层与既有门面（ReShade 卡的游戏目录/代理判定、fsutil），零判断。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:42:32.035Z"
fingerprint: e259ab70c247fa0fe41f76d257a8da6574ced25bbe72165a2bc9b7d5198f2488
source:
  - path: "endfieldmodcontroller/adapters/baseline_ports.py"
apis:
  - protocol: rpc
    path: "baseline.ports.build"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.interface.files
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.interface.upstream
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.interface.detect
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.interface.snapshot
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
