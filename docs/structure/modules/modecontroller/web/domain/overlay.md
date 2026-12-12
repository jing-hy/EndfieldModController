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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:45.578Z"
fingerprint: 09dfb4bec49791f016b6e54284233f368d87b3b06bd9f67e296848cc8248e07e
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
