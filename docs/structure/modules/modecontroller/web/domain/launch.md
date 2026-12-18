---
uid: 598e6a58
id: modecontroller.web.domain.launch
parent: modecontroller.web.domain
tags: [frontend]
name: {zh: "启动页判断", en: "Launch judgement"}
description:
  zh: >
      开关锁、按钮布局、状态行、日志行着色、启动前预警（纯函数）。
      
  en: >
      Switches, layout, status lines, log tones (pure).
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.756Z"
fingerprint: ccfca9c04323dcb08c108de30ec8728ffcab5e2d9dd7ec12c5601ac40d8b6f82
source:
  - path: "frontend/src/domain/launch.ts"
apis:
  - protocol: rpc
    path: "domain.launch.RESHADE_MASTER_KEY"
    description:
      zh: >
          RESHADE_MASTER_KEY 的对外入口。
          
      en: >
          Public entry RESHADE_MASTER_KEY of Launch judgement.
          
  - protocol: rpc
    path: "domain.launch.LAUNCH_SWITCHES"
    description:
      zh: >
          LAUNCH_SWITCHES 的对外入口。
          
      en: >
          Public entry LAUNCH_SWITCHES of Launch judgement.
          
  - protocol: rpc
    path: "domain.launch.LITE_HIDDEN_KEYS"
    description:
      zh: >
          LITE_HIDDEN_KEYS 的对外入口。
          
      en: >
          Public entry LITE_HIDDEN_KEYS of Launch judgement.
          
  - protocol: rpc
    path: "domain.launch.RESHADE_LOCK_REASON"
    description:
      zh: >
          RESHADE_LOCK_REASON 的对外入口。
          
      en: >
          Public entry RESHADE_LOCK_REASON of Launch judgement.
          
  - protocol: rpc
    path: "domain.launch.isLiteEdition"
    description:
      zh: >
          isLiteEdition 的对外入口。
          
      en: >
          Public entry isLiteEdition of Launch judgement.
          
  - protocol: rpc
    path: "domain.launch.visibleSwitches"
    description:
      zh: >
          visibleSwitches 的对外入口。
          
      en: >
          Public entry visibleSwitches of Launch judgement.
          
---
