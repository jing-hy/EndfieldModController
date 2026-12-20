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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: cb222e30f1943ea34877adfb8dc3952d3d025efa07f35d2ac43f0448925f91db
source:
  - path: "endfieldmodcontroller/usecases/app/overlay_wiring.py"
    line: 1
    end_line: 130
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
