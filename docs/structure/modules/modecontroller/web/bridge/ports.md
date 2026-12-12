---
uid: b200001b
id: modecontroller.web.bridge.ports
parent: modecontroller.web.bridge
tags: [bridge]
name: {zh: "桥接端口", en: "Bridge Port"}
description:
  zh: >
      领域声明的接口：ready / waitReady / invoke / reportError。
      
  en: >
      Domain-declared bridge port.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:27.944Z"
fingerprint: 85255cb5ce42f79774981d6a13fd9ab10c7c4ab9df93bbfee912ac910cd3053b
source:
  - path: "frontend/src/lib/bridge/ports.ts"
apis:
  - protocol: file
    path: "ports"
    description:
      zh: >
          纯数据/配置：桥接端口；没有可调用入口，值直接从这里取。
      en: >
          Pure data or configuration (Bridge Port); nothing callable, values are read directly.
---
