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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.984Z"
fingerprint: 016e3ecbb0c778f2194ed83acb34b49e37eff8fec1732ca6614a5e9940c10eea
source:
  - path: "endfieldmodcontroller/usecases/store/ports.py"
    line: 1
    end_line: 83
apis:
  - protocol: rpc
    path: "store.ports.Http"
    description:
      zh: >
          Http
          
      en: >
          Http
          
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "默认超时", en: "Default timeout"}
---
