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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.468Z"
fingerprint: 55269273382587bc3d80f62a6d6ecff88dc2d1f31de2d4a9c0862a0fb3bc05ad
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
