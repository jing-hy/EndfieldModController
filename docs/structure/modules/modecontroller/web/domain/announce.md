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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:39.847Z"
fingerprint: b89d91ca77cc529ed8382fc0babfb123b672e61c0d508ae5009a21d77f915dba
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
