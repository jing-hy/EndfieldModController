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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.985Z"
fingerprint: a6ee30d98f8f242fba5994bbd961fdbb86b8a5582809a3754f25774c14699c7c
source:
  - path: "frontend/src/domain/assist.ts"
apis:
  - protocol: rpc
    path: "domain.assist.WALLPAPER_GROUP"
    description:
      zh: >
          WALLPAPER_GROUP 的对外入口。
          
      en: >
          Public entry WALLPAPER_GROUP of Assist judgement.
          
  - protocol: rpc
    path: "domain.assist.ASSIST_GROUP_ORDER"
    description:
      zh: >
          ASSIST_GROUP_ORDER 的对外入口。
          
      en: >
          Public entry ASSIST_GROUP_ORDER of Assist judgement.
          
  - protocol: rpc
    path: "domain.assist.FALLBACK_GROUP"
    description:
      zh: >
          FALLBACK_GROUP 的对外入口。
          
      en: >
          Public entry FALLBACK_GROUP of Assist judgement.
          
  - protocol: rpc
    path: "domain.assist.assistMods"
    description:
      zh: >
          assistMods 的对外入口。
          
      en: >
          Public entry assistMods of Assist judgement.
          
  - protocol: rpc
    path: "domain.assist.isWallpaper"
    description:
      zh: >
          isWallpaper 的对外入口。
          
      en: >
          Public entry isWallpaper of Assist judgement.
          
  - protocol: rpc
    path: "domain.assist.layoutOf"
    description:
      zh: >
          layoutOf 的对外入口。
          
      en: >
          Public entry layoutOf of Assist judgement.
          
deps:
  - kind: call
    to: modecontroller.web.domain.modlib
    label: {zh: "复用勾选与分互斥", en: "Reuses selection rules"}
---
