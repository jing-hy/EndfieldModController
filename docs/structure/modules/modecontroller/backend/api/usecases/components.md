---
uid: f65ead6e
id: modecontroller.backend.api.usecases.components
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "组件开关", en: "Component Switches"}
description:
  zh: >
      四道闸门、组件标签表、开关回读。
      
  en: >
      四道闸门、组件标签表、开关回读。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 944603b3947b0c13414a456b5baba8af1a27440eacac6998b5731ba89ec2d42f
source:
  - path: "endfieldmodcontroller/usecases/session/components.py"
    line: 1
    end_line: 283
apis:
  - protocol: rpc
    path: "session.components.Gate"
    description:
      zh: >
          对外接口 Gate
          
      en: >
          Public entry Gate
          
  - protocol: rpc
    path: "session.components.addon_gate"
    description:
      zh: >
          对外接口 addon_gate
          
      en: >
          Public entry addon_gate
          
  - protocol: rpc
    path: "session.components.addon_config_key"
    description:
      zh: >
          对外接口 addon_config_key
          
      en: >
          Public entry addon_config_key
          
---
