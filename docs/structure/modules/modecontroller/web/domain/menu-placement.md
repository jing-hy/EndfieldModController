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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:44.273Z"
fingerprint: d55c23192399bcbc52e97b2b05702b1ed24cec95344576afad792b38535053cb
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
