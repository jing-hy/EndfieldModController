---
uid: dcdaa95c
id: modecontroller.backend.overlay.panel.views
parent: modecontroller.backend.overlay.panel
tags: [panel, views]
name: {zh: "动作视图", en: "Action Views"}
description:
  zh: >
      动作清单 → 可点的按钮 → 分组；另提供清单的 (修改时间, 大小) 签名，供面板判「清单被重新生成过」。
      
  en: >
      Action manifest to clickable buttons and groups; also exposes the manifest (mtime, size) signature so the panel can tell it was regenerated.
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T16:28:20.258Z"
fingerprint: 0be07d119ac7f5b372522295d06511dcf7c1efe762cfaf86999e685fe28a64da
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
