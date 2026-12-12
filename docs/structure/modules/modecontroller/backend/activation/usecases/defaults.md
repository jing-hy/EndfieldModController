---
uid: dd1a3e6e
id: modecontroller.backend.activation.usecases.defaults
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "默认档位种子", en: "Default Option Seed"}
description:
  zh: >
      用户还没保存过状态时，给选中 Mod 一个可见的默认档位。
      
  en: >
      用户还没保存过状态时，给选中 Mod 一个可见的默认档位。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.455Z"
fingerprint: 9f70adb97e1f1ca2253f812c944db22bcbe4c1302507488fc97517102b0627da
source:
  - path: "endfieldmodcontroller/usecases/activation/defaults.py"
apis:
  - protocol: rpc
    path: "apply_default_action_states"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
