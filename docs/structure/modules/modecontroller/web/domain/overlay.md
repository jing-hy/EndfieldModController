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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.989Z"
fingerprint: a3547ea29e2c69097dfd75b115d4be217fcb632861e77557601e84162f1308b9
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
