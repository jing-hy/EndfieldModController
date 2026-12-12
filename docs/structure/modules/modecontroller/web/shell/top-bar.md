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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.019Z"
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
