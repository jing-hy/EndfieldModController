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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:31.284Z"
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
