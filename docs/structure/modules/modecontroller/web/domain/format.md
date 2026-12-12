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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:42.982Z"
fingerprint: eb177a8cfb81a12cc77abc42d97af01a128fdd0bd58f8f40397e6afe1440ea6b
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
