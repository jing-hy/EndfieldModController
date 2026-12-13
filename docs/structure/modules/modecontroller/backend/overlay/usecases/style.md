---
uid: eae6b7ce
id: modecontroller.backend.overlay.usecases.style
parent: modecontroller.backend.overlay.usecases
tags: [overlay, style]
name: {zh: "面板外观换算", en: "Panel Appearance"}
description:
  zh: >
      整窗透明度档位（深浅主题各一）与面板缩放的换算规则，纯数值，不碰窗口。
      
  en: >
      整窗透明度档位（深浅主题各一）与面板缩放的换算规则，纯数值，不碰窗口。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.968Z"
fingerprint: 979460701bc833dda67b57b31bcac04bee4cd6bb43ad34f21888d94ca9d40510
source:
  - path: "endfieldmodcontroller/usecases/overlay/style.py"
apis:
  - protocol: rpc
    path: "overlay.style.alpha_level"
    description:
      zh: >
          按主题取透明度档
          
      en: >
          Opacity step by theme
          
  - protocol: rpc
    path: "overlay.style.scaled_radius"
    description:
      zh: >
          按 DPI 换算圆角
          
      en: >
          Corner radius by DPI
          
---
