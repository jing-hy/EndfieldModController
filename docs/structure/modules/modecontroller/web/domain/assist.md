---
uid: 784a3fbe
id: modecontroller.web.domain.assist
parent: modecontroller.web.domain
tags: [frontend]
name: {zh: "辅助页判断", en: "Assist judgement"}
description:
  zh: >
      kind=assist 过滤、子类固定顺序、壁纸互斥（复用 Mod 库判断）。
      
  en: >
      Assist filtering and wallpaper exclusion.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.086Z"
fingerprint: 67f30d343b36e76c3dc8dad25cbe3a5eff45ca44f88b602dcf8f50e2ad3086a6
source:
  - path: "frontend/src/domain/assist.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.modlib
    label: {zh: "复用勾选与分互斥", en: "Reuses selection rules"}
---
