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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.036Z"
fingerprint: f693c617a972583ccab85048776246045ebf67000b92e9853acd257df394a474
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
