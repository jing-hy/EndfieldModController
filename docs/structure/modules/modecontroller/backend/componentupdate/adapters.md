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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.624Z"
fingerprint: a82acea471cda60e4a39439bec3cef31df0147bfd0bb6268337a13f10a107cc9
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
