---
uid: 6472b9f3
id: modecontroller.backend.overlay.panel.apply
parent: modecontroller.backend.overlay.panel
tags: [panel, apply]
name: {zh: "切档写入", en: "Advance & Persist"}
description:
  zh: >
      把一个动作切到下一档：按视图算出的下一档写进 ini 并记下序号，之后由调用方排队一次重载。
      
  en: >
      把一个动作切到下一档：按视图算出的下一档写进 ini 并记下序号，之后由调用方排队一次重载。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.676Z"
fingerprint: 47e717565c36305d4f6e67b4853b374e9467dd356d5eed479f2e8730d22eae5f
source:
  - path: "endfieldmodcontroller/usecases/panel/apply.py"
apis:
  - protocol: rpc
    path: "panel.advance_action"
    description:
      zh: >
          切到下一档并写回
          
      en: >
          Advance one option and persist
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.panel.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.state
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.views
    label: {zh: "调用", en: "Calls"}
---
