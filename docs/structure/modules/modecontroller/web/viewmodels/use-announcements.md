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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.029Z"
fingerprint: 7d1fddd38c823e729e87bbe05a067f36605e2ed3056056efdf7390189d13acc5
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
