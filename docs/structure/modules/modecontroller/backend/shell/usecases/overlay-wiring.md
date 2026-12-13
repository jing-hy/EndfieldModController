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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.981Z"
fingerprint: 9ee30f027473ebdf35a0587f0e8137850e7a2c219a7f3e557d7c63906a4b8a96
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
