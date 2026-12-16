---
uid: b4000002
id: modecontroller.web.viewmodels.use-announcements
parent: modecontroller.web.viewmodels
tags: [frontend, viewmodel]
name: {zh: "公告与桌面提醒", en: "Announcements VM"}
description:
  zh: >
      公告消费（幂等、挂在每次状态刷新上）与「程序在桌面运行」提醒。
      
  en: >
      Announcement consumption and desktop-root prompt.
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T15:17:38.620Z"
fingerprint: 60e9a6455415e8368d82d3f044d0995cadb8e8ddba9b10d071da601a21faeeb0
source:
  - path: "frontend/src/viewmodels/useAnnouncements.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useAnnouncements.useAnnouncements"
    description:
      zh: >
          useAnnouncements 的对外入口。
          
      en: >
          Public entry useAnnouncements of Announcements VM.
          
---
