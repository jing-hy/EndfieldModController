---
uid: 855509d5
id: modecontroller.backend.overlay.usecases.ports
parent: modecontroller.backend.overlay.usecases
tags: [overlay, ports]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      宿主需要的全部外部能力：屏幕、窗口、热键、进程、外壳（建窗/销毁/页面就绪）、游戏侧状态。只描述形状，不 import 任何实现。
      
  en: >
      宿主需要的全部外部能力：屏幕、窗口、热键、进程、外壳（建窗/销毁/页面就绪）、游戏侧状态。只描述形状，不 import 任何实现。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.968Z"
fingerprint: 01a4428aa61cc88e49fc3a88058811eb6f1f016380b7e6212d1d947daa7d80d2
source:
  - path: "endfieldmodcontroller/usecases/overlay/ports.py"
apis:
  - protocol: rpc
    path: "overlay.ports.screen"
    description:
      zh: >
          屏幕端口形状
          
      en: >
          Screen port shape
          
  - protocol: rpc
    path: "overlay.ports.windows"
    description:
      zh: >
          窗口端口形状
          
      en: >
          Windows port shape
          
---
