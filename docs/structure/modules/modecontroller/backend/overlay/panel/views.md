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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.807Z"
fingerprint: 101c7a97b48be238fe53c4284ede31a4d842008af445b7ae1674502a9c81a193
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
