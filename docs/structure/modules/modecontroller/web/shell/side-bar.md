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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 18ec3988e30b951c749a2856eab8961727a676ba339dd01eb0c0f091e3017a60
source:
  - path: "frontend/src/components/shell/SideBar.vue"
    line: 1
    end_line: 47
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
