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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.484Z"
fingerprint: c99d5739d3ad6e91279594552aa6c7a2a54be7fd641e7bde8207c65b952dbd39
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
