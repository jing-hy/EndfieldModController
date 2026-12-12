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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.481Z"
fingerprint: 8423ec77118a398acda3be4bddb3941c68a1895fb2eed8ee90ed8cba12335704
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
