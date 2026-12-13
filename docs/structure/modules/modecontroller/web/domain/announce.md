---
uid: b2000002
id: modecontroller.web.domain.announce
parent: modecontroller.web.domain
tags: [frontend, domain]
name: {zh: "公告适配", en: "Announcements"}
description:
  zh: >
      后端公告字段叫法容错与空条目过滤。
      
  en: >
      Normalises announcement payloads.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.027Z"
fingerprint: 7e8ec816235ae109ff79fb34e2f3181886050e3e63edf84fb46afff6cc4ecc30
source:
  - path: "frontend/src/domain/announce.ts"
apis:
  - protocol: rpc
    path: "domain.announce.normalizeAnnouncements"
    description:
      zh: >
          normalizeAnnouncements 的对外入口。
          
      en: >
          Public entry normalizeAnnouncements of Announcements.
          
---
