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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.563Z"
fingerprint: 93bd9338f000694c08e96721934b07db9aba1dec5ccc37600f5d1ef20950ce9b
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
