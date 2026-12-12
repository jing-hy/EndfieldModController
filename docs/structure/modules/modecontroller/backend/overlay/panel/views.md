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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.564Z"
fingerprint: 2d7b4a41d2427a9cd0a6baffd9807bd0f0d889cfc8cfe0b337a11712fa4e79d2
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
