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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:05.877Z"
fingerprint: 125c6f49e1cde3900f4ac06ff1e33f876b0dcb7458ff08a559f6f7847ec479d8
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
