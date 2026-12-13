---
uid: b3000004
id: modecontroller.web.shell.boot-overlay
parent: modecontroller.web.shell
tags: [frontend, ui]
name: {zh: "首屏加载遮罩", en: "Boot Overlay"}
description:
  zh: >
      状态没到之前盖住界面；超过 12 秒给「先进界面」出口。
      
  en: >
      Startup overlay with escape hatch.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.036Z"
fingerprint: 94d5b503488cf6a08e2a689d4a688fe601b1d4a8e0333e65937cf742176693d2
source:
  - path: "frontend/src/components/shell/BootOverlay.vue"
apis:
  - protocol: rpc
    path: "shell.BootOverlay.stuck"
    description:
      zh: >
          组件入参 stuck。
          
      en: >
          Component prop stuck.
          
  - protocol: rpc
    path: "shell.BootOverlay.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "shell.BootOverlay.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "shell.BootOverlay.phase"
    description:
      zh: >
          组件入参 phase。
          
      en: >
          Component prop phase.
          
---
