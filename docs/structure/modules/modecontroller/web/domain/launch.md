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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.988Z"
fingerprint: 5f9ba8ae05729980a3ed2228f75ddc0183bc74aaa92413df6374a67b611721de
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
