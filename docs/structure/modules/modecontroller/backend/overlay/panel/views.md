---
uid: dcdaa95c
id: modecontroller.backend.overlay.panel.views
parent: modecontroller.backend.overlay.panel
tags: [panel, views]
name: {zh: "动作视图", en: "Action Views"}
description:
  zh: >
      把动作清单变成界面能直接渲染的按钮视图：显示名、进度、状态点、可切换性，以及按“角色 → Mod”分组。
      
  en: >
      把动作清单变成界面能直接渲染的按钮视图：显示名、进度、状态点、可切换性，以及按“角色 → Mod”分组。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.372Z"
fingerprint: 7bf6240c7955da76489293c00e5a0e3d9b15d00e884231048dc0182dd2eb4e63
source:
  - path: "endfieldmodcontroller/usecases/panel/views.py"
apis:
  - protocol: rpc
    path: "panel.views.build_views"
    description:
      zh: >
          动作 → 按钮视图
          
      en: >
          Actions to button views
          
  - protocol: rpc
    path: "panel.views.group_views"
    description:
      zh: >
          按角色与 Mod 分组
          
      en: >
          Group by character then mod
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.panel.ports
    label: {zh: "调用", en: "Calls"}
---
