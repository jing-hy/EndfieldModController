---
uid: b3000002
id: modecontroller.web.shell.side-bar
parent: modecontroller.web.shell
tags: [frontend, ui]
name: {zh: "侧栏", en: "Side Bar"}
description:
  zh: >
      页签导航 + 下载徽标 + 自更新 + 设置入口；根节点带 data-mc-current-tab。
      
  en: >
      Sidebar navigation and entries.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.018Z"
fingerprint: c94fa8c8723c53a08e2c624a651557e76915d9183ba17f104dc388e928a6e25d
source:
  - path: "frontend/src/components/shell/SideBar.vue"
apis:
  - protocol: rpc
    path: "shell.SideBar.tabs"
    description:
      zh: >
          组件入参 tabs。
          
      en: >
          Component prop tabs.
          
  - protocol: rpc
    path: "shell.SideBar.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "shell.SideBar.required"
    description:
      zh: >
          组件入参 required。
          
      en: >
          Component prop required.
          
  - protocol: rpc
    path: "shell.SideBar.current"
    description:
      zh: >
          组件入参 current。
          
      en: >
          Component prop current.
          
  - protocol: rpc
    path: "shell.SideBar.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
---
