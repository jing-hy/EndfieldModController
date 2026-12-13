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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.965Z"
fingerprint: 15238cccff9ddce6d8b57a5ee574376f473a8322ef6e1edfd1435099f2338e7d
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
