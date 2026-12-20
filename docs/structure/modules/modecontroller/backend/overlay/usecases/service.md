---
uid: 4e10bca3
id: modecontroller.backend.overlay.usecases.service
parent: modecontroller.backend.overlay.usecases
tags: [overlay, service]
name: {zh: "覆盖层服务编排", en: "Overlay Service Orchestration"}
description:
  zh: >
      覆盖层的唯一生命周期入口：待命（不建窗）→ 起监督线程等游戏 → 门禁通过才建窗与绑定 → 注册热键并显示 → 游戏退出收起 → 关闭时先停线程再销毁窗口。入口文件只调它的三个方法。
      
  en: >
      覆盖层的唯一生命周期入口：待命（不建窗）→ 起监督线程等游戏 → 门禁通过才建窗与绑定 → 注册热键并显示 → 游戏退出收起 → 关闭时先停线程再销毁窗口。入口文件只调它的三个方法。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 85a7a05bb67d403e87af575500c4756095e91f75bf2fe5ecfd820e8faefb50f9
source:
  - path: "endfieldmodcontroller/usecases/overlay/service.py"
    line: 1
    end_line: 372
apis:
  - protocol: rpc
    path: "overlay.service.create_service"
    description:
      zh: >
          构造覆盖层服务
          
      en: >
          Build the overlay service
          
  - protocol: rpc
    path: "overlay.service.OverlayService.start"
    description:
      zh: >
          待命并起监督线程
          
      en: >
          Stand by and start the supervisor
          
  - protocol: rpc
    path: "overlay.service.OverlayService.shutdown"
    description:
      zh: >
          停线程并销毁窗口
          
      en: >
          Stop threads and destroy the window
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.usecases.gate
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.host
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.hotkey
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.style
    label: {zh: "调用", en: "Calls"}
---
