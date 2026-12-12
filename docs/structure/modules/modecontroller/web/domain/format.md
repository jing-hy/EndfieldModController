---
uid: b2000003
id: modecontroller.web.domain.format
parent: modecontroller.web.domain
tags: [frontend, domain]
name: {zh: "单位与时间格式化", en: "Formatting"}
description:
  zh: >
      humanSize / fmtTime：浮点修复与 mm:ss。
      
  en: >
      Size and time formatting.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.987Z"
fingerprint: 6a0608b6e8080ce1a0df37ba07cab413ce9bce083996bc6b84944acd15b13135
source:
  - path: "frontend/src/domain/format.ts"
apis:
  - protocol: rpc
    path: "domain.format.humanSize"
    description:
      zh: >
          humanSize 的对外入口。
          
      en: >
          Public entry humanSize of Formatting.
          
  - protocol: rpc
    path: "domain.format.fmtTime"
    description:
      zh: >
          fmtTime 的对外入口。
          
      en: >
          Public entry fmtTime of Formatting.
          
---
