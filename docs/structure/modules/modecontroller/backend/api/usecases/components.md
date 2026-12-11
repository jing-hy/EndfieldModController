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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.315Z"
fingerprint: ffae270a30794565ac7b5820640c9680b6f241121aa5680a1847017d15ec6341
source:
  - path: "endfieldmodcontroller/usecases/session/components.py"
    line: 1
    end_line: 276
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
