---
uid: 8bf62711
id: modecontroller.backend.overlay.interface.window
parent: modecontroller.backend.overlay.interface
tags: [overlay, window]
name: {zh: "窗口样式与显隐", en: "Window Styling & Show/Hide"}
description:
  zh: >
      把面板做成无标题栏、不进任务栏、半透明、圆角的浮窗，并负责显隐原语、前台归还、句柄解析。改完让系统重算非客户区并回读结果——设置了不等于生效了。
      
  en: >
      把面板做成无标题栏、不进任务栏、半透明、圆角的浮窗，并负责显隐原语、前台归还、句柄解析。改完让系统重算非客户区并回读结果——设置了不等于生效了。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.547Z"
fingerprint: 9c1a38d62b8cb7182da9ae85365ed2c3eed154fce4d6b6c1b4647b6f8e2671bf
source:
  - path: "endfieldmodcontroller/overlay/window.py"
apis:
  - protocol: rpc
    path: "overlay.window.style_panel"
    description:
      zh: >
          钉死面板窗口样式
          
      en: >
          Pin the panel window style
          
  - protocol: rpc
    path: "overlay.window.apply_round_region"
    description:
      zh: >
          按 DPI 裁圆角
          
      en: >
          Round corners by DPI
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.interface.win32
    label: {zh: "调用", en: "Calls"}
---
