---
uid: b3000003
id: modecontroller.web.shell.top-bar
parent: modecontroller.web.shell
tags: [frontend, ui]
name: {zh: "顶栏", en: "Top Bar"}
description:
  zh: >
      只显示当前页标题。
      
  en: >
      Current page title only.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:21.590Z"
fingerprint: 3293bde45792ccb8b99032a82722ad687561b22c3363d00ce49cc5adbc8e04a6
source:
  - path: "frontend/src/components/shell/TopBar.vue"
apis:
  - protocol: rpc
    path: "shell.TopBar.title"
    description:
      zh: >
          组件入参 title。
      en: >
          Component prop title.
  - protocol: rpc
    path: "shell.TopBar.type"
    description:
      zh: >
          组件入参 type。
      en: >
          Component prop type.
  - protocol: rpc
    path: "shell.TopBar.default"
    description:
      zh: >
          组件入参 default。
      en: >
          Component prop default.
---
