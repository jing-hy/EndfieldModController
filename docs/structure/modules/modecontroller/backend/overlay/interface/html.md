---
uid: 3fdb02e1
id: modecontroller.backend.overlay.interface.html
parent: modecontroller.backend.overlay.interface
tags: [overlay, path]
name: {zh: "面板页面定位", en: "Panel Page Location"}
description:
  zh: >
      覆盖层页面位置的唯一真源：源码布局与打包布局两种都认，返回真的存在的那条（都不存在返回源码布局供报错展示）。
      
  en: >
      覆盖层页面位置的唯一真源：源码布局与打包布局两种都认，返回真的存在的那条（都不存在返回源码布局供报错展示）。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.675Z"
fingerprint: 9e65d700aff7f0a9a1a74ba9e5eab0a734984cd8f4530bd8cb14ab0a85319837
source:
  - path: "endfieldmodcontroller/overlay/html.py"
apis:
  - protocol: rpc
    path: "overlay.html.overlay_html_path"
    description:
      zh: >
          面板页面位置的唯一真源
          
      en: >
          Single source of the panel page path
          
---
