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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.652Z"
fingerprint: 92ffea49581fbcdc64efb2bcb8e4f740ec215091ed5731c8cde86cef998c8ed0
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
