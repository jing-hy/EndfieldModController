---
uid: b2000004
id: modecontroller.web.domain.menu-placement
parent: modecontroller.web.domain
tags: [frontend, domain]
name: {zh: "就地菜单几何", en: "Menu Placement"}
description:
  zh: >
      按钮矩形 + 菜单尺寸 + 视口 → 夹取后的位置。
      
  en: >
      Menu placement maths.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.028Z"
fingerprint: e5ce52bcfa5bf25123f15b564b87bb20a1d11c4ef4f4dc6405b7013a58f26ea1
source:
  - path: "frontend/src/domain/menu-placement.ts"
apis:
  - protocol: rpc
    path: "domain.menu-placement.MENU_GAP"
    description:
      zh: >
          MENU_GAP 的对外入口。
          
      en: >
          Public entry MENU_GAP of Menu Placement.
          
  - protocol: rpc
    path: "domain.menu-placement.MENU_MARGIN"
    description:
      zh: >
          MENU_MARGIN 的对外入口。
          
      en: >
          Public entry MENU_MARGIN of Menu Placement.
          
  - protocol: rpc
    path: "domain.menu-placement.placeMenu"
    description:
      zh: >
          placeMenu 的对外入口。
          
      en: >
          Public entry placeMenu of Menu Placement.
          
---
