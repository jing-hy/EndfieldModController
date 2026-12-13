---
uid: 6df42eb2
id: modecontroller.web.overlay.bridge
parent: modecontroller.web.overlay
tags: [frontend, overlay]
name: {zh: "面板桥", en: "Overlay bridge"}
description:
  zh: >
      覆盖层专用最小桥：失败不弹系统框（会穿透游戏画面），只把错误交给面板。
      
  en: >
      Minimal bridge that never opens a system dialog over the game.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.032Z"
fingerprint: b141e856463bbc148543d0b4d9dcc06c3999802246051c077eb48bb3cff1259c
source:
  - path: "frontend/src/overlay/bridge.js"
apis:
  - protocol: rpc
    path: "overlay.bridge.ready"
    description:
      zh: >
          ready 的对外入口。
          
      en: >
          Public entry ready of Overlay bridge.
          
  - protocol: rpc
    path: "overlay.bridge.waitReady"
    description:
      zh: >
          waitReady 的对外入口。
          
      en: >
          Public entry waitReady of Overlay bridge.
          
  - protocol: rpc
    path: "overlay.bridge.call"
    description:
      zh: >
          call 的对外入口。
          
      en: >
          Public entry call of Overlay bridge.
          
---
