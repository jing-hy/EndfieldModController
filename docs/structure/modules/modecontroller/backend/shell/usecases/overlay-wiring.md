---
uid: 35b51750
id: modecontroller.backend.shell.usecases.overlay-wiring
parent: modecontroller.backend.shell.usecases
tags: [shell]
name: {zh: "覆盖层接线", en: "Overlay Wiring"}
description:
  zh: >
      只做两件事：待命时构造成覆盖层服务（不建窗），关主窗时让服务先收尾再允许关闭。覆盖层编排在覆盖层域一处。
      
  en: >
      只做两件事：待命时构造成覆盖层服务（不建窗），关主窗时让服务先收尾再允许关闭。覆盖层编排在覆盖层域一处。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.376Z"
fingerprint: 9e604e843d21c92e87bb31cace3f44b6468325e6b55d3175d07be1c0350d1a90
source:
  - path: "endfieldmodcontroller/usecases/app/overlay_wiring.py"
apis:
  - protocol: rpc
    path: "app.overlay_standby"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "app.overlay_on_closing"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.shell.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
