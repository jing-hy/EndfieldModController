---
uid: 7809b3be
id: modecontroller.web.overlay.entry
parent: modecontroller.web.overlay
tags: [frontend, overlay]
name: {zh: "面板入口", en: "Overlay entry"}
description:
  zh: >
      独立构建入口：挂载面板并按 localStorage 先铺主题，避免深浅色闪一下。
      
  en: >
      Independent entry: mount and pre-apply theme from localStorage.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.033Z"
fingerprint: c01908616ab9454675a6a38dff0e6e55aaf80e6d2d50dd023bca7a631280e5ab
source:
  - path: "frontend/src/overlay/main.js"
apis:
  - protocol: file
    path: "main"
    description:
      zh: >
          纯数据/配置：面板入口；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Overlay entry); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.overlay.page
    label: {zh: "挂载面板", en: "Mounts the panel"}
  - kind: call
    to: modecontroller.web.overlay.bridge
    label: {zh: "注入桥", en: "Provides the bridge"}
---
