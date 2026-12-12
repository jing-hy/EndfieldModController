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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.805Z"
fingerprint: a56653a5ccbff80692415866c3d9674486a93872d3472c4d021d310e3d3aa8c5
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
