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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.372Z"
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
