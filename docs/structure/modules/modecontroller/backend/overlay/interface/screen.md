---
uid: 52e5ae08
id: modecontroller.backend.overlay.interface.screen
parent: modecontroller.backend.overlay.interface
tags: [overlay, screen]
name: {zh: "屏幕与 DPI 查询", en: "Screen & DPI Queries"}
description:
  zh: >
      虚拟屏幕边界、鼠标位置与左键状态、窗口所在显示器的 DPI 缩放、前台窗口工作区；取不到一律给主屏兜底。
      
  en: >
      虚拟屏幕边界、鼠标位置与左键状态、窗口所在显示器的 DPI 缩放、前台窗口工作区；取不到一律给主屏兜底。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.365Z"
fingerprint: e9fa7db0eb9370502881f4d165b3feebc13ab4880ca2b14fce4fa7bbd8828872
source:
  - path: "endfieldmodcontroller/overlay/screen.py"
apis:
  - protocol: rpc
    path: "overlay.screen.virtual_screen"
    description:
      zh: >
          虚拟屏幕边界
          
      en: >
          Virtual screen bounds
          
  - protocol: rpc
    path: "overlay.screen.dpi_scale"
    description:
      zh: >
          显示器 DPI 缩放
          
      en: >
          Monitor DPI scale
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.interface.win32
    label: {zh: "调用", en: "Calls"}
---
