---
uid: 817d38f9
id: modecontroller.backend.overlay.overlay-api
parent: modecontroller.backend.overlay
tags: [overlay, api]
name: {zh: "面板接口门面", en: "Panel API Facade"}
description:
  zh: >
      挂在覆盖层窗口上的 js_api 薄门面：方法名与拆包前一字不差（前端在调），内部全部转给面板动作子域；重载合并器与热重载入口仍从这里取。
      
  en: >
      挂在覆盖层窗口上的 js_api 薄门面：方法名与拆包前一字不差（前端在调），内部全部转给面板动作子域；重载合并器与热重载入口仍从这里取。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.371Z"
fingerprint: bd4402f75be5f56b4a1f62f8044bfd4df66431019aa235b04f48c1d75e26d183
source:
  - path: "endfieldmodcontroller/overlay_api.py"
apis:
  - protocol: rpc
    path: "OverlayApi.bootstrap"
    description:
      zh: >
          首屏：分组动作 + 当前档位 + 环境状态。
          
      en: >
          First paint: grouped actions, current options and environment status.
          
  - protocol: rpc
    path: "OverlayApi.apply_action"
    description:
      zh: >
          切一档（写持久变量）并按需排队一次 F10。
          
      en: >
          Advance one option and queue at most one F10.
          
  - protocol: rpc
    path: "OverlayApi.status"
    description:
      zh: >
          游戏是否在跑、动作清单是否就绪、重载是否在进行。
          
      en: >
          Game running, manifest ready, reload in flight.
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.panel.api
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel-model
    label: {zh: "调用", en: "Calls"}
---
