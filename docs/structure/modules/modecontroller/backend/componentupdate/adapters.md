---
uid: da1aa1ea
id: modecontroller.backend.componentupdate.adapters
parent: modecontroller.backend.componentupdate
tags: [refactor-v2]
name: {zh: "组件更新端口实现", en: "Component Update Port Adapters"}
description:
  zh: >
      七个端口的薄转发（零判断）；跨域安装器转发到乳摇 / Poser / 触摸形变各自门面。
      
  en: >
      Thin forwarding for seven ports; the cross-domain installers forward to the SBM, Poser and touch-mod facades.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.919Z"
fingerprint: c0df821c29a616ce2d4fb6fad35f7910c334d65d6ae3d5186319113f1388ff05
source:
  - path: "endfieldmodcontroller/adapters/componentupdate_ports.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.adapters.build_ports"
    description:
      zh: >
          组合根：造一组端口实现。
          
      en: >
          Composition root: build one port set.
          
---
