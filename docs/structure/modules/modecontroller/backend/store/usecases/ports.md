---
uid: 5f0ab201
id: modecontroller.backend.store.usecases.ports
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城端口声明", en: "Store Ports"}
description:
  zh: >
      五个能力端口（Http / Files / Images / Aliases / Tasks）的 Protocol 声明：用例层只认识形状，接口层实现、组合根注入。
      
  en: >
      Protocols for the five capabilities (Http / Files / Images / Aliases / Tasks): the use cases know only the shape; the interface layer implements it and the composition root injects it.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.036Z"
fingerprint: 045e6f3e67d725c699ef2fc0b7f7b98bde24ffe711cf736dc26b00dc0e134cea
source:
  - path: "endfieldmodcontroller/usecases/store/ports.py"
    line: 1
    end_line: 83
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "默认超时", en: "Default timeout"}
---
