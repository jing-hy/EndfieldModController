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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.977Z"
fingerprint: 3b78769cec91a64adf177242899488e90a446052b675ad1df083425ded0f3693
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
