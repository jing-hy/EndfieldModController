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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.967Z"
fingerprint: 9c86346c1130c20981220af1b48d9a5764d4897bc7e256bd90d67489cb90c05c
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
