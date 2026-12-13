---
uid: 948bbfa0
id: modecontroller.backend.overlay.panel.api
parent: modecontroller.backend.overlay.panel
tags: [panel, api]
name: {zh: "面板接口实现", en: "Panel API Implementation"}
description:
  zh: >
      覆盖层 js_api 的实现体：首屏数据、切档、重载、状态行、拖动、首次说明、重扫、收起；动作清单按文件签名自动重读（热重载/生成控制器后不必重开面板）。失败只落成面板内一行提示，绝不弹系统框（会穿透游戏画面）。
      
  en: >
      The overlay js_api body: first paint, advance a value, reload, status line, dragging, intro, rescan, close; the action manifest is re-read when its file signature changes (no need to reopen the panel after a hot reload). Failures stay inside the panel, never as system dialogs.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T16:07:55.391Z"
fingerprint: ea401da3e60920484883ff76209848c0c1c2412d066e584a2fb79c9b0dbf5823
source:
  - path: "endfieldmodcontroller/usecases/panel/api.py"
apis:
  - protocol: rpc
    path: "panel.api.apply_action"
    description:
      zh: >
          面板切一档
          
      en: >
          Advance from the panel
          
  - protocol: rpc
    path: "panel.api.bootstrap"
    description:
      zh: >
          面板首屏数据
          
      en: >
          Panel first paint
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.panel.apply
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.reload
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.state
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.throttle
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.views
    label: {zh: "调用", en: "Calls"}
---
