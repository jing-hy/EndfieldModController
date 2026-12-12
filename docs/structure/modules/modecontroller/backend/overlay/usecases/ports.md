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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.565Z"
fingerprint: 69a949d3a5492b1ab7b74f890671c409f519ac3f0c4fd93bde775f51f0e58e32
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
