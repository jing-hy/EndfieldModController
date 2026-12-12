---
uid: b200001f
id: modecontroller.web.bridge.root
parent: modecontroller.web.bridge
tags: [bridge]
name: {zh: "桥接组合根", en: "Bridge Root"}
description:
  zh: >
      按编译期常量选端口，提供类型化 call / callQuiet。
      
  en: >
      Composition root choosing the port.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:29.186Z"
fingerprint: 7b183879dcbec9820234f1a4b544706b9c700e244e26c8f766608b1dfccae8bf
source:
  - path: "frontend/src/lib/bridge/index.ts"
apis:
  - protocol: rpc
    path: "bridge.index.READY_TIMEOUT_MS"
    description:
      zh: >
          READY_TIMEOUT_MS 的对外入口。
      en: >
          Public entry READY_TIMEOUT_MS of Bridge Root.
  - protocol: rpc
    path: "bridge.index.setBridgePort"
    description:
      zh: >
          setBridgePort 的对外入口。
      en: >
          Public entry setBridgePort of Bridge Root.
  - protocol: rpc
    path: "bridge.index.setBridgeErrorSink"
    description:
      zh: >
          setBridgeErrorSink 的对外入口。
      en: >
          Public entry setBridgeErrorSink of Bridge Root.
  - protocol: rpc
    path: "bridge.index.ensureBridge"
    description:
      zh: >
          ensureBridge 的对外入口。
      en: >
          Public entry ensureBridge of Bridge Root.
  - protocol: rpc
    path: "bridge.index.currentPort"
    description:
      zh: >
          currentPort 的对外入口。
      en: >
          Public entry currentPort of Bridge Root.
  - protocol: rpc
    path: "bridge.index.bridgeReady"
    description:
      zh: >
          bridgeReady 的对外入口。
      en: >
          Public entry bridgeReady of Bridge Root.
---
