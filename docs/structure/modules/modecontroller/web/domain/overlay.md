---
uid: 258f46e3
id: modecontroller.web.domain.overlay
parent: modecontroller.web.domain
tags: [frontend, overlay]
name: {zh: "面板判断", en: "Overlay judgement"}
description:
  zh: >
      档位循环、灰行判据与原因、状态点色调与文案、重载提示窗口、分组排序（纯函数，零 import）。
      
  en: >
      Next tier, greyed rows, status tones, reload window, group order (pure).
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.028Z"
fingerprint: ecff37842321b493d5be3446332e38a66d4b214a4a0a0ae0444f43fd93f4d2db
source:
  - path: "frontend/src/domain/overlay.ts"
apis:
  - protocol: rpc
    path: "domain.overlay.panelPhase"
    description:
      zh: >
          panelPhase 的对外入口。
          
      en: >
          Public entry panelPhase of Overlay judgement.
          
  - protocol: rpc
    path: "domain.overlay.nextIndex"
    description:
      zh: >
          nextIndex 的对外入口。
          
      en: >
          Public entry nextIndex of Overlay judgement.
          
  - protocol: rpc
    path: "domain.overlay.isActionDisabled"
    description:
      zh: >
          isActionDisabled 的对外入口。
          
      en: >
          Public entry isActionDisabled of Overlay judgement.
          
  - protocol: rpc
    path: "domain.overlay.disabledReason"
    description:
      zh: >
          disabledReason 的对外入口。
          
      en: >
          Public entry disabledReason of Overlay judgement.
          
  - protocol: rpc
    path: "domain.overlay.displayName"
    description:
      zh: >
          displayName 的对外入口。
          
      en: >
          Public entry displayName of Overlay judgement.
          
  - protocol: rpc
    path: "domain.overlay.progressText"
    description:
      zh: >
          progressText 的对外入口。
          
      en: >
          Public entry progressText of Overlay judgement.
          
---
