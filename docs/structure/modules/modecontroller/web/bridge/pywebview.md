---
uid: b200001c
id: modecontroller.web.bridge.pywebview
parent: modecontroller.web.bridge
tags: [bridge]
name: {zh: "真实端口", en: "Pywebview Port"}
description:
  zh: >
      按方法名等就绪，再调用 window.pywebview.api。
      
  en: >
      Real pywebview implementation.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.024Z"
fingerprint: 5646801aee5a539ecfce8ffc876b13741a102419764c65e58252dc1c930c864d
source:
  - path: "frontend/src/lib/bridge/pywebview.ts"
apis:
  - protocol: rpc
    path: "bridge.pywebview.createPywebviewPort"
    description:
      zh: >
          createPywebviewPort 的对外入口。
          
      en: >
          Public entry createPywebviewPort of Pywebview Port.
          
---
